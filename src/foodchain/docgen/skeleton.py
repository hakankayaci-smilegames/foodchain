"""Document skeletons (design 2026-12-04, §7.3 and §11.1).

A skeleton holds every value a generated document may contain: the scenario facts from the dataset
records (never changed) and 'decor' — realistic details the scenarios never mention (vehicle plate,
moisture, shift, address...), drawn deterministically from a RNG seeded with the evidence id.
The LLM writes language and layout only; check_content rejects any number or code not in the skeleton.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from foodchain import app as store
from foodchain.rag.validate import FORBIDDEN

KIND_TITLES = {
    "raw_material_receipt": "Hammadde kabul kaydı",
    "production_record": "Üretim kaydı",
    "line_cleaning": "Hat geçiş temizliği kaydı",
    "lab_report": "Laboratuvar analiz raporu",
    "halal_certificate": "Helal uygunluk belgesi",
    "shipment": "Sevk irsaliyesi",
    "facility_record": "Tesis ve hat kaydı",
}
KIND_CODES = {"raw_material_receipt": "HK", "production_record": "UK", "line_cleaning": "TM", "lab_report": "AR",
              "halal_certificate": "HB", "shipment": "SI", "facility_record": "TK"}
PLACES = {"Gebze": ("Gebze", "Kocaeli", 41), "Selçuklu": ("Selçuklu", "Konya", 42), "Karatay": ("Karatay", "Konya", 42),
          "Konya": ("Selçuklu", "Konya", 42), "Mersin": ("Akdeniz", "Mersin", 33), "Eskişehir": ("Tepebaşı", "Eskişehir", 26),
          "Bolu": ("Merkez", "Bolu", 14), "Mengen": ("Mengen", "Bolu", 14), "Ceyhan": ("Ceyhan", "Adana", 1),
          "Manisa": ("Yunusemre", "Manisa", 45), "Bursa": ("Nilüfer", "Bursa", 16), "İzmir": ("Bornova", "İzmir", 35),
          "Afyon": ("Merkez", "Afyonkarahisar", 3), "Trabzon": ("Ortahisar", "Trabzon", 61), "Giresun": ("Merkez", "Giresun", 28)}
AREA_CODES = {"Kocaeli": 262, "Konya": 332, "Mersin": 324, "Eskişehir": 222, "Bolu": 374, "Adana": 322,
              "Manisa": 236, "Bursa": 224, "İzmir": 232, "Afyonkarahisar": 272, "Trabzon": 462, "Giresun": 454}
STREETS = ("Organize Sanayi Bölgesi 3. Cadde", "Sanayi Mahallesi Değirmen Sokak", "İstasyon Caddesi", "Tarım Yolu Küme Evleri",
           "Lojistik Merkezi 2. Blok", "Fabrikalar Caddesi")
DAIRY_LOTS = ("SUT-", "AYR-", "YOG-", "PNR-")  # chilled products ship in the cold chain

DOCUMENT_PROMPT = """Sen gıda sektöründe resmî kayıt ve belge hazırlayan deneyimli bir kalite uzmanısın.
Sana bir belgenin İSKELETİ verilir: belge türü, düzenleyen kuruluş, tarih, belge numarası, kayıt gerçekleri (facts) ve
ayrıntılar (decor). Bu iskeletten Türkiye'de bir gıda işletmesinin gerçekten kullanacağı biçimde, inandırıcı,
resmî üslupta bir belge içeriği yaz.

Kurallar:
1. Yalnız iskeletteki değerleri kullan. İskelette olmayan hiçbir sayı, tarih, saat, miktar, yüzde, sıcaklık, belge/parti
   kodu YAZMA. Tarihleri "6 Kasım 2026" gibi Türkçe yazabilirsin; değerleri yuvarlama ya da dönüştürme.
2. Kayıt gerçeklerini (temizliğin nasıl doğrulandığı, analiz sonucu, belge kapsamı, alerjen beyanları, geçerlilik
   tarihleri) olduğu gibi aktar; yorum ekleme, daha iyi ya da daha kötü gösterme. Bilgi yoksa "kayıtlı değildir" yaz.
