"""Shelf dataset for the physical market-shelf demo (D20): 16 products, one QR each.

Real products with covered brands sit on the shelf; every record here is synthetic. Product
types, ingredient lists, nutrition values and pack sizes are modelled on ordinary supermarket
items, but brand, company, farm and certification-body names are invented and must not echo a
real company (no parody names), because the data contains recalls, expired certificates and
contamination risks that would otherwise read as claims about that company.

Run: uv run python -m foodchain.shelf            -> writes data/shelf.json
     FOODCHAIN_DATASET=data/shelf.json uv run python -m foodchain.ui
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STARTER = ROOT / "data/demo.json"
OUTPUT = ROOT / "data/shelf.json"
MARKET = "MARKET-01"
CERT_BODY = "Mizan Helal Belgelendirme A.Ş."  # fictional certification body
CERT_STANDARD = "OIC/SMIIC 1 helal gıda genel kuralları (temsilî atıf)"


# ---------------------------------------------------------------------------------------------
# Organisations and sites (all fictional)
ORGS = [
    ("ORG-LORVENA", "Lorvena Gıda Sanayi A.Ş.", "manufacturer"),
    ("ORG-KUMBEL", "Kumbel Atıştırmalık Ürünleri A.Ş.", "manufacturer"),
    ("ORG-YELMIRA", "Yelmira Süt ve Süt Ürünleri A.Ş.", "manufacturer"),
    ("ORG-MIZAN", CERT_BODY, "certification_body"),
    ("ORG-KARADERE", "Karadere Fındık Üreticileri Birliği", "grower"),
    ("ORG-PELINOVA", "Pelinova Fındık Kırma ve Kavurma", "processor"),
    ("ORG-ABREM", "Abrem Kakao Kooperatifi", "grower"),
    ("ORG-TAVRISA", "Tavrisa Kakao İşleme", "processor"),
    ("ORG-KIZILCA", "Kızılca Tarım Kooperatifi", "grower"),
    ("ORG-OVACIK", "Ovacık Tarım İşletmesi", "grower"),
    ("ORG-CUKURTAN", "Çukurtan Mısır İşleme", "processor"),
    ("ORG-TRAKYAYAG", "Ergene Yağlı Tohum Kooperatifi", "grower"),
    ("ORG-MERICYAG", "Meriçyağ Rafineri", "processor"),
    ("ORG-SARISU", "Sarısu Şeker İşleme", "processor"),
    ("ORG-YAYLA", "Yaylaönü Tarım Kooperatifi", "grower"),
    ("ORG-KALESU", "Kalesu Susam Kavurma", "processor"),
    ("ORG-MENGENCIFT", "Dereköy Süt Çiftliği", "grower"),
    ("ORG-FERMENTA", "Fermenta Biyoteknoloji", "processor"),
    ("ORG-ROTIVA", "Rotiva Lojistik A.Ş.", "carrier"),
]

BRANDS = [
    ("BR-LORVENA", "Lorvena", "ORG-LORVENA", "Her lokmada fırın sıcaklığı"),
    ("BR-NOBIRA", "Nobira", "ORG-LORVENA", "Çikolatanın en yumuşak hali"),
    ("BR-KUMBEL", "Kumbel", "ORG-KUMBEL", "Çıtırın en sade hali"),
    ("BR-YELMIRA", "Yelmira", "ORG-YELMIRA", "Dereköy'den sofraya"),
]

# facility id -> (org, label, role, lines {line id: (label, families)})
FACTORIES = {
    "FAB-LRV": ("ORG-LORVENA", "Lorvena · Gebze Bisküvi ve Çikolata Tesisi", "manufacturing", {
        "LRV-HAT-1": ("Lorvena · Bisküvi hattı 1", ["krem bisküvi", "petibör", "kraker"]),
        "LRV-HAT-2": ("Lorvena · Gofret ve çikolata hattı 2", ["gofret", "çikolata"]),
    }),
    "FAB-KMB": ("ORG-KUMBEL", "Kumbel · Niğde Cips Tesisi", "manufacturing", {
        "KMB-HAT-1": ("Kumbel · Patates cipsi hattı", ["patates cipsi"]),
        "KMB-HAT-2": ("Kumbel · Mısır cipsi ve çeşnilendirme hattı", ["mısır cipsi", "patates cipsi"]),
    }),
    "FAB-YLM": ("ORG-YELMIRA", "Yelmira · Bolu Süt İşleme Tesisi", "manufacturing", {
        "YLM-HAT-1": ("Yelmira · UHT süt ve ayran hattı", ["süt", "ayran"]),
        "YLM-HAT-2": ("Yelmira · Yoğurt ve peynir hattı", ["yoğurt", "peynir"]),
    }),
}


# Starter factory (FAB-01) lines; the starter fixture names them on its lots but has no line nodes.
STARTER_LINES = {
    "VL-HAT-01": ("Velnora · Bisküvi hattı 1", ["bisküvi"]),
    "VL-HAT-02": ("Velnora · Çıtır ürünler hattı 2", ["çıtır bisküvi", "kraker"]),
}

# How each line is cleaned between consecutive runs. validated = allergen cleaning verified by a
# protein swab; visual = only a visual check (no allergen verification); none = no record at all.
CLEANING_POLICY = {
    "LRV-HAT-1": "validated", "LRV-HAT-2": "visual", "KMB-HAT-1": "validated", "KMB-HAT-2": "none",
    "YLM-HAT-1": "validated", "YLM-HAT-2": "validated", "VL-HAT-01": "none", "VL-HAT-02": "visual",
}
CLEANING_TEXT = {
    "validated": "Alerjen temizliği yapıldı; protein yüzey testi (swab) ile doğrulandı.",
    "visual": "Ürün geçişinde temizlik yapıldı; yalnız gözle kontrol edildi, alerjen kalıntısı test edilmedi.",
}


@dataclass(frozen=True)
class Material:
    """A graph-traced raw material: farm -> optional supplier plant -> ingredient lot."""
    name: str
    allergens: tuple[str, ...]
    farm: tuple[str, str] | None            # (org, label) or None = origin not documented
    plant: tuple[str, str] | None = None    # supplier processing plant (org, label)


MATERIALS = {
    "un": Material("Buğday unu", ("gluten",), ("ORG-HASVERA", "Hasvera Kooperatifi · Karaman buğday parseli HV-57"),
                   ("ORG-TANEVRA", "Tanevra · Karatay Öğütme Tesisi")),
    "yulaf": Material("Yulaf ezmesi", ("gluten",), ("ORG-YAYLA", "Yaylaönü Kooperatifi · Erzurum yulaf tarlası Y-12"),
                      ("ORG-TANEVRA", "Tanevra · Karatay Öğütme Tesisi")),
    "kakao": Material("Kakao", (), ("ORG-ABREM", "Abrem Kooperatifi · Gana Ashanti kakao bahçesi"),
                      ("ORG-TAVRISA", "Tavrisa · Mersin Kakao İşleme Tesisi")),
    "findik": Material("Fındık", ("fındık",), ("ORG-KARADERE", "Karadere Birliği · Giresun Bulancak fındık bahçesi"),
                       ("ORG-PELINOVA", "Pelinova · Giresun Kırma ve Kavurma Tesisi")),
    "seker": Material("Şeker", (), ("ORG-SARISU", "Sarısu · Eskişehir şeker pancarı tarlası"),
                      ("ORG-SARISU", "Sarısu · Eskişehir Şeker İşleme Tesisi")),
    "aycicek": Material("Ayçiçek yağı", (), ("ORG-TRAKYAYAG", "Ergene Kooperatifi · Edirne ayçiçeği tarlası"),
                        ("ORG-MERICYAG", "Meriçyağ · Edirne Rafineri")),
    "patates": Material("Patates", (), ("ORG-KIZILCA", "Kızılca Kooperatifi · Niğde patates tarlası N-7")),
    "misir": Material("Mısır unu", (), ("ORG-OVACIK", "Ovacık İşletmesi · Adana mısır tarlası A-3"),
                      ("ORG-CUKURTAN", "Çukurtan · Ceyhan Mısır İşleme Tesisi")),
    "susam": Material("Susam", ("susam",), ("ORG-KALESU", "Kalesu · Antalya Serik susam tarlası"),
                      ("ORG-KALESU", "Kalesu · Antalya Susam Kavurma Tesisi")),
    "cig_sut": Material("Çiğ inek sütü", ("süt",), ("ORG-MENGENCIFT", "Dereköy Çiftliği · Bolu Mengen ahırları")),
    "sut_tozu": Material("Süt tozu", ("süt",), ("ORG-MENGENCIFT", "Dereköy Çiftliği · Bolu Mengen ahırları"),
                         ("ORG-YELMIRA", "Yelmira · Bolu Süt Tozu Kurutma Ünitesi")),
    "peynir_mayasi": Material("Peynir mayası (mikrobiyal)", (), None, ("ORG-FERMENTA", "Fermenta · İzmir Maya Üretim Tesisi")),
}


@dataclass
class Spec:
    id: str
    brand: str
    series: str
    description: str
    factory: str
    line: str
    net_g: int
    serving_g: int
    ingredients: list[str]
    traced: list[str]                   # MATERIALS keys followed in the graph
    warnings: list[str]                 # declared allergens ("... içerir")
    may_contain: list[str]              # declared precautionary labelling ("eser miktarda ... içerebilir")
    nutrition: tuple[float, ...]        # kcal, fat, sat, carb, sugar, fiber, protein, salt per 100 g
    production_date: str
    shelf_days: int
    halal: str                          # valid | expired | out_of_scope | none
    halal_points: list[str]
    claims: list[str] = field(default_factory=list)
    storage: str = "Serin ve kuru yerde, doğrudan güneş ışığından uzakta saklayınız."
    analyses: list[tuple[str, str, float | None, str, float, str]] = field(default_factory=list)
    unit_word: str = "paket"


SPECS = [
    Spec("KRM-001", "Lorvena", "Kakaolu Krem", "Kakaolu kremalı sandviç bisküvi", "FAB-LRV", "LRV-HAT-1", 100, 25,
         ["buğday unu", "şeker", "bitkisel yağ (palm, ayçiçek)", "kakao (%4,5)", "glikoz şurubu", "süt tozu",
          "kabartıcılar (amonyum bikarbonat, sodyum bikarbonat)", "emülgatör (soya lesitini)", "tuz", "aroma verici (vanilin)"],
         ["un", "seker", "kakao", "sut_tozu"], ["gluten", "süt", "soya"], ["fındık"],
         (485, 20, 9.5, 68, 34, 3.0, 5.8, 0.45), "2026-11-10", 300, "valid",
         ["Emülgatör soya lesitini, bitkisel kaynaklı", "Aroma vericide alkol bazlı taşıyıcı kullanılmıyor"]),
    Spec("BIS-004", "Lorvena", "Petibör", "Sade petibör bisküvi", "FAB-LRV", "LRV-HAT-1", 175, 30,
         ["buğday unu", "şeker", "bitkisel yağ (palm)", "glikoz-fruktoz şurubu", "süt tozu", "kabartıcılar (amonyum bikarbonat, sodyum bikarbonat)",
          "tuz", "aroma verici (vanilin)"],
         ["un", "seker", "sut_tozu"], ["gluten", "süt"], [],
         (440, 12, 5.5, 74, 22, 2.5, 7.5, 0.7), "2026-11-12", 300, "valid",
         ["Hayvansal kaynaklı yağ kullanılmıyor"]),
    Spec("GOF-001", "Nobira", "Fındıklı Gofret", "Fındık kremalı, sütlü çikolata kaplı gofret", "FAB-LRV", "LRV-HAT-2", 36, 36,
         ["şeker", "bitkisel yağ (palm)", "buğday unu", "fındık (%12)", "süt tozu", "kakao", "peynir altı suyu tozu",
          "emülgatör (soya lesitini)", "kabartıcı (sodyum bikarbonat)", "tuz", "aroma verici"],
         ["un", "findik", "seker", "kakao", "sut_tozu"], ["gluten", "süt", "fındık", "soya"], [],
         (530, 29, 14, 60, 40, 2.6, 6.5, 0.2), "2026-11-05", 270, "valid",
         ["Peynir altı suyu tozu: helal belgeli tedarikçiden", "Emülgatör bitkisel kaynaklı"],
         analyses=[("aflatoksin B1", "quantified", 0.6, "µg/kg", 0.2, "HPLC-FLD (sentetik yöntem kodu M-21)")]),
    Spec("CIK-001", "Nobira", "Sütlü Tablet", "Sütlü çikolata", "FAB-LRV", "LRV-HAT-2", 80, 25,
         ["şeker", "kakao yağı", "süt tozu (%18)", "kakao kitlesi", "peynir altı suyu tozu", "emülgatör (soya lesitini)",
          "aroma verici (vanilin)"],
         ["seker", "kakao", "sut_tozu"], ["süt", "soya"], ["fındık", "gluten"],
         (545, 31, 19, 57, 55, 1.8, 7.0, 0.25), "2026-11-06", 360, "out_of_scope",
         ["Tesis belgesinde bu ürün listelenmemiş (kapsam dışı)"]),
    Spec("CPS-001", "Kumbel", "Klasik Tuzlu", "Tuzlu patates cipsi", "FAB-KMB", "KMB-HAT-1", 110, 30,
         ["patates", "ayçiçek yağı", "tuz"],
         ["patates", "aycicek"], [], [],
         (535, 33, 3.2, 51, 0.6, 4.5, 6.3, 1.3), "2026-11-18", 180, "valid",
         ["Kızartma yağı yalnız bitkisel"],
         analyses=[("akrilamid", "quantified", 410.0, "µg/kg", 20.0, "LC-MS/MS (sentetik yöntem kodu M-30)")]),
    Spec("CPS-002", "Kumbel", "Peynirli Mısır", "Peynir çeşnili mısır cipsi", "FAB-KMB", "KMB-HAT-2", 115, 30,
         ["mısır unu", "ayçiçek yağı", "peynir çeşnisi (peynir tozu, peynir altı suyu tozu, tuz, aroma vericiler)", "tuz"],
         ["misir", "aycicek"], ["süt"], [],
         (495, 24, 2.5, 62, 3.0, 4.6, 6.5, 1.4), "2026-11-20", 180, "valid",
         ["Peynir tozu: mikrobiyal maya ile üretilmiş", "Aroma vericide alkol kullanılmıyor"],
         claims=["glutensiz"]),
    Spec("CPS-003", "Kumbel", "Acı Biberli", "Acı biber çeşnili patates cipsi", "FAB-KMB", "KMB-HAT-2", 110, 30,
         ["patates", "ayçiçek yağı", "acı biber çeşnisi (kırmızı biber, buğday unu, sarımsak tozu, tuz, şeker, aroma verici)", "tuz"],
         ["patates", "aycicek"], ["gluten"], ["süt"],
         (530, 32, 3.0, 52, 2.2, 4.4, 6.1, 1.6), "2026-11-19", 180, "none", []),
    Spec("SUT-001", "Yelmira", "Tam Yağlı Süt", "UHT tam yağlı inek sütü", "FAB-YLM", "YLM-HAT-1", 1000, 200,
         ["inek sütü (%3,3 yağ)"],
         ["cig_sut"], ["süt"], [],
         (61, 3.3, 2.1, 4.7, 4.7, 0.0, 3.1, 0.1), "2026-11-25", 120, "valid",
         ["Tek bileşenli ürün; katkı maddesi yok"],
         storage="Açılmadan oda sıcaklığında; açıldıktan sonra buzdolabında 3 gün içinde tüketiniz.", unit_word="kutu",
         analyses=[("süt yağı", "quantified", 3.3, "%", 0.1, "Gerber yöntemi (sentetik yöntem kodu M-02)"),
                   ("aflatoksin M1", "not_detected", None, "µg/kg", 0.01, "ELISA (sentetik yöntem kodu M-14)")]),
    Spec("YOG-001", "Yelmira", "Süzme Yoğurt", "Süzme inek yoğurdu", "FAB-YLM", "YLM-HAT-2", 750, 100,
         ["pastörize inek sütü", "süt tozu", "yoğurt kültürü"],
         ["cig_sut", "sut_tozu"], ["süt"], [],
         (95, 5.0, 3.3, 4.5, 4.5, 0.0, 8.0, 0.1), "2026-11-27", 21, "valid",
         ["Jelatin ve nişasta kullanılmıyor"],
         storage="+2 / +6 °C'de saklayınız.", unit_word="kap"),
    Spec("AYR-001", "Yelmira", "Ayran", "Tuzlu ayran", "FAB-YLM", "YLM-HAT-1", 300, 300,
         ["yoğurt (pastörize inek sütü, yoğurt kültürü)", "su", "tuz"],
         ["cig_sut"], ["süt"], [],
         (36, 1.8, 1.2, 2.5, 2.5, 0.0, 2.2, 0.6), "2026-11-28", 21, "valid", [],
         storage="+2 / +6 °C'de saklayınız.", unit_word="şişe"),
    Spec("PNR-001", "Yelmira", "Klasik Beyaz", "Tam yağlı inek beyaz peyniri", "FAB-YLM", "YLM-HAT-2", 500, 30,
         ["pastörize inek sütü", "tuz", "peynir mayası (mikrobiyal)", "peynir kültürü", "kalsiyum klorür"],
         ["cig_sut", "peynir_mayasi"], ["süt"], [],
         (270, 22, 15, 1.5, 1.5, 0.0, 16, 3.0), "2026-11-15", 240, "expired",
         ["Peynir mayası mikrobiyal kaynaklı; hayvansal şirden mayası kullanılmıyor"],
         storage="+2 / +6 °C'de, salamura içinde saklayınız.", unit_word="teneke"),
    Spec("KRK-001", "Tanelio", "Susamlı Çubuk", "Susamlı tuzlu kraker", "FAB-01", "VL-HAT-02", 150, 30,
         ["buğday unu", "bitkisel yağ (ayçiçek)", "susam (%6)", "tuz", "maya", "kabartıcı (sodyum bikarbonat)", "şeker"],
         ["un", "susam", "aycicek"], ["gluten", "susam"], ["süt"],
         (470, 18, 8.0, 64, 6.0, 4.0, 10, 1.8), "2026-11-14", 270, "valid", []),
    Spec("BIS-005", "Mivora", "Yulaflı", "Yulaflı tam buğday bisküvisi", "FAB-01", "VL-HAT-01", 150, 30,
         ["yulaf ezmesi (%22)", "tam buğday unu", "şeker", "bitkisel yağ (ayçiçek)", "süt tozu", "kabartıcı (sodyum bikarbonat)", "tuz"],
         ["yulaf", "un", "sut_tozu"], ["gluten", "süt"], ["fındık"],
         (465, 18, 8.0, 66, 21, 5.5, 8.0, 0.8), "2026-11-17", 270, "valid", []),
]

STARTER_HALAL = {  # the three starter biscuits get their own certificates too
    "BIS-001": ("valid", ["Süt tozu helal belgeli tedarikçiden"]),
    "BIS-002": ("valid", ["Kakao ve fındık bitkisel; alkol içeren aroma yok"]),
    "BIS-003": ("valid", []),
}


def _line_label(line: str) -> str:
    for _org, _label, _role, lines in FACTORIES.values():
        if line in lines:
            return lines[line][0]
    return STARTER_LINES[line][0]


def _short_date(iso: str) -> str:
    return iso[2:4] + iso[5:7] + iso[8:10]


def _add_days(iso: str, days: int) -> str:
    from datetime import date, timedelta

    return (date.fromisoformat(iso) + timedelta(days=days)).isoformat()


def _certificate(product_id: str, product_name: str, facility: str, facility_label: str, status: str,
                 points: list[str], index: int) -> dict | None:
    if status == "none":
        return None
    issued, valid_until, audit = "2026-03-01", "2027-02-28", "2026-09-15"
    if status == "expired":
        issued, valid_until, audit = "2024-11-01", "2026-10-31", "2025-10-20"
    covered = [] if status == "out_of_scope" else [product_id]
    return {
        "id": f"HLL-{facility}-{index:02d}" if status == "out_of_scope" else f"HLL-{product_id}",
        "type": "halal",
        "certificate_no": f"MZN-H-{26 if status != 'expired' else 24}-{1000 + index * 37}",
        "issuer_id": "ORG-MIZAN",
        "issuer_name": CERT_BODY,
        "standard": CERT_STANDARD,
        "facility_id": facility,
        "facility_label": facility_label,
        "scope": "facility" if status == "out_of_scope" else "product",
        "product_ids": covered,
        "issued_on": issued,
        "valid_until": valid_until,
        "last_audit_on": audit,
        "last_audit_result": "uygun",
        "critical_points": points,
        "evidence_id": f"EV-HLL-{product_id}",
        "synthetic": True,
    }


def build(starter_path: Path = STARTER) -> dict:
    data = json.loads(starter_path.read_text(encoding="utf-8"))
    node_ids = {n["id"] for n in data["nodes"]}
    org_ids = {o["id"] for o in data["organizations"]}
    org_name = {o["id"]: o["name"] for o in data["organizations"]}
    for oid, name, role in ORGS:
        org_name[oid] = name
        if oid not in org_ids:
            data["organizations"].append({"id": oid, "name": name, "role": role, "synthetic": True})
    brand_owner = {b["name"]: b["owner_id"] for b in data["brands"]}
    for bid, name, owner, tagline in BRANDS:
        brand_owner[name] = owner
        if bid not in {b["id"] for b in data["brands"]}:
            data["brands"].append({"id": bid, "name": name, "owner_id": owner, "tagline": tagline, "synthetic": True})
    brand_id = {b["name"]: b["id"] for b in data["brands"]}

    def add_node(node: dict) -> None:
        if node["id"] not in node_ids:
            node_ids.add(node["id"])
            data["nodes"].append(dict(node, synthetic=True))

    def add_doc(doc_id: str, title: str, body: str, issuer: str) -> None:
        data["evidence"].append({"id": doc_id, "title": title, "body": "SENTETİK KAYIT. " + body,
                                 "synthetic": True, "issuer_id": issuer})

    data.setdefault("analyses", [])
    data["certificates"] = []

    for fid, (org, label, role, lines) in FACTORIES.items():
        add_node({"id": fid, "type": "facility", "label": label, "organization_id": org, "facility_role": role})
        for lid, (llabel, families) in lines.items():
            add_node({"id": lid, "type": "production_line", "label": llabel, "facility_id": fid,
                      "organization_id": org, "families": families})
            data["edges"].append({"from": fid, "to": lid, "kind": "tesis hattı", "source_id": f"EV-{fid}"})
        add_doc(f"EV-{fid}", f"{label} tesis ve hat kaydı",
                f"{label} için kayıtlı üretim hatları: " + "; ".join(f"{l} ({', '.join(f)})" for l, f in lines.values()) + ".",
                org)

    # One ingredient lot per (material, factory); farms and supplier plants are shared nodes.
    material_lots: dict[tuple[str, str], str] = {}
    farm_ids: dict[str, str] = {}
    plant_ids: dict[str, str] = {"Tanevra · Karatay Öğütme Tesisi": "DEGIRMEN-01"}

    def ingredient_lot(key: str, factory: str, when: str) -> str:
        if (key, factory) in material_lots:
            return material_lots[(key, factory)]
        mat = MATERIALS[key]
        lot_id = f"HM-{key.upper().replace('_', '')[:6]}-{factory[-3:]}"
        doc = f"EV-{lot_id}"
        add_node({"id": lot_id, "type": "ingredient_lot", "label": f"{mat.name} partisi {lot_id}",
                  "material": mat.name, "production_date": _add_days(when, -20), "quantity": 1200, "unit": "kg",
                  "organization_id": (mat.plant or mat.farm or ("", ""))[0],
                  "origin_status": "documented" if mat.farm else "undocumented"})
        chain: list[str] = []
        if mat.farm:
            farm_id = farm_ids.setdefault(mat.farm[1], f"KAYNAK-{len(farm_ids) + 1:02d}")
            add_node({"id": farm_id, "type": "farm", "label": mat.farm[1], "organization_id": mat.farm[0],
                      "material": mat.name})
            chain.append(farm_id)
        if mat.plant:
            plant_id = plant_ids.setdefault(mat.plant[1], f"TEDARIK-{len(plant_ids):02d}")
            add_node({"id": plant_id, "type": "facility", "label": mat.plant[1], "organization_id": mat.plant[0],
                      "facility_role": "supplier_processing"})
            chain.append(plant_id)
        chain.append(lot_id)
        kinds = {("farm", "facility"): "hasat teslimi", ("facility", "ingredient_lot"): "işleme",
                 ("farm", "ingredient_lot"): "hammadde teslimi"}
        types = {i: ("farm" if i.startswith("KAYNAK") else "facility" if i.startswith(("TEDARIK", "DEGIRMEN"))
                     else "ingredient_lot") for i in chain}
        for a, b in zip(chain, chain[1:]):
            data["edges"].append({"from": a, "to": b, "kind": kinds[(types[a], types[b])], "source_id": doc})
        origin = mat.farm[1] if mat.farm else "kaynak kaydı bulunmayan tedarik"
        add_doc(doc, f"{mat.name} · {lot_id} hammadde kabul kaydı",
                f"{lot_id} numaralı {mat.name.lower()} partisi {origin} kaynağından alınmıştır"
                + (f" ve {mat.plant[1]} tarafından işlenmiştir" if mat.plant else "")
                + f". Kabul tarihi {_add_days(when, -20)}; miktar 1200 kg."
                + ("" if mat.farm else " Tarla veya üretici kaynağı belgelenmemiştir."),
                (mat.plant or mat.farm or ("ORG-MIZAN", ""))[0])
        material_lots[(key, factory)] = lot_id
        return lot_id

    for index, spec in enumerate(SPECS, start=1):
        manufacturer = FACTORIES[spec.factory][0] if spec.factory in FACTORIES else "ORG-VELNORA"
        facility_label = FACTORIES[spec.factory][1] if spec.factory in FACTORIES else "Velnora · Selçuklu Atıştırmalık Tesisi"
        name = f"{spec.brand} {spec.series}"
        kcal, fat, sat, carb, sugar, fiber, protein, salt = spec.nutrition
        lot_id = f"{spec.id}-A"
        prod_id, ship_id = f"URETIM-{lot_id}", f"SEVK-{lot_id}"
        doc = f"EV-{lot_id}"
        traced_lots = [ingredient_lot(k, spec.factory, spec.production_date) for k in spec.traced]
        allergen_sources = sorted({MATERIALS[k].name for k in spec.traced if MATERIALS[k].allergens})
        product = {
            "id": spec.id, "name": name, "ingredients": spec.ingredients, "warnings": spec.warnings,
            "may_contain": spec.may_contain, "carbs_per_100g": carb, "brand_id": brand_id[spec.brand],
            "brand_name": spec.brand, "series": spec.series, "product_description": spec.description,
            "manufacturer_id": manufacturer, "manufacturer_name": org_name[manufacturer],
            "net_weight_g": spec.net_g, "serving_g": spec.serving_g,
            "nutrition_per_100g": {"energy_kcal": kcal, "fat_g": fat, "saturated_fat_g": sat, "carbohydrate_g": carb,
                                   "sugars_g": sugar, "fiber_g": fiber, "protein_g": protein, "salt_g": salt},
            "nutrition_basis": "synthetic_label_declaration", "synthetic": True,
            "allergen_declaration_status": "declared", "storage_instructions": spec.storage,
            "traceability_scope": "partial_demo", "cross_contact_assessment": "not_documented",
            "suitability_assessment": "not_performed", "label_claims": spec.claims, "shelf_demo": True,
            "featured": True,
        }
        data["products"].append(product)
        add_node({"id": lot_id, "type": "finished_lot", "label": f"{name} · parti A", "product_id": spec.id,
                  "production_date": spec.production_date, "best_before_date": _add_days(spec.production_date, spec.shelf_days),
                  "manufacturer_lot_code": f"{spec.factory[-3:]}-{spec.id[-3:]}-{_short_date(spec.production_date)}-A",
                  "production_line_id": spec.line or None, "facility_id": spec.factory, "quantity_packs": 3000})
        add_node({"id": prod_id, "type": "production", "label": f"{spec.brand} · {spec.series} üretimi / A"})
        add_node({"id": ship_id, "type": "transport", "label": f"Rotiva · {name} sevkiyatı / A",
                  "organization_id": "ORG-ROTIVA", "shipment_date": _add_days(spec.production_date, 3),
                  "quantity_packs": 600})
        data["edges"].append({"from": spec.line or spec.factory, "to": prod_id,
                              "kind": "hatta üretim" if spec.line else "tesiste üretim", "source_id": doc})
        for lot in traced_lots:
            data["edges"].append({"from": lot, "to": prod_id, "kind": "üretim girdisi", "source_id": doc})
        data["edges"].append({"from": prod_id, "to": lot_id, "kind": "üretim çıktısı", "source_id": doc})
        data["edges"].append({"from": lot_id, "to": ship_id, "kind": "sevkiyat", "source_id": f"EV-{ship_id}"})
        data["edges"].append({"from": ship_id, "to": MARKET, "kind": "teslim", "source_id": f"EV-{ship_id}"})
        add_doc(doc, f"{spec.brand} · {name} / {lot_id} üretim kaydı",
                f"{facility_label} tesisinde {spec.production_date} tarihinde "
                + (f"{_line_label(spec.line)} üzerinde " if spec.line else "")
                + f"{name} ({spec.description}) üretilmiştir. Bitmiş parti: {lot_id}; miktar: 3000 {spec.unit_word}, "
                f"birim başına {spec.net_g} g. Grafla izlenen girdiler: {', '.join(traced_lots)}. "
                f"Etiket içerik beyanı: {', '.join(spec.ingredients)}. "
                + (f"Alerjen beyanı: {', '.join(spec.warnings)} içerir. " if spec.warnings else "Etikette alerjen beyanı yoktur. ")
                + (f"Önlem beyanı: eser miktarda {', '.join(spec.may_contain)} içerebilir. " if spec.may_contain else "")
                + (f"Alerjen içeren izlenen girdiler: {', '.join(allergen_sources)}." if allergen_sources else ""),
                manufacturer)
        add_doc(f"EV-{ship_id}", f"Rotiva · {name} / {lot_id} sevk irsaliyesi",
                f"{lot_id} partisinden 600 {spec.unit_word} {_add_days(spec.production_date, 3)} tarihinde "
                f"{facility_label} çıkışlı olarak Rafelya Selçuklu mağazasına teslim edilmiştir. Taşıma ortam sıcaklığı kayıtlıdır.",
                "ORG-ROTIVA")
        for n, (parameter, status, value, unit, loq, method) in enumerate(spec.analyses, start=1):
            report = f"RAP-{lot_id}-1"
            data["analyses"].append({
                "id": f"{report}-P{n}", "lot_id": lot_id, "sample_id": f"NMN-{lot_id}-1", "lab_id": "ORG-KALVION",
                "report_id": report, "report_version": 1, "evidence_id": f"EV-{report}", "parameter": parameter,
                "method": method, "unit": unit, "loq": loq, "result_status": status, "value": value,
                "sampled_on": _add_days(spec.production_date, 1), "threshold": None, "threshold_basis": "none_defined",
                "synthetic": True})
        if spec.analyses:
            add_doc(f"EV-RAP-{lot_id}-1", f"Kalvion Laboratuvarı · {lot_id} analiz raporu",
                    f"{lot_id} partisinden {_add_days(spec.production_date, 1)} tarihinde alınan numunede: "
                    + "; ".join(f"{p}: " + (f"{v} {u}" if s == "quantified" else f"tespit edilmedi (LOQ {l} {u})")
                                for p, s, v, u, l, _m in spec.analyses)
                    + ". Sonuçlar yasal sınırla karşılaştırılmamıştır.", "ORG-KALVION")
        _attach_certificate(data, add_doc, spec.id, name, spec.factory, facility_label, spec.halal, spec.halal_points, index)

    for offset, (product_id, (status, points)) in enumerate(STARTER_HALAL.items(), start=len(SPECS) + 1):
        product = next(p for p in data["products"] if p["id"] == product_id)
        product.update({"label_claims": product.get("label_claims", []), "shelf_demo": True, "featured": True,
                        "may_contain": product.get("may_contain", [])})
        _attach_certificate(data, add_doc, product_id, product["name"], "FAB-01",
                            "Velnora · Selçuklu Atıştırmalık Tesisi", status, points, offset)

    for lid, (llabel, families) in STARTER_LINES.items():
        add_node({"id": lid, "type": "production_line", "label": llabel, "facility_id": "FAB-01",
                  "organization_id": "ORG-VELNORA", "families": families})
        data["edges"].append({"from": "FAB-01", "to": lid, "kind": "tesis hattı", "source_id": "EV-FAB-01"})
    add_doc("EV-FAB-01", "Velnora · Selçuklu Atıştırmalık Tesisi tesis ve hat kaydı",
            "Velnora Selçuklu tesisinde kayıtlı üretim hatları: " + "; ".join(
                f"{l} ({', '.join(f)})" for l, f in STARTER_LINES.values()) + ".", "ORG-VELNORA")
    _add_cleanings(data, add_doc)

    if not any(o["id"] == "ORG-KALVION" for o in data["organizations"]):
        data["organizations"].append({"id": "ORG-KALVION", "name": "Kalvion Gıda Analiz Laboratuvarı",
                                      "role": "laboratory", "synthetic": True})
    data["dataset"] = dict(data["dataset"], id="foodatlas-shelf-v1", reference_date="2026-12-03",
                           description="Fiziksel raf gösterimi için 16 sentetik ürün. Ürün türleri ve etiket değerleri "
                                       "sıradan market ürünlerinden esinlenmiştir; marka, kuruluş ve belge adları hayalîdir.")
    body = json.dumps({k: v for k, v in data.items() if k != "dataset"}, ensure_ascii=False, sort_keys=True)
    data["dataset"]["content_sha256"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return data


def _add_cleanings(data: dict, add_doc) -> None:
    """Changeover cleaning records between consecutive runs on each line (per CLEANING_POLICY)."""
    runs: dict[str, list[dict]] = {}
    for node in data["nodes"]:
        if node["type"] == "finished_lot" and node.get("production_line_id"):
            runs.setdefault(node["production_line_id"], []).append(node)
    data["cleanings"] = []
    for line, lots in sorted(runs.items()):
        policy = CLEANING_POLICY.get(line, "none")
        lots.sort(key=lambda n: (n["production_date"], n["id"]))
        for n, (before, after) in enumerate(zip(lots, lots[1:]), start=1):
            if policy == "none":
                continue
            record_id = f"TMZ-{line}-{n:02d}"
            data["cleanings"].append({
                "id": record_id, "line_id": line, "date": after["production_date"],
                "after_lot": before["id"], "before_lot": after["id"],
                "allergen_validated": policy == "validated", "method": CLEANING_TEXT[policy],
                "evidence_id": f"EV-{record_id}", "synthetic": True})
            add_doc(f"EV-{record_id}", f"{line} hat geçiş temizliği · {after['production_date']}",
                    f"{before['id']} partisinden sonra, {after['id']} partisinden önce {line} hattında: "
                    + CLEANING_TEXT[policy], data_owner(data, line))


def data_owner(data: dict, line: str) -> str:
    node = next((n for n in data["nodes"] if n["id"] == line), {})
    return node.get("organization_id", "ORG-VELNORA")


def _attach_certificate(data, add_doc, product_id, name, facility, facility_label, status, points, index) -> None:
    product = next(p for p in data["products"] if p["id"] == product_id)
    cert = _certificate(product_id, name, facility, facility_label, status, points, index)
    product["halal_certificate_id"] = cert["id"] if cert else None
    if cert is None:
        return
    data["certificates"].append(cert)
    scope = (f"Belge {facility_label} tesisini kapsar; ürün listesinde {name} yer almamaktadır."
             if cert["scope"] == "facility" else f"Belge {name} ürününü ve {facility_label} tesisini kapsar.")
    add_doc(cert["evidence_id"], f"{CERT_BODY} · {cert['certificate_no']} helal uygunluk belgesi",
            f"{cert['certificate_no']} numaralı helal uygunluk belgesi {cert['issued_on']} tarihinde düzenlenmiş, "
            f"geçerlilik bitişi {cert['valid_until']}'dir. {scope} Son denetim {cert['last_audit_on']} tarihinde "
            f"yapılmış, sonuç: {cert['last_audit_result']}. Dayanak: {CERT_STANDARD}. "
            + (("Kritik kontrol noktaları: " + "; ".join(points) + ".") if points else ""),
            "ORG-MIZAN")


def main() -> None:
    parser = argparse.ArgumentParser(description="Raf gösterimi için 16 ürünlük sentetik veri seti üretir")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    data = build()
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lots = [n for n in data["nodes"] if n["type"] == "finished_lot"]
    print(f"{args.output}: {len(data['products'])} ürün, {len(lots)} parti, {len(data['certificates'])} helal belgesi, "
          f"{len(data['evidence'])} belge")


if __name__ == "__main__":
    main()
