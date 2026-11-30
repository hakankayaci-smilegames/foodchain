"""Deterministic generator for the large synthetic FoodChain catalog.

Everything here is fictional. The same parameters always produce byte-identical output:
no wall-clock time, no set-ordering, one seeded RNG consumed in a fixed order.

The generator keeps its own production log (which ingredient lot went into which finished
lot). Reference scenario answers are taken from that log, not from the graph code under
test, so risk.py / graphrag.py are checked against an independent expectation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
import time
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

GENERATOR_NAME = "foodchain.catalog_gen"
GENERATOR_VERSION = "1.0.0"
SCHEMA_VERSION = "2.0"
DEFAULT_SEED = 2204
ROOT = Path(__file__).resolve().parents[2]
STARTER_FIXTURE = ROOT / "data/demo.json"
DEFAULT_OUTPUT = ROOT / "data/catalog-large.json"

# --- Fiction definitions -------------------------------------------------------------------
# Small, readable tables instead of a large hand-written JSON file.

ORGANIZATIONS = [
    # Starter-fixture organizations are reused by id so the two datasets connect.
    ("ORG-KESTIRA", "Kestira Gıda Sanayi A.Ş.", "manufacturer"),
    ("ORG-ORMELA", "Ormela Unlu Mamuller Ltd. Şti.", "manufacturer"),
    ("ORG-DAVRIS", "Davris Kuruyemiş ve Atıştırmalık A.Ş.", "manufacturer"),
    ("ORG-GRAVENA", "Gravena Değirmencilik", "processor"),
    ("ORG-MESRIN", "Mesrin Tahıl Ürünleri", "processor"),
    ("ORG-POLVARA", "Polvara Tarım Ürünleri", "grower"),
    ("ORG-ALVESTA", "Alvesta Süt Ürünleri", "processor"),
    ("ORG-MERINDO", "Merindo Mandıra", "processor"),
    ("ORG-KOVALA", "Kovala Yumurta İşleme", "processor"),
    ("ORG-FINDERA", "Fındera Kuruyemiş İşleme", "processor"),
    ("ORG-ORDENTA", "Ordenta Karadeniz Fındık", "processor"),
    ("ORG-PISTORA", "Pistora Yer Fıstığı Kavurma", "processor"),
    ("ORG-KAKAVIA", "Kakavia Kakao İthalat", "importer"),
    ("ORG-SEKERYA", "Şekerya Rafineri", "processor"),
    ("ORG-AYVELIN", "Ayvelin Bitkisel Yağ", "processor"),
    ("ORG-SIMSERA", "Simsera Susam İşleme", "processor"),
    ("ORG-LESOVA", "Lesova Gıda Katkı", "processor"),
    ("ORG-UZERA", "Üzera Kuru Meyve", "processor"),
    ("ORG-SEVLON", "Sevlon Lojistik", "logistics"),
    ("ORG-PAZORYA", "Pazorya Market Zinciri", "retailer"),
    ("ORG-ANLIVA", "Anliva Gıda Analiz Laboratuvarı", "laboratory"),
    ("ORG-KALVION", "Kalvion Analiz Hizmetleri", "laboratory"),
]

# brand id, name, owner, tagline, families
BRANDS = [
    ("BR-KORVESSA", "Korvessa", "ORG-KESTIRA", "Çıtırın en sade hâli", ["BIS", "GOF"]),
    ("BR-PELVANA", "Pelvana", "ORG-KESTIRA", "Çay saatine küçük eşlikçiler", ["KEK", "KRK"]),
    ("BR-DORSIKA", "Dorsika", "ORG-ORMELA", "Fırın sıcaklığında tarifler", ["BIS", "KEK"]),
    ("BR-ZENTOLI", "Zentoli", "ORG-ORMELA", "Katman katman lezzet", ["GOF", "BAR"]),
    ("BR-AMARVI", "Amarvi", "ORG-DAVRIS", "Kavrulmuş, karışık, avuç avuç", ["KYM"]),
    ("BR-RUNELO", "Runelo", "ORG-DAVRIS", "Yolda enerji", ["CPS", "BAR"]),
    ("BR-FESKARA", "Feskara", "ORG-VELNORA", "Tuzu kıvamında", ["KRK", "BIS"]),
    ("BR-OLVINTA", "Olvinta", "ORG-VELNORA", "Hafif ve kıtır", ["CPS"]),
]

# facility id, label, organization, role, [(line id, families)]
FACILITIES = [
    ("FAB-01", "Velnora · Selçuklu Atıştırmalık Tesisi", "ORG-VELNORA",
     [("HAT-VL-1", ["BIS", "KRK"]), ("HAT-VL-2", ["CPS"])]),
    ("TESIS-KESTIRA", "Kestira · Gebze Unlu Mamuller Tesisi", "ORG-KESTIRA",
     [("HAT-KS-1", ["BIS", "KRK"]), ("HAT-KS-2", ["GOF"]), ("HAT-KS-3", ["KEK"])]),
    ("TESIS-ORMELA", "Ormela · Manisa Fırın Tesisi", "ORG-ORMELA",
     [("HAT-OR-1", ["BIS", "KEK"]), ("HAT-OR-2", ["GOF", "BAR"])]),
    ("TESIS-DAVRIS", "Davris · Giresun Kavurma ve Paketleme Tesisi", "ORG-DAVRIS",
     [("HAT-DV-1", ["KYM"]), ("HAT-DV-2", ["CPS", "BAR"])]),
]

MARKETS = [
    ("MARKET-01", "Rafelya · Selçuklu mağazası", "ORG-RAFELYA"),
    ("MARKET-RF-2", "Rafelya · Meram mağazası", "ORG-RAFELYA"),
    ("MARKET-PZ-1", "Pazorya · Çankaya mağazası", "ORG-PAZORYA"),
    ("MARKET-PZ-2", "Pazorya · Bornova mağazası", "ORG-PAZORYA"),
    ("MARKET-PZ-3", "Pazorya · Kocasinan mağazası", "ORG-PAZORYA"),
]
CARRIERS = [("ORG-ROTIVA", "Rotiva"), ("ORG-SEVLON", "Sevlon")]


@dataclass(frozen=True)
class Material:
    code: str
    name: str
    allergens: tuple[str, ...]
    # (supplier code, organization id, origin label)
    suppliers: tuple[tuple[str, str, str], ...]


MATERIALS = {m.code: m for m in [
    Material("UN", "buğday unu", ("gluten",), (
        ("TV", "ORG-TANEVRA", "Konya buğday üreticileri (toplu kabul)"),
        ("GR", "ORG-GRAVENA", "Eskişehir buğday üreticileri (toplu kabul)"))),
    Material("YULAF", "yulaf ezmesi", ("gluten",), (
        ("GR", "ORG-GRAVENA", "Kastamonu yulaf üreticileri"),)),
    Material("MISIR", "mısır unu", (), (
        ("MS", "ORG-MESRIN", "Adana mısır üreticileri"),)),
    Material("PIRINC", "pirinç unu", (), (
        ("MS", "ORG-MESRIN", "Edirne çeltik üreticileri"),)),
    Material("PATATES", "patates", (), (
        ("PL", "ORG-POLVARA", "Niğde patates parselleri"),)),
    Material("SUT", "süt tozu", ("süt",), (
        ("AV", "ORG-ALVESTA", "Bursa süt toplama merkezleri"),
        ("MD", "ORG-MERINDO", "Kars süt toplama merkezleri"))),
    Material("YUMURTA", "yumurta tozu", ("yumurta",), (
        ("KV", "ORG-KOVALA", "Afyon yumurta üretim çiftlikleri"),)),
    Material("FINDIK", "fındık", ("sert kabuklu meyve",), (
        ("FD", "ORG-FINDERA", "Giresun fındık bahçeleri"),
        ("OR", "ORG-ORDENTA", "Ordu fındık bahçeleri"))),
    Material("BADEM", "badem", ("sert kabuklu meyve",), (
        ("FD", "ORG-FINDERA", "Muğla badem bahçeleri"),)),
    Material("YERFISTIGI", "yer fıstığı", ("yer fıstığı",), (
        ("PS", "ORG-PISTORA", "Osmaniye yer fıstığı tarlaları"),)),
    Material("KAKAO", "kakao tozu", (), (
        ("KK", "ORG-KAKAVIA", "İthal kakao çekirdeği (menşe belgesi sentetik)"),)),
    Material("SEKER", "şeker", (), (
        ("SK", "ORG-SEKERYA", "Orta Anadolu şeker pancarı üreticileri"),)),
    Material("YAG", "bitkisel yağ (ayçiçek)", (), (
        ("AY", "ORG-AYVELIN", "Trakya ayçiçeği üreticileri"),)),
    Material("SUSAM", "susam", ("susam",), (
        ("SM", "ORG-SIMSERA", "Antalya susam üreticileri"),)),
    Material("LESITIN", "emülgatör (soya lesitini)", ("soya",), (
        ("LS", "ORG-LESOVA", "İthal soya fasulyesi (menşe belgesi sentetik)"),)),
    Material("KURUUZUM", "kuru üzüm", (), (
        ("UZ", "ORG-UZERA", "Manisa çekirdeksiz üzüm bağları"),)),
]}


@dataclass(frozen=True)
class Family:
    code: str
    name: str
    shelf_days: int
    weights_g: tuple[int, ...]
    serving_g: int
    extras: tuple[str, ...]  # declared label ingredients that are not traced in the graph
    # carbohydrate, fat, protein, fiber, salt ranges per 100 g; sugar/saturated as fractions
    carb: tuple[float, float]
    fat: tuple[float, float]
    protein: tuple[float, float]
    fiber: tuple[float, float]
    salt: tuple[float, float]
    sugar_frac: tuple[float, float]
    sat_frac: tuple[float, float]
    moisture: tuple[float, float]
    variants: tuple[tuple[str, tuple[tuple[str, float], ...]], ...]


FAMILIES = {f.code: f for f in [
    Family("BIS", "bisküvi", 240, (90, 110, 125, 150), 30, ("kabartıcı (sodyum bikarbonat)", "tuz", "aroma verici"),
           (62, 72), (12, 20), (6, 10), (1.5, 6), (0.4, 0.9), (0.2, 0.4), (0.25, 0.5), (2.0, 4.5), (
               ("Tereyağı aromalı sütlü bisküvi", (("UN", .62), ("SEKER", .2), ("YAG", .12), ("SUT", .05))),
               ("Kakaolu fındıklı bisküvi", (("UN", .55), ("SEKER", .2), ("YAG", .12), ("FINDIK", .06), ("KAKAO", .05))),
               ("Yulaflı tam tahıllı bisküvi", (("UN", .4), ("YULAF", .3), ("SEKER", .14), ("YAG", .14))),
           )),
    Family("KRK", "kraker", 270, (80, 100, 120), 25, ("tuz", "maya"),
           (60, 74), (10, 22), (7, 11), (2, 5), (1.2, 2.2), (0.02, 0.08), (0.15, 0.4), (2.0, 4.0), (
               ("Susamlı tuzlu kraker", (("UN", .75), ("YAG", .12), ("SUSAM", .06))),
               ("Mısır ve pirinç unlu kraker", (("MISIR", .5), ("PIRINC", .35), ("YAG", .1))),
               ("Peynir aromalı kraker", (("UN", .7), ("YAG", .15), ("SUT", .08))),
           )),
    Family("GOF", "gofret", 300, (36, 40, 142, 160), 36, ("aroma verici", "tuz"),
           (55, 66), (25, 33), (5, 8), (1, 4), (0.1, 0.4), (0.4, 0.6), (0.3, 0.6), (1.0, 3.0), (
               ("Fındık kremalı gofret", (("SEKER", .3), ("UN", .3), ("YAG", .2), ("FINDIK", .1), ("SUT", .05), ("LESITIN", .005))),
               ("Kakao kremalı gofret", (("SEKER", .32), ("UN", .3), ("YAG", .22), ("KAKAO", .08), ("LESITIN", .005))),
               ("Sütlü krema dolgulu gofret", (("SEKER", .3), ("UN", .3), ("YAG", .2), ("SUT", .12), ("LESITIN", .005))),
           )),
    Family("BAR", "tahıl barı", 210, (30, 35, 40), 35, ("glikoz şurubu", "tuz"),
           (45, 62), (12, 22), (7, 22), (4, 9), (0.1, 0.5), (0.3, 0.5), (0.15, 0.35), (6.0, 11.0), (
               ("Yulaflı fındıklı tahıl barı", (("YULAF", .45), ("SEKER", .2), ("FINDIK", .15), ("YAG", .08))),
               ("Yer fıstıklı protein barı", (("YERFISTIGI", .3), ("SUT", .2), ("SEKER", .2), ("YULAF", .2))),
               ("Kuru üzümlü yulaf barı", (("YULAF", .5), ("KURUUZUM", .2), ("SEKER", .2), ("YAG", .06))),
           )),
    Family("CPS", "cips / ekstrüde atıştırmalık", 180, (40, 75, 110, 150), 30, ("tuz", "baharat karışımı"),
           (50, 68), (20, 34), (4, 8), (3, 6), (1.0, 1.8), (0.01, 0.06), (0.08, 0.15), (1.0, 2.5), (
               ("Klasik tuzlu patates cipsi", (("PATATES", .65), ("YAG", .33))),
               ("Peynir aromalı mısır çubuğu", (("MISIR", .7), ("YAG", .2), ("SUT", .04))),
               ("Fırınlanmış pirinç patlağı", (("PIRINC", .85), ("YAG", .08))),
           )),
    Family("KYM", "kuruyemiş karışımı", 300, (70, 150, 200), 30, ("tuz",),
           (12, 40), (35, 55), (14, 24), (6, 11), (0.0, 1.0), (0.1, 0.6), (0.08, 0.18), (3.0, 6.0), (
               ("Fındık, badem ve kuru üzüm karışımı", (("FINDIK", .35), ("BADEM", .35), ("KURUUZUM", .3))),
               ("Kavrulmuş yer fıstığı ve mısır karışımı", (("YERFISTIGI", .6), ("MISIR", .4))),
               ("Kavrulmuş badem ve susam karışımı", (("BADEM", .7), ("SUSAM", .3))),
           )),
    Family("KEK", "kek", 150, (35, 40, 180, 240), 40, ("kabartıcı", "koruyucu (potasyum sorbat)", "aroma verici"),
           (48, 58), (18, 26), (5, 8), (1, 3), (0.4, 0.9), (0.45, 0.65), (0.25, 0.45), (14.0, 22.0), (
               ("Kakaolu mini kek", (("UN", .35), ("SEKER", .28), ("YAG", .18), ("YUMURTA", .12), ("KAKAO", .04), ("SUT", .03))),
               ("Kuru üzümlü kek", (("UN", .38), ("SEKER", .26), ("YAG", .17), ("YUMURTA", .12), ("KURUUZUM", .07))),
               ("Fındıklı tereyağı aromalı kek", (("UN", .36), ("SEKER", .27), ("YAG", .17), ("YUMURTA", .12), ("FINDIK", .08))),
           )),
]}

SYLLABLES = ("ka", "lo", "mi", "ve", "ra", "nu", "ti", "sa", "do", "re", "fi", "la",
             "zo", "pe", "ni", "ru", "ta", "vo", "me", "li", "ze", "ko", "ba", "si")


@dataclass
class Params:
    seed: int = DEFAULT_SEED
    products: int = 60
    lots_per_product: int = 5
    start: date = date(2026, 8, 3)
    material_lot_interval_days: int = 12

    def as_dict(self) -> dict:
        return {"seed": self.seed, "products": self.products, "lots_per_product": self.lots_per_product,
                "start": self.start.isoformat(), "material_lot_interval_days": self.material_lot_interval_days}


@dataclass
class Build:
    nodes: list[dict] = field(default_factory=list)
    edges: list[dict] = field(default_factory=list)
    evidence: dict[str, dict] = field(default_factory=dict)
    # Independent production log: ingredient lot id -> finished lot ids that consumed it.
    consumers: dict[str, list[str]] = field(default_factory=dict)

    def node(self, **data) -> dict:
        data.setdefault("synthetic", True)
        self.nodes.append(data)
        return data

    def edge(self, source: str, target: str, kind: str, source_id: str, **extra) -> None:
        self.edges.append({"from": source, "to": target, "kind": kind, "source_id": source_id, **extra})

    def doc(self, doc_id: str, title: str, body: str, issuer_id: str, **extra) -> None:
        self.evidence[doc_id] = {"id": doc_id, "title": title, "body": "SENTETİK KAYIT. " + body,
                                 "synthetic": True, "issuer_id": issuer_id, **extra}


def _round(value: float, step: float) -> float:
    return round(round(value / step) * step, 2)


def _series_names(rng: random.Random, count: int, taken: set[str]) -> list[str]:
    names: list[str] = []
    while len(names) < count:
        name = "".join(rng.choice(SYLLABLES) for _ in range(3)).capitalize()
        if name not in taken:
            taken.add(name)
            names.append(name)
    return names


def _nutrition(rng: random.Random, fam: Family) -> dict:
    carb = _round(rng.uniform(*fam.carb), 1)
    fat = _round(rng.uniform(*fam.fat), 1)
    protein = _round(rng.uniform(*fam.protein), 0.1)
    fiber = _round(rng.uniform(*fam.fiber), 0.1)
    # Atwater-style factors keep energy consistent with the declared macros.
    energy = round(4 * carb + 9 * fat + 4 * protein + 2 * fiber)
    return {
        "energy_kcal": energy,
        "fat_g": fat,
        "saturated_fat_g": _round(fat * rng.uniform(*fam.sat_frac), 0.1),
        "carbohydrate_g": carb,
        "sugars_g": _round(carb * rng.uniform(*fam.sugar_frac), 0.1),
        "fiber_g": fiber,
        "protein_g": protein,
        "salt_g": _round(rng.uniform(*fam.salt), 0.01),
    }


def _canonical(data: dict) -> bytes:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def content_sha256(dataset: dict) -> str:
    """Hash of the whole dataset with the hash field itself blanked."""
    clone = json.loads(json.dumps(dataset))
    clone["dataset"]["generator"]["content_sha256"] = ""
    return hashlib.sha256(_canonical(clone)).hexdigest()


def generate(params: Params | None = None, starter_path: Path = STARTER_FIXTURE) -> dict:
    params = params or Params()
    if params.products < 7 or params.lots_per_product < 2:
        raise ValueError("En az 7 ürün (her aileden biri) ve ürün başına 2 parti gerekir.")
    rng = random.Random(params.seed)
    starter_bytes = starter_path.read_bytes()
    starter = json.loads(starter_bytes)
    b = Build()

    # Starter fixture is copied verbatim so printed FC-BIS-00x QR cards keep working.
    existing_nodes = {n["id"] for n in starter["nodes"]}
    org_ids = {o["id"] for o in starter["organizations"]}
    organizations = [dict(o) for o in starter["organizations"]]
    organizations += [{"id": oid, "name": name, "role": role, "synthetic": True}
                      for oid, name, role in ORGANIZATIONS if oid not in org_ids]
    org_name = {o["id"]: o["name"] for o in organizations}
    brands = [dict(x) for x in starter["brands"]]
    brands += [{"id": bid, "name": name, "owner_id": owner, "tagline": tagline, "synthetic": True}
               for bid, name, owner, tagline, _ in BRANDS]

    # Facilities and lines. FAB-01 already exists in the starter graph.
    line_for: dict[tuple[str, str], str] = {}
    for fac_id, label, org, lines in FACILITIES:
        if fac_id not in existing_nodes:
            b.node(id=fac_id, type="facility", label=label, organization_id=org,
                   facility_role="manufacturing")
        doc_id = f"EV-TESIS-{fac_id}"
        b.doc(doc_id, f"{org_name[org]} · {label} hat kayıt belgesi",
              f"{label} tesisinde kayıtlı üretim hatları: "
              + "; ".join(f"{line} ({', '.join(FAMILIES[f].name for f in fams)})" for line, fams in lines)
              + ". Hat kaydı, hatlar arası temizlik veya çapraz temas doğrulaması değildir.", org)
        for line_id, fams in lines:
            b.node(id=line_id, type="production_line", label=f"{label.split(' · ')[0]} · hat {line_id}",
                   facility_id=fac_id, organization_id=org, families=fams)
            b.edge(fac_id, line_id, "tesis hattı", doc_id)
            for fam in fams:
                line_for[(org, fam)] = line_id
    for market_id, label, org in MARKETS:
        if market_id not in existing_nodes:
            b.node(id=market_id, type="market", label=label, organization_id=org)

    # Ingredient lot calendar per (material, supplier). Lots are pruned later if unused.
    horizon = params.lots_per_product * 10 + 40
    material_lots: dict[tuple[str, str], list[dict]] = {}
    for code, mat in MATERIALS.items():
        for sup_code, org, origin_label in mat.suppliers:
            offset = rng.randrange(params.material_lot_interval_days)
            lots = []
            day = -30 + offset
            seq = 1
            while day < horizon:
                lots.append({"id": f"{code}-{sup_code}-{seq:02d}", "material": code, "supplier_code": sup_code,
                             "organization_id": org, "origin_label": origin_label,
                             "production_date": params.start + timedelta(days=day), "consumed_kg": 0.0})
                seq += 1
                day += params.material_lot_interval_days
            material_lots[(code, sup_code)] = lots

    def pick_material_lot(code: str, when: date) -> dict:
        mat = MATERIALS[code]
        sup_code = mat.suppliers[rng.randrange(len(mat.suppliers))][0]
        usable = [lot for lot in material_lots[(code, sup_code)]
                  if lot["production_date"] <= when - timedelta(days=2)]
        return usable[-1 - rng.randrange(min(2, len(usable)))]

    # Products: distribute evenly across families, round-robin over the brands carrying each.
    family_codes = list(FAMILIES)
    per_family = {code: params.products // len(family_codes) for code in family_codes}
    for code in family_codes[: params.products % len(family_codes)]:
        per_family[code] += 1
    taken_names = {br[1] for br in BRANDS} | {p.get("series", "") for p in starter["products"]}
    products: list[dict] = []
    product_recipes: dict[str, tuple[tuple[str, float], ...]] = {}
    for fam_code in family_codes:
        fam = FAMILIES[fam_code]
        carriers = [br for br in BRANDS if fam_code in br[4]]
        names = _series_names(rng, per_family[fam_code], taken_names)
        for i in range(per_family[fam_code]):
            bid, bname, owner, _, _ = carriers[i % len(carriers)]
            description, recipe = fam.variants[i % len(fam.variants)]
            pid = f"{fam_code}-{101 + i:03d}"
            allergens = sorted({a for m, _ in recipe for a in MATERIALS[m].allergens})
            nutrition = _nutrition(rng, fam)
            products.append({
                "id": pid, "name": f"{bname} {names[i]}", "family": fam_code, "family_name": fam.name,
                "ingredients": [MATERIALS[m].name for m, _ in recipe] + list(fam.extras),
                "warnings": allergens,
                "carbs_per_100g": nutrition["carbohydrate_g"],
                "brand_id": bid, "brand_name": bname, "series": names[i],
                "product_description": description,
                "manufacturer_id": owner, "manufacturer_name": org_name[owner],
                "net_weight_g": fam.weights_g[rng.randrange(len(fam.weights_g))],
                "serving_g": fam.serving_g,
                "nutrition_per_100g": nutrition,
                "nutrition_basis": "synthetic_label_declaration",
                "recipe_version": f"{pid}-R1",
                "recipe": [{"material": m, "ratio": r} for m, r in recipe],
                "synthetic": True,
                "allergen_declaration_status": "declared",
                "storage_instructions": "Serin ve kuru yerde, doğrudan güneş ışığından uzakta saklayınız.",
                "traceability_scope": "partial_demo",
                "cross_contact_assessment": "not_documented",
                "suitability_assessment": "not_performed",
                "featured": False,
            })
            product_recipes[pid] = recipe

    # Intentional gap: a few products omit one recipe allergen from the label.
    incomplete_products = []
    candidates = [p for p in products if p["warnings"]]
    for product in [candidates[i] for i in sorted(rng.sample(range(len(candidates)), 3))]:
        omitted = product["warnings"][-1]
        product["warnings"] = [w for w in product["warnings"] if w != omitted] + ["bilgi_yetersiz"]
        product["allergen_declaration_status"] = "incomplete"
        incomplete_products.append({"product_id": product["id"], "omitted_allergen": omitted})

    # Finished lots, production, shipments.
    finished: list[dict] = []
    analyses: list[dict] = []
    for p_index, product in enumerate(products):
        fam = FAMILIES[product["family"]]
        line_id = line_for[(product["manufacturer_id"], product["family"])]
        facility = next(f for f in FACILITIES if any(line == line_id for line, _ in f[3]))
        day = p_index % 9
        for k in range(1, params.lots_per_product + 1):
            day += rng.randint(4, 12)
            produced = params.start + timedelta(days=day)
            lot_id = f"{product['id']}-{k:02d}"
            packs = rng.randrange(1200, 6100, 100)
            mlc = f"{product['manufacturer_id'][4:6]}-{product['id'][4:]}-{produced:%y%m%d}-{k:02d}"
            lot = b.node(id=lot_id, type="finished_lot", label=f"{product['name']} · parti {k:02d}",
                         product_id=product["id"], production_date=produced.isoformat(),
                         best_before_date=(produced + timedelta(days=fam.shelf_days)).isoformat(),
                         manufacturer_lot_code=mlc, production_line_id=line_id, facility_id=facility[0],
                         recipe_version=product["recipe_version"], quantity_packs=packs)
            finished.append(lot)
            prod_id = f"URETIM-{lot_id}"
            ev = f"EV-{lot_id}"
            b.node(id=prod_id, type="production", label=f"{org_name[product['manufacturer_id']].split()[0]} · "
                                                          f"{product['name']} üretimi / {k:02d}")
            b.edge(line_id, prod_id, "hatta üretim", ev)
            used = []
            mass_kg = packs * product["net_weight_g"] / 1000
            for code, ratio in product_recipes[product["id"]]:
                mlot = pick_material_lot(code, produced)
                qty = round(mass_kg * ratio, 1)
                mlot["consumed_kg"] += qty
                b.consumers.setdefault(mlot["id"], []).append(lot_id)
                b.edge(mlot["id"], prod_id, "üretim girdisi", ev, quantity=qty, unit="kg")
                used.append(f"{mlot['id']} ({MATERIALS[code].name}, {qty} kg)")
            b.edge(prod_id, lot_id, "üretim çıktısı", ev)
            b.doc(ev, f"{org_name[product['manufacturer_id']]} · {product['name']} / {lot_id} üretim kaydı",
                  f"{facility[1]} tesisinde {produced.isoformat()} tarihinde {line_id} hattında {product['name']} "
                  f"({product['product_description']}) üretilmiştir. Bitmiş parti: {lot_id}; tesis parti kodu: {mlc}; "
                  f"reçete sürümü: {product['recipe_version']}; miktar: {packs} paket, paket başına "
                  f"{product['net_weight_g']} g. Grafla izlenen girdiler: {', '.join(used)}. Etiket içerik beyanı: "
                  f"{', '.join(product['ingredients'])}. Yardımcı girdilerin tedarik zinciri modellenmemiştir. "
                  f"Alerjen beyanı durumu: {product['allergen_declaration_status']}. Ortak hat çapraz temas "
                  f"incelemesi ve laboratuvar sonucu bu belgede bulunmaz.", product["manufacturer_id"])

            # Shipments: about a third of lots are split between two stores.
            split = rng.random() < 0.35
            stores = rng.sample(range(len(MARKETS)), 2 if split else 1)
            shares = [packs] if not split else [packs // 2 // 100 * 100, packs - packs // 2 // 100 * 100]
            for s_index, (m_index, share) in enumerate(zip(stores, shares), start=1):
                carrier_id, carrier = CARRIERS[rng.randrange(len(CARRIERS))]
                market_id, market_label, _ = MARKETS[m_index]
                ship_id = f"SEVK-{lot_id}-{s_index}"
                ship_ev = f"EV-{ship_id}"
                shipped = produced + timedelta(days=rng.randint(1, 5))
                b.node(id=ship_id, type="transport", label=f"{carrier} · {product['name']} sevkiyatı / {k:02d}-{s_index}",
                       organization_id=carrier_id, shipment_date=shipped.isoformat(), quantity_packs=share)
                b.edge(lot_id, ship_id, "sevkiyat", ship_ev, quantity=share, unit="paket")
                b.edge(ship_id, market_id, "market teslimi", ship_ev, quantity=share, unit="paket")
                b.doc(ship_ev, f"{carrier} · {lot_id} sevkiyat belgesi {s_index}",
                      f"{carrier} tarafından {shipped.isoformat()} tarihinde {lot_id} partisinden {share} paket "
                      f"{product['name']} {market_label} adresine teslim edilmiştir. Bu belge sıcaklık kaydı "
                      f"veya ürün güvenliği onayı değildir.", carrier_id)

            analyses.extend(_lot_analyses(rng, b, product, lot, fam))

    # Ingredient lot nodes (only those consumed), with upstream origin and processing site.
    consumed = [lot for lots in material_lots.values() for lot in lots if lot["id"] in b.consumers]
    supplier_sites: set[str] = set()
    origins: set[str] = set()
    for mlot in consumed:
        mat = MATERIALS[mlot["material"]]
        site_id = f"TESIS-{mlot['organization_id'][4:]}"
        origin_id = f"KAYNAK-{mlot['material']}-{mlot['supplier_code']}"
        if site_id not in supplier_sites:
            supplier_sites.add(site_id)
            b.node(id=site_id, type="facility", label=f"{org_name[mlot['organization_id']]} · işleme tesisi",
                   organization_id=mlot["organization_id"], facility_role="supplier_processing")
        if origin_id not in origins:
            origins.add(origin_id)
            b.node(id=origin_id, type="farm", label=mlot["origin_label"], material=mlot["material"])
        capacity = math.ceil(mlot["consumed_kg"] * 1.15 / 500) * 500 + 500
        ev = f"EV-{mlot['id']}"
        b.node(id=mlot["id"], type="ingredient_lot", label=f"{mat.name.capitalize()} partisi {mlot['id']}",
               material=mlot["material"], organization_id=mlot["organization_id"],
               production_date=mlot["production_date"].isoformat(), quantity=capacity, unit="kg")
        b.edge(origin_id, mlot["id"], "hammadde kaynağı", ev)
        b.edge(site_id, mlot["id"], "işleme", ev)
        b.doc(ev, f"{org_name[mlot['organization_id']]} · {mlot['id']} hammadde kabul kaydı",
              f"{mlot['origin_label']} kaynağından gelen ürün {org_name[mlot['organization_id']]} tarafından "
              f"{mlot['production_date'].isoformat()} tarihinde işlenerek {mlot['id']} {mat.name} partisi "
              f"({capacity} kg) oluşturulmuştur. Bu belge kaynak ve işleme kaydıdır; laboratuvar analiz raporu "
              f"veya uygunluk onayı değildir.", mlot["organization_id"])

    scenarios, risk_cases, gaps = _scenarios(rng, b, products, finished, incomplete_products, analyses)

    nodes = [dict(n) for n in starter["nodes"]] + b.nodes
    edges = [dict(e) for e in starter["edges"]] + b.edges
    evidence = [dict(e) for e in starter["evidence"]] + [b.evidence[k] for k in sorted(b.evidence)]
    starter_products = [dict(p, featured=True, family="BIS", family_name="bisküvi") for p in starter["products"]]
    all_products = starter_products + products
    node_types: dict[str, int] = {}
    for node in nodes:
        node_types[node["type"]] = node_types.get(node["type"], 0) + 1
    dataset = {
        "dataset": {
            "id": "foodchain-synthetic-large-v1",
            "synthetic": True,
            "description": "Deterministik üreticiyle oluşturulmuş kurgusal marka, ürün, parti, tedarik ve analiz "
                           "kayıtları. Gerçek ürün, kuruluş veya laboratuvar sonucu değildir.",
            "traceability_scope": "partial_demo",
            "untraced_materials_note": "Reçetedeki izlenen ana girdiler grafa bağlıdır; tuz, aroma, kabartıcı gibi "
                                       "yardımcı girdilerin tedarik geçmişi modellenmemiştir.",
            "generator": {
                "name": GENERATOR_NAME, "version": GENERATOR_VERSION, "schema_version": SCHEMA_VERSION,
                "params": params.as_dict(),
                "starter_fixture_sha256": hashlib.sha256(starter_bytes).hexdigest(),
                "intentional_gaps": gaps,
                "counts": {
                    "brands": len(brands), "organizations": len(organizations),
                    "products": len(all_products), "generated_products": len(products),
                    "families": len({p["family"] for p in all_products}),
                    "finished_lots": node_types.get("finished_lot", 0),
                    "nodes": len(nodes), "edges": len(edges), "evidence": len(evidence),
                    "analyses": len(analyses), "risk_cases": len(starter["risk_cases"]) + len(risk_cases),
                    "scenarios": len(scenarios),
                    "node_types": dict(sorted(node_types.items())),
                },
                "content_sha256": "",
            },
        },
        "brands": brands,
        "organizations": organizations,
        "products": all_products,
        "nodes": nodes,
        "edges": edges,
        "evidence": evidence,
        "risk_cases": [dict(r) for r in starter["risk_cases"]] + risk_cases,
        "analyses": analyses,
        "scenarios": scenarios,
    }
    dataset["dataset"]["generator"]["content_sha256"] = content_sha256(dataset)
    return dataset


def _lot_analyses(rng: random.Random, b: Build, product: dict, lot: dict, fam: Family) -> list[dict]:
    """Synthetic lab results. Absence of a record means 'no report', never 'safe'.

    No legal limits are generated; results carry no pass/fail verdict.
    """
    roll = rng.random()
    if roll < 0.35:
        return []  # no report for this lot
    lab_id, lab_name = (("ORG-ANLIVA", "Anliva") if rng.random() < 0.6 else ("ORG-KALVION", "Kalvion"))
    report_id = f"RAP-{lot['id']}-1"
    sample_id = f"NMN-{lot['id']}-1"
    sampled = date.fromisoformat(lot["production_date"]) + timedelta(days=1)
    recipe_materials = {r["material"] for r in product["recipe"]}
    planned = [("nem", "gravimetrik kurutma (sentetik yöntem kodu M-01)", "%", 0.1, fam.moisture)]
    if recipe_materials & {"FINDIK", "BADEM", "YERFISTIGI"}:
        planned.append(("aflatoksin B1", "HPLC-FLD (sentetik yöntem kodu M-07)", "µg/kg", 0.5, (0.6, 3.0)))
    if not any("gluten" in MATERIALS[m].allergens for m in recipe_materials):
        planned.append(("gluten", "ELISA (sentetik yöntem kodu M-12)", "mg/kg", 5.0, (6.0, 18.0)))
    results = []
    lines = []
    for i, (parameter, method, unit, loq, value_range) in enumerate(planned, start=1):
        if parameter == "nem":
            status, value = "quantified", _round(rng.uniform(*value_range), 0.1)
        elif rng.random() < 0.15:
            status, value = "not_measured", None
        elif rng.random() < 0.8:
            status, value = "not_detected", None
        else:
            status, value = "quantified", _round(rng.uniform(*value_range), 0.1)
        results.append({
            "id": f"{report_id}-P{i}", "lot_id": lot["id"], "sample_id": sample_id, "lab_id": lab_id,
            "report_id": report_id, "report_version": 1, "evidence_id": f"EV-{report_id}",
            "parameter": parameter, "method": method, "unit": unit, "loq": loq,
            "result_status": status, "value": value, "sampled_on": sampled.isoformat(),
            "threshold": None, "threshold_basis": "none_defined", "synthetic": True,
        })
        shown = {"quantified": f"{value} {unit}", "not_detected": f"tespit edilmedi (LOQ {loq} {unit})",
                 "not_measured": "ölçülmedi"}[status]
        lines.append(f"{parameter}: {shown}")
    b.doc(f"EV-{report_id}", f"{lab_name} · {lot['id']} analiz raporu",
          f"{sample_id} numunesi {sampled.isoformat()} tarihinde {lot['id']} partisinden alınmıştır. Sonuçlar: "
          + "; ".join(lines) + ". Rapor yasal uygunluk veya klinik güvenlik değerlendirmesi içermez.",
          lab_id, report_id=report_id, report_version=1)
    return results


def _scenarios(rng: random.Random, b: Build, products: list[dict], finished: list[dict],
               incomplete_products: list[dict], analyses: list[dict]) -> tuple[list[dict], list[dict], dict]:
    family_of = {lot["id"]: lot["product_id"].split("-")[0] for lot in finished}
    product_of = {lot["id"]: lot["product_id"] for lot in finished}
    scenarios: list[dict] = []
    risk_cases: list[dict] = []

    def negatives(affected: list[str]) -> list[str]:
        affected_products = {product_of[a] for a in affected}
        pool = sorted(lot["id"] for lot in finished
                      if lot["product_id"] in affected_products and lot["id"] not in affected)
        return pool[:6]

    # Shared ingredient lot spanning the most product families.
    shared_id = max(sorted(b.consumers), key=lambda lid: (len({family_of[x] for x in b.consumers[lid]}),
                                                          len(b.consumers[lid])))
    shared = sorted(set(b.consumers[shared_id]))
    # Single-lot case: re-point one production input to a dedicated one-off ingredient lot.
    target_lot = finished[len(finished) // 2]
    prod_id = f"URETIM-{target_lot['id']}"
    input_edge = next(e for e in b.edges if e["to"] == prod_id and e["kind"] == "üretim girdisi")
    old_lot_id = input_edge["from"]
    old_node = next(n for n in b.nodes if n["id"] == old_lot_id)
    single_id = f"{old_lot_id.rsplit('-', 1)[0]}-X1"
    b.consumers[old_lot_id].remove(target_lot["id"])
    b.consumers[single_id] = [target_lot["id"]]
    input_edge["from"] = single_id
    prod_doc = b.evidence[input_edge["source_id"]]  # keep the production record in sync with the graph
    prod_doc["body"] = prod_doc["body"].replace(f"{old_lot_id} (", f"{single_id} (")
    b.node(**{**old_node, "id": single_id, "label": old_node["label"].replace(old_lot_id, single_id),
              "quantity": math.ceil(input_edge["quantity"] / 100) * 100 + 100})
    for e in [e for e in b.edges if e["to"] == old_lot_id]:
        b.edge(e["from"], single_id, e["kind"], f"EV-{single_id}")
    old_doc = b.evidence[f"EV-{old_lot_id}"]
    b.doc(f"EV-{single_id}", old_doc["title"].replace(old_lot_id, single_id),
          old_doc["body"].removeprefix("SENTETİK KAYIT. ").replace(old_lot_id, single_id)
          + " Parti tek bir üretim siparişi için ayrılmıştır.", old_doc["issuer_id"])
    if not b.consumers[old_lot_id]:  # keep the graph free of orphan ingredient lots
        raise RuntimeError("Tek lot senaryosu bir hammadde partisini boşa çıkardı; seed değiştirin.")

    for case_id, subject, affected, title in (
        ("RISK-SHARED-01", shared_id, shared, "Ortak hammadde partisinde kalite incelemesi"),
        ("RISK-SINGLE-01", single_id, [target_lot["id"]], "Tek siparişe ayrılmış hammadde partisinde inceleme"),
    ):
        risk_cases.append({
            "id": case_id, "subject_lot_id": subject, "hazard_code": "DEMO_QUALITY_HOLD", "title": title,
            "reason": f"Sentetik senaryoda {subject} partisinin kalite incelemesine alındığı varsayılmıştır.",
            "status": "investigating", "source_evidence_ids": [f"EV-{subject}"], "synthetic": True,
        })
        scenarios.append({
            "id": f"SCN-{case_id}", "kind": "risk_impact", "case_id": case_id, "subject_lot_id": subject,
            "expected_affected_lot_ids": sorted(set(affected)),
            "expected_families": sorted({family_of[a] for a in affected}),
            "negative_lot_ids": negatives(affected),
            "expected_basis": "generator_production_log",
        })

    # Missing origin: one consumed ingredient lot loses its upstream origin edge.
    origin_victim = sorted(lid for lid in b.consumers if lid not in (shared_id, single_id))[0]
    b.edges = [e for e in b.edges if not (e["to"] == origin_victim and e["kind"] == "hammadde kaynağı")]
    next(n for n in b.nodes if n["id"] == origin_victim)["origin_status"] = "undocumented"
    scenarios.append({"id": "SCN-MISSING-ORIGIN-01", "kind": "missing_origin", "ingredient_lot_id": origin_victim,
                      "affected_lot_ids": sorted(set(b.consumers[origin_victim])),
                      "expected_behavior": "Kaynak sorusunda bu girdi için köken yolu bulunmamalı; sistem eksikliği "
                                           "gizlememeli."})

    # Missing evidence: one shipment edge references a document that does not exist.
    victim_lot = finished[-1]["id"]
    missing_doc = f"EV-SEVK-{victim_lot}-1"
    del b.evidence[missing_doc]
    scenarios.append({"id": "SCN-MISSING-EVIDENCE-01", "kind": "missing_evidence", "lot_id": victim_lot,
                      "evidence_id": missing_doc,
                      "expected_behavior": "Graf ilişkisi görünür kalır; retrieval eksik kaynak belgesini bildirir."})

    for item in incomplete_products:
        scenarios.append({"id": f"SCN-ALLERGEN-{item['product_id']}", "kind": "incomplete_allergen_declaration",
                          **item, "expected_behavior": "Etiket uyarısı reçete alerjenini kapsamıyor; ürün "
                                                      "'bilgi_yetersiz' göstermeli, alerjensiz sayılmamalı."})

    # Conflicting analysis: a second lab reports a quantified value where the first found none.
    gluten_nd = next((a for a in analyses if a["parameter"] == "gluten" and a["result_status"] == "not_detected"), None)
    if gluten_nd:
        report_id = f"RAP-{gluten_nd['lot_id']}-2"
        other_lab = "ORG-KALVION" if gluten_nd["lab_id"] == "ORG-ANLIVA" else "ORG-ANLIVA"
        conflict = dict(gluten_nd, id=f"{report_id}-P1", lab_id=other_lab, report_id=report_id,
                        sample_id=f"NMN-{gluten_nd['lot_id']}-2", evidence_id=f"EV-{report_id}",
                        result_status="quantified", value=11.0)
        analyses.append(conflict)
        b.doc(f"EV-{report_id}", f"{other_lab[4:].capitalize()} · {gluten_nd['lot_id']} ikinci analiz raporu",
              f"{conflict['sample_id']} numunesinde gluten 11.0 mg/kg ölçülmüştür. Aynı partinin önceki "
              f"raporunda gluten tespit edilmemiştir. Rapor yasal uygunluk değerlendirmesi içermez.",
              other_lab, report_id=report_id, report_version=1)
        scenarios.append({"id": "SCN-CONFLICTING-ANALYSIS-01", "kind": "conflicting_analysis",
                          "lot_id": gluten_nd["lot_id"], "parameter": "gluten",
                          "report_ids": [gluten_nd["report_id"], report_id],
                          "expected_behavior": "Parametre özeti 'conflicting' olmalı; tek sonuç seçilmemeli."})

    reported = {a["lot_id"] for a in analyses}
    no_report = sorted(lot["id"] for lot in finished if lot["id"] not in reported)
    scenarios.append({"id": "SCN-NO-REPORT", "kind": "no_analysis_report", "lot_ids": no_report[:10],
                      "total_lots_without_report": len(no_report),
                      "expected_behavior": "Rapor yokluğu 'uygun' veya 'güvenli' olarak yorumlanmamalı."})
    gaps = {"missing_evidence_ids": [missing_doc], "undocumented_origin_lot_ids": [origin_victim],
            "incomplete_allergen_product_ids": [i["product_id"] for i in incomplete_products]}
    return scenarios, risk_cases, gaps


# --- Validation ------------------------------------------------------------------------------

RESULT_STATUSES = {"quantified", "not_detected", "not_measured"}


def validate(data: dict) -> list[str]:
    """Return human-readable integrity errors; an empty list means the dataset is consistent."""
    import networkx as nx

    errors: list[str] = []
    gaps = data.get("dataset", {}).get("generator", {}).get("intentional_gaps", {})
    allowed_missing = set(gaps.get("missing_evidence_ids", []))
    index: dict[str, dict[str, dict]] = {}
    for kind in ("brands", "organizations", "products", "nodes", "evidence", "risk_cases", "analyses", "scenarios"):
        seen: dict[str, dict] = {}
        for item in data.get(kind, []):
            if item["id"] in seen:
                errors.append(f"{kind}: yinelenen kimlik {item['id']}")
            seen[item["id"]] = item
        index[kind] = seen
    orgs, brands, products, nodes, evidence = (index[k] for k in ("organizations", "brands", "products", "nodes", "evidence"))

    for p in products.values():
        if brands.get(p["brand_id"], {}).get("name") != p["brand_name"]:
            errors.append(f"{p['id']}: marka adı/kimliği uyuşmuyor")
        if p["manufacturer_id"] not in orgs:
            errors.append(f"{p['id']}: üretici kuruluşu yok")
        n = p["nutrition_per_100g"]
        if not (n["sugars_g"] <= n["carbohydrate_g"] and n["saturated_fat_g"] <= n["fat_g"]
                and n["carbohydrate_g"] == p["carbs_per_100g"]):
            errors.append(f"{p['id']}: besin beyanı tutarsız")
        if not p.get("synthetic"):
            errors.append(f"{p['id']}: sentetik etiketi yok")
    for b in brands.values():
        if b["owner_id"] not in orgs:
            errors.append(f"{b['id']}: marka sahibi kuruluş yok")

    for node in nodes.values():
        if node.get("organization_id") and node["organization_id"] not in orgs:
            errors.append(f"{node['id']}: kuruluş referansı çözülmüyor")
        if node["type"] == "finished_lot":
            if node.get("product_id") not in products:
                errors.append(f"{node['id']}: product_id çözülmüyor")
            if not node["production_date"] < node["best_before_date"]:
                errors.append(f"{node['id']}: TETT üretim tarihinden önce")

    g = nx.MultiDiGraph()
    g.add_nodes_from(nodes)
    output_of = {e["from"]: e["to"] for e in data["edges"] if e["kind"] == "üretim çıktısı"}
    shipped: dict[str, int] = {}
    consumed: dict[str, float] = {}
    for e in data["edges"]:
        if e["from"] not in nodes or e["to"] not in nodes:
            errors.append(f"kenar çözülmüyor: {e['from']} -> {e['to']}")
            continue
        if not e.get("source_id"):
            errors.append(f"kaynaksız kenar: {e['from']} -> {e['to']}")
        elif e["source_id"] not in evidence and e["source_id"] not in allowed_missing:
            errors.append(f"kenar kanıtı yok: {e['source_id']}")
        g.add_edge(e["from"], e["to"])
        if e["kind"] == "sevkiyat" and "quantity" in e:
            shipped[e["from"]] = shipped.get(e["from"], 0) + e["quantity"]
        if e["kind"] == "üretim girdisi" and "quantity" in e:
            consumed[e["from"]] = consumed.get(e["from"], 0) + e["quantity"]
            output = output_of.get(e["to"])
            src = nodes[e["from"]]
            if output and src.get("production_date") and src["production_date"] > nodes[output]["production_date"]:
                errors.append(f"{e['from']}: girdi partisi ürün partisinden sonra üretilmiş ({output})")
            if e.get("unit") != "kg":
                errors.append(f"{e['from']} -> {e['to']}: girdi birimi kg değil")
    if not nx.is_directed_acyclic_graph(g):
        errors.append("graf döngü içeriyor")
    for lot_id, total in shipped.items():
        if total > nodes[lot_id].get("quantity_packs", total):
            errors.append(f"{lot_id}: sevk edilen paket parti miktarını aşıyor")
    for lot_id, total in consumed.items():
        capacity = nodes[lot_id].get("quantity")
        if capacity is not None and total > capacity:
            errors.append(f"{lot_id}: tüketilen miktar parti miktarını aşıyor")

    for a in index["analyses"].values():
        if a["lot_id"] not in nodes:
            errors.append(f"{a['id']}: analiz partisi yok")
        if a["evidence_id"] not in evidence:
            errors.append(f"{a['id']}: analiz rapor belgesi yok")
        if a["result_status"] not in RESULT_STATUSES:
            errors.append(f"{a['id']}: bilinmeyen sonuç durumu {a['result_status']}")
        if (a["value"] is not None) != (a["result_status"] == "quantified"):
            errors.append(f"{a['id']}: değer yalnız ölçülmüş sonuçta bulunmalı")
        if not a.get("unit"):
            errors.append(f"{a['id']}: birim yok")
    for r in index["risk_cases"].values():
        if r["subject_lot_id"] not in nodes:
            errors.append(f"{r['id']}: risk öznesi yok")
        for ev in r["source_evidence_ids"]:
            if ev not in evidence:
                errors.append(f"{r['id']}: risk kanıtı yok {ev}")
    for s in index["scenarios"].values():
        for lot_id in s.get("expected_affected_lot_ids", []) + s.get("negative_lot_ids", []):
            if lot_id not in nodes:
                errors.append(f"{s['id']}: senaryo partisi yok {lot_id}")
        if set(s.get("expected_affected_lot_ids", [])) & set(s.get("negative_lot_ids", [])):
            errors.append(f"{s['id']}: negatif örnek beklenen kümede")
    generator = data.get("dataset", {}).get("generator")
    if generator and generator.get("content_sha256") != content_sha256(data):
        errors.append("content_sha256 içerikle uyuşmuyor")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Geniş sentetik FoodChain kataloğunu üretir ve doğrular")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--products", type=int, default=60)
    parser.add_argument("--lots-per-product", type=int, default=5)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", type=Path, help="Yalnız mevcut bir veri setini doğrula")
    args = parser.parse_args(argv)

    if args.check:
        data = json.loads(args.check.read_text(encoding="utf-8"))
        errors = validate(data)
        for error in errors:
            print("HATA:", error, file=sys.stderr)
        print(json.dumps(data["dataset"].get("generator", {}).get("counts", {}), ensure_ascii=False, indent=2))
        return 1 if errors else 0

    started = time.perf_counter()
    data = generate(Params(seed=args.seed, products=args.products, lots_per_product=args.lots_per_product))
    errors = validate(data)
    elapsed = time.perf_counter() - started
    if errors:
        for error in errors:
            print("HATA:", error, file=sys.stderr)
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    gen = data["dataset"]["generator"]
    print(json.dumps({"output": str(args.output), "content_sha256": gen["content_sha256"],
                      "seconds": round(elapsed, 2), "counts": gen["counts"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