3. "Güvenli", "risk yok", "uygundur" gibi kayıtta olmayan değerlendirmeler ekleme (kayıtta "uygun" yazıyorsa aynen aktar).
4. Belge türüne uygun bölümler kullan (ör. sevk irsaliyesinde gönderen/alıcı/taşıma; analiz raporunda numune/yöntem/sonuç;
   temizlik kaydında hat/geçiş/yöntem/kontrol). 2-4 bölüm, her bölümde 1-3 kısa paragraf.
5. Tablo: belge türünün tipik tablosu (en çok 10 satır, 2-5 sütun), hücrelerde iskeletteki değerler.
6. notes: en çok 2 kısa not (ör. kaydın dayanağı, saklama süresi yazma — sayı uydurma yasak).
7. signatory_role: imzalayan kişinin görevi (isim yazma).
Çıktı yalnız şu JSON olsun:
{"title": "...", "sections": [{"heading": "...", "paragraphs": ["..."]}], "table": {"columns": ["..."], "rows": [["..."]]},
 "notes": ["..."], "signatory_role": "..."}"""

_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_CODE = re.compile(r"\b[A-ZÇĞİÖŞÜ]{2,}(?:-[A-Z0-9ÇĞİÖŞÜ]+)+\b")
_THOUSANDS = re.compile(r"^\d{1,3}(?:\.\d{3})+$")


# ---------------------------------------------------------------------------------------------
# helpers

def _org(org_id: str | None) -> dict:
    return store.one_record("organizations", org_id or "") or {}


def _node(node_id: str | None) -> dict:
    return store.one_record("nodes", node_id or "") or {}


def _label(node_id: str | None) -> str:
    return _node(node_id).get("label", node_id or "")


def _edges(evidence_id: str) -> list[dict]:
    return [e for e in store.all_records("edges") if e.get("source_id") == evidence_id]


def kind_of(evidence_id: str) -> str:
    rest = evidence_id.removeprefix("EV-")
    for prefix, kind in (("SEVK-", "shipment"), ("HLL-", "halal_certificate"), ("TMZ-", "line_cleaning"),
                         ("RAP-", "lab_report"), ("FAB-", "facility_record")):
        if rest.startswith(prefix):
            return kind
    node_type = _node(rest).get("type")
    if node_type == "ingredient_lot":
        return "raw_material_receipt"
    if node_type == "finished_lot":
        return "production_record"
    types = {_node(e["to"]).get("type") for e in _edges(evidence_id)}
    if types & {"production", "finished_lot"}:
        return "production_record"
    if "facility" in types and "ingredient_lot" not in types:
        return "facility_record"
    return "raw_material_receipt"


def _place(rng: random.Random, *texts: str) -> tuple[str, str, int]:
    joined = " ".join(t for t in texts if t)
    for token, place in PLACES.items():
        if token in joined:
            return place
    return rng.choice(list(PLACES.values()))


def _plate(rng: random.Random, code: int) -> str:
    letters = "".join(rng.choice("ABCDEFGHJKLMNPRSTUVYZ") for _ in range(rng.choice((2, 3))))
    return f"{code:02d} {letters} {rng.randint(100, 9899)}"


def _time(rng: random.Random, start: int, end: int) -> str:
    return f"{rng.randint(start, end):02d}:{rng.choice((0, 10, 15, 20, 30, 40, 45, 50)):02d}"


def _plus(iso: str | None, days: int) -> str | None:
    return (date.fromisoformat(iso) + timedelta(days=days)).isoformat() if iso else None


# ---------------------------------------------------------------------------------------------
# skeleton

def _facts(kind: str, evidence: dict) -> tuple[dict, str | None, str | None]:
    """(facts, main date, the organization issuing the document)."""
    eid = evidence["id"]
    rest = eid.removeprefix("EV-")
    edges = _edges(eid)
    if kind == "raw_material_receipt":
        node = _node(rest) or _node(next((e["to"] for e in edges if _node(e["to"]).get("type") == "ingredient_lot"), None))
        farm = next((e["from"] for e in edges if _node(e["from"]).get("type") == "farm"), None)
        plant = next((e["from"] for e in edges if _node(e["from"]).get("type") == "facility"), None)
        facts = {"parti": node.get("id"), "hammadde": node.get("material") or node.get("label"), "miktar": node.get("quantity"),
                 "birim": node.get("unit"), "kabul_tarihi": node.get("production_date"), "kaynak": _label(farm) if farm else None,
                 "isleyen_tesis": _label(plant) if plant else None}
        return facts, node.get("production_date"), node.get("organization_id") or evidence.get("issuer_id")
    if kind == "production_record":
        lot = _node(rest) or _node(next((e["to"] for e in edges if _node(e["to"]).get("type") == "finished_lot"), None))
        product = store.one_record("products", lot.get("product_id", "")) or {}
        inputs = [e["from"] for e in edges if _node(e["from"]).get("type") == "ingredient_lot"]
        facts = {"parti": lot.get("id"), "urun": product.get("name"), "urun_tanimi": product.get("product_description"),
                 "uretim_tarihi": lot.get("production_date"), "son_tuketim_tarihi": lot.get("best_before_date"),
                 "tesis_parti_kodu": lot.get("manufacturer_lot_code"), "miktar_paket": lot.get("quantity_packs"),
                 "paket_gramaj_g": product.get("net_weight_g"), "hat": _label(lot.get("production_line_id")),
                 "tesis": _label(lot.get("facility_id")), "izlenen_girdiler": [f"{_label(i)}" for i in inputs],
                 "icindekiler": product.get("ingredients"), "alerjen_beyani": product.get("warnings"),
                 "onlem_beyani": product.get("may_contain"), "paket_beyanlari": product.get("label_claims")}
        return facts, lot.get("production_date"), product.get("manufacturer_id") or evidence.get("issuer_id")
    if kind == "shipment":
        transport = _node(next((e["to"] for e in edges if _node(e["to"]).get("type") == "transport"), None)) or _node(
            rest.replace("SEVK-", "SEVK-"))
        lot = next((e["from"] for e in edges if _node(e["from"]).get("type") == "finished_lot"), None)
        market = next((e["to"] for e in edges if _node(e["to"]).get("type") == "market"), None)
        lot_node = _node(lot)
        product = store.one_record("products", lot_node.get("product_id", "")) or {}
        facts = {"parti": lot, "urun": product.get("name"), "sevk_tarihi": transport.get("shipment_date"),
                 "miktar_paket": transport.get("quantity_packs"), "cikis_tesisi": _label(lot_node.get("facility_id")),
                 "teslim_noktasi": _label(market), "tasiyici": _org(transport.get("organization_id")).get("name")}
        return facts, transport.get("shipment_date"), transport.get("organization_id") or evidence.get("issuer_id")
    if kind == "line_cleaning":
        rec = next((c for c in store.all_records("cleanings") if c.get("evidence_id") == eid), {})
        after, before = _node(rec.get("after_lot")), _node(rec.get("before_lot"))
        facts = {"hat": _label(rec.get("line_id")), "tarih": rec.get("date"),
                 "onceki_parti": rec.get("after_lot"), "onceki_urun": after.get("label"),
                 "sonraki_parti": rec.get("before_lot"), "sonraki_urun": before.get("label"),
                 "yontem_ve_kontrol": rec.get("method"),
                 "alerjen_dogrulamasi": "protein yüzey testiyle doğrulandı" if rec.get("allergen_validated")
                 else "alerjen kalıntısı test edilmedi"}
        return facts, rec.get("date"), evidence.get("issuer_id")
    if kind == "lab_report":
        rows = [a for a in store.all_records("analyses") if a.get("evidence_id") == eid]
        first = rows[0] if rows else {}
        lot = _node(first.get("lot_id"))
        product = store.one_record("products", lot.get("product_id", "")) or {}
        facts = {"rapor_no": first.get("report_id"), "rapor_surumu": first.get("report_version"),
                 "numune_no": first.get("sample_id"), "parti": first.get("lot_id"), "urun": product.get("name"),
                 "numune_tarihi": first.get("sampled_on"),
                 "sonuclar": [{"parametre": a["parameter"], "yontem": a.get("method"), "birim": a.get("unit"),
                               "olcum_siniri_loq": a.get("loq"), "durum": a.get("result_status"), "deger": a.get("value"),
                               "yasal_sinir": a.get("threshold"), "sinir_dayanagi": a.get("threshold_basis")} for a in rows]}
        return facts, first.get("sampled_on"), first.get("lab_id") or evidence.get("issuer_id")
    if kind == "halal_certificate":
        cert = next((c for c in store.all_records("certificates") if c.get("evidence_id") == eid), {})
        names = [(store.one_record("products", p) or {}).get("name", p) for p in cert.get("product_ids", [])]
        facts = {"belge_no": cert.get("certificate_no"), "kurulus": cert.get("issuer_name"), "dayanak": cert.get("standard"),
                 "tesis": cert.get("facility_label"), "kapsam": cert.get("scope"), "kapsanan_urunler": names,
                 "duzenleme_tarihi": cert.get("issued_on"), "gecerlilik_bitisi": cert.get("valid_until"),
                 "son_denetim_tarihi": cert.get("last_audit_on"), "son_denetim_sonucu": cert.get("last_audit_result"),
                 "kritik_kontrol_noktalari": cert.get("critical_points")}
        return facts, cert.get("issued_on"), cert.get("issuer_id") or evidence.get("issuer_id")
    facility = _node(rest)
    lines = [e["to"] for e in edges if _node(e["to"]).get("type") == "production_line"]
    facts = {"tesis": facility.get("label"), "tesis_rolu": facility.get("facility_role"),
             "hatlar": [{"hat": _label(line), "urun_aileleri": _node(line).get("families")} for line in lines]}
    return facts, None, facility.get("organization_id") or evidence.get("issuer_id")


def org_contact(org_id: str | None, fallback: str = "") -> tuple[str, str, tuple[str, str, int]]:
    """Address, phone and place of an organization: seeded by the organization, so every document of
    one issuer shows the same letterhead, placed in the town its facilities' labels name."""
    org = _org(org_id)
    rng = random.Random(f"org:{org_id or fallback}")
    labels = [n.get("label", "") for n in store.all_records("nodes") if org_id and n.get("organization_id") == org_id]
    place = _place(rng, " ".join(labels), org.get("name", ""), fallback)
    district, city, _code = place
    address = f"{rng.choice(STREETS)} No:{rng.randint(2, 98)}, {district}/{city}"
    phone = f"0 ({AREA_CODES.get(city, 212)}) {rng.randint(200, 999)} {rng.randint(10, 99)} {rng.randint(10, 99)}"
    return address, phone, place


def _decor(kind: str, rng: random.Random, facts: dict, main_date: str | None, place: tuple[str, str, int]) -> dict:
    _district, _city, plate_code = place
    # The first draws once produced the per-document address and phone; they are still drawn so every
    # later decor value (plates, times, numbers) stays identical to the generated documents.
    rng.choice(STREETS), rng.randint(2, 98), rng.randint(212, 488), rng.randint(200, 999), rng.randint(10, 99), rng.randint(10, 99)
    decor: dict = {}
    if kind == "raw_material_receipt":
        decor |= {"arac_plakasi": _plate(rng, plate_code), "gelis_saati": _time(rng, 6, 15),
                  "urun_sicakligi_c": rng.randint(12, 22), "nem_yuzde": f"{rng.uniform(8, 13):.1f}".replace(".", ","),
                  "ambalaj": rng.choice(("25 kg kraft torba", "1000 kg big-bag", "50 kg jüt çuval")),
                  "depo_yeri": f"Depo {rng.choice('ABCD')}-{rng.randint(1, 9)}", "teslim_alan": "Hammadde kabul sorumlusu"}
    elif kind == "production_record":
        decor |= {"vardiya": f"{rng.randint(1, 3)}. vardiya", "baslangic_saati": _time(rng, 6, 9),
                  "bitis_saati": _time(rng, 14, 17), "hat_hizi_paket_dk": rng.randint(40, 120),
                  "metal_dedektor_kontrol_sayisi": rng.randint(6, 12), "gramaj_kontrol_numune_sayisi": rng.randint(20, 40),
                  "operator_sayisi": rng.randint(3, 7)}
    elif kind == "shipment":
        cold = str(facts.get("parti", "")).startswith(DAIRY_LOTS)
        decor |= {"irsaliye_no": f"{rng.choice('ABCDEF')}{rng.randint(100000, 999999)}", "arac_plakasi": _plate(rng, plate_code),
                  "cikis_saati": _time(rng, 5, 10), "varis_saati": _time(rng, 11, 17), "palet_sayisi": rng.randint(1, 6),
                  "tasima_sicakligi": "+2 / +6 °C soğuk zincir" if cold else f"ortam sıcaklığı {rng.randint(12, 16)}–{rng.randint(17, 22)} °C",
                  "teslim_alan": "Mağaza mal kabul görevlisi"}
    elif kind == "line_cleaning":
        decor |= {"baslangic_saati": _time(rng, 13, 16), "sure_dk": rng.choice((35, 40, 45, 50, 60)),
                  "deterjan": rng.choice(("Kleros AF-2 alkali köpük deterjanı", "Varnet CL-4 alkali temizleyici")),
                  "su_sicakligi_c": rng.randint(55, 65), "durulama_sayisi": rng.randint(2, 3),
                  "kontrol_eden": "Vardiya kalite sorumlusu"}
    elif kind == "lab_report":
        decor |= {"numune_miktari_g": rng.choice((250, 500, 1000)), "laboratuvara_gelis": _plus(main_date, 1),
                  "rapor_tarihi": _plus(main_date, rng.randint(3, 5)), "akreditasyon_no": f"AB-{rng.randint(100, 999)}-T",
                  "olcum_belirsizligi_yuzde": rng.choice((12, 15, 18, 20))}
    elif kind == "halal_certificate":
        decor |= {"sicil_no": f"HS-{rng.randint(1000, 9999)}", "denetim_ekibi_kisi": rng.randint(2, 4),
                  "denetim_suresi_gun": rng.randint(1, 2)}
    else:
        decor |= {"isletme_kayit_no": f"{plate_code:02d}-{rng.randint(10000, 99999)}", "kapali_alan_m2": rng.randint(4, 30) * 500,
                  "calisan_sayisi": rng.randint(40, 320)}
    return decor


def skeleton(evidence_id: str) -> dict:
    evidence = store.one_record("evidence", evidence_id) or {}
    kind = kind_of(evidence_id)
    facts, main_date, org_id = _facts(kind, evidence)
    facts = {k: v for k, v in facts.items() if v not in (None, [], "")}
    org = _org(org_id) or _org(evidence.get("issuer_id"))
    rng = random.Random(evidence_id)
    place = _place(rng, json.dumps(facts, ensure_ascii=False), org.get("name", ""), evidence.get("title", ""))
    decor = _decor(kind, rng, facts, main_date, place)
    address, phone, _org_place = org_contact(org.get("id") or org_id, evidence.get("title", ""))
    number = facts.get("belge_no") or facts.get("rapor_no") or \
        f"{(org.get('name') or 'GEN')[:3].upper()}-{KIND_CODES[kind]}-{(main_date or '2026')[:4]}-{rng.randint(1000, 9999)}"
    return {"evidence_id": evidence_id, "kind": kind, "kind_title": KIND_TITLES[kind], "title": evidence.get("title", ""),
            "document_no": number, "date": main_date,
            "issuer": {"name": org.get("name", ""), "role": org.get("role", ""), "address": address, "phone": phone},
            "record_text": evidence.get("source_body", evidence.get("body", "")), "facts": facts, "decor": decor}


# ---------------------------------------------------------------------------------------------
# content checks

def _norm_number(raw: str) -> str:
    s = raw.replace(" ", "")
    if _THOUSANDS.match(s):
        s = s.replace(".", "")
    s = s.replace(",", ".")
    try:
        value = Decimal(s).normalize()
    except InvalidOperation:
        return s
    return format(value, "f")


def _strings(value) -> list[str]:
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return [str(value)] if value is not None else []


def check_content(skel: dict, content: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(content, dict) or not isinstance(content.get("title"), str):
        return ["biçim: title yok"]
    sections = content.get("sections")
    if not isinstance(sections, list) or not sections or not all(
            isinstance(s, dict) and isinstance(s.get("paragraphs"), list) for s in sections):
        errors.append("biçim: sections")
    table = content.get("table") or {}
    if table and not (isinstance(table.get("columns"), list) and isinstance(table.get("rows"), list)
                      and all(isinstance(r, list) for r in table["rows"])):
        errors.append("biçim: table")
    strings_ok = all(isinstance(s.get("heading", ""), str) and all(isinstance(x, str) for x in s["paragraphs"])
                     for s in sections) if not errors else False
    if not errors and not strings_ok:
        errors.append("biçim: bölüm başlığı/paragrafı metin değil")
    if table and not errors and not all(isinstance(c, (str, int, float)) for row in [table["columns"], *table["rows"]] for c in row):
        errors.append("biçim: tablo hücresi metin değil")
    notes = content.get("notes", [])
    if not isinstance(notes, list) or not all(isinstance(n, str) for n in notes):
        errors.append("biçim: notes")
    if not isinstance(content.get("signatory_role", ""), str):
        errors.append("biçim: signatory_role")
    if errors:
        return errors
    for text in _strings(content):
        low = text.lower()
        for word in FORBIDDEN:
            if word in low:
                errors.append(f"yasak ifade: {word} :: {text[:80]}")
    source = " ".join(_strings(skel))
    allowed = {_norm_number(n) for n in _NUMBER.findall(source)} | {str(i) for i in range(11)}
    for text in _strings(content):
        for raw in _NUMBER.findall(text):
            if _norm_number(raw) not in allowed:
                errors.append(f"uydurma sayı: {raw} :: {text[:80]}")
        for code in _CODE.findall(text):
            if code not in source:
                errors.append(f"uydurma kod: {code}")
    return errors


def digest(skel: dict) -> str:
    return hashlib.sha256(json.dumps(skel, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------------------------
# batch jobs (kind "document")

def document_jobs(evidence_ids: list[str] | None = None) -> list:
    from foodchain.rag.batch import Job

    jobs = []
    for evidence_id in evidence_ids or sorted(e["id"] for e in store.all_records("evidence")):
        skel = skeleton(evidence_id)
        user = ("BELGE İSKELETİ (JSON):\n" + json.dumps(skel, ensure_ascii=False, indent=1))
        jobs.append(Job(evidence_id, "document", DOCUMENT_PROMPT, user, digest(skel),
                        {"evidence_id": evidence_id, "kind": skel["kind"]}))
    return jobs


def import_documents(run: str) -> dict:
    from foodchain.docgen.text import documents_path
    from foodchain.rag.batch import _as_object, answers, load_jobs

    path = documents_path(store.SEED_PATH)
    stored = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"documents": {}}
    stored["dataset"] = store.SEED["dataset"]["id"]
    got = answers(run)
    summary = {"total": 0, "valid": 0, "stale": 0, "rejected": [], "errors": {}}
    for job in load_jobs(run):
        if job.job_id not in got:
            continue
        answer, producer = got[job.job_id]
        summary["total"] += 1
        skel = skeleton(job.job_id)
        if digest(skel) != job.digest:
            summary["stale"] += 1
            continue
        try:
            content = _as_object(answer)
            errors = check_content(skel, content)
        except Exception as exc:  # malformed answer is a rejection, not a crash
            content, errors = None, [f"biçim: {exc}"]
        if errors:
            summary["rejected"].append(job.job_id)
            summary["errors"][job.job_id] = errors[:5]
            continue
        summary["valid"] += 1
        stored["documents"][job.job_id] = {"skeleton": skel, "content": content, "producer": producer, "run": run}
    stored["generated_by"] = sorted({d.get("producer", "") for d in stored["documents"].values()})
    path.write_text(json.dumps(stored, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return summary
