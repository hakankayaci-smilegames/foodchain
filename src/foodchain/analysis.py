"""Evidence-based product analysis for the kiosk (the symbolic half of GraphRAG).

Rules walk the lot's graph and records and return a verdict per consumer profile, each with the
evidence it rests on. Verdict levels are deliberately one-sided: the engine can say a product
*contains* something, that cross-contact is *possible*, that a claim *cannot be verified*, or that
the records show *no finding*. It never says "safe". An LLM may later rephrase the explanation,
but it cannot change the level or the evidence list.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

import networkx as nx

from foodchain import clock
from foodchain import app as store

LINE_WINDOW_DAYS = 14

# Allergen -> keywords found in material names / ingredient text. "un" alone is not gluten
# (mısır unu, pirinç unu), so only grain names are used.
ALLERGEN_KEYWORDS = {
    "gluten": ("buğday", "yulaf", "arpa", "çavdar", "gluten", "irmik", "bulgur"),
    "süt": ("süt", "peynir", "yoğurt", "tereyağ", "krema", "peynir altı", "laktoz", "ayran"),
    "fındık": ("fındık",),
    "sert kabuklu meyve": ("badem", "ceviz", "antep fıstığı", "kaju", "fındık"),
    "yer fıstığı": ("yer fıstığı", "yerfıstığı"),
    "yumurta": ("yumurta",),
    "susam": ("susam",),
    "soya": ("soya",),
}
ALLERGEN_NAMES = {"gluten": "gluten", "süt": "süt", "fındık": "fındık", "sert kabuklu meyve": "sert kabuklu meyve",
                  "yer fıstığı": "yer fıstığı", "yumurta": "yumurta", "susam": "susam", "soya": "soya"}
FREE_CLAIMS = {"gluten": "glutensiz", "süt": "laktozsuz"}

PROFILES = {
    "gluten": ("Çölyak / gluten", ("gluten",)),
    "milk": ("Süt alerjisi", ("süt",)),
    "nuts": ("Fındık / sert kabuklu", ("fındık", "sert kabuklu meyve")),
    "peanut": ("Yer fıstığı", ("yer fıstığı",)),
    "egg": ("Yumurta", ("yumurta",)),
    "halal": ("Helal", ()),
    "diabetes": ("Diyabet (karbonhidrat)", ()),
    "overview": ("Genel bakış", ()),
}

LEVEL_ORDER = ("contains", "possible", "unverified", "no_finding")
HALAL_RISK_WORDS = ("jelatin", "şirden", "domuz", "alkol", "şarap", "karmin", "e120")

HALAL_STATUS = {
    "valid": ("Helal belgesi geçerli", "ok"),
    "expiring": ("Helal belgesi yakında bitiyor", "warn"),
    "expired": ("Helal belgesinin süresi dolmuş", "alert"),
    "out_of_scope": ("Ürün helal belgesi kapsamında değil", "warn"),
    "none": ("Helal belgesi yok", "muted"),
}


@dataclass
class Evidence:
    title: str
    status: str                       # alert | warn | missing | ok | info
    detail: str = ""
    evidence_id: str | None = None
    node_ids: tuple[str, ...] = ()


@dataclass
class Verdict:
    profile: str
    profile_label: str
    level: str                        # contains | possible | unverified | no_finding | certified | info
    headline: str
    explanation: list[str]
    evidence: list[Evidence]
    highlight: set[str] = field(default_factory=set)

    @property
    def text(self) -> str:
        return " ".join(self.explanation)


# ---------------------------------------------------------------------------------------------
# context

@dataclass
class LotContext:
    lot_id: str
    lot: dict
    product: dict
    graph: nx.MultiDiGraph
    ancestors: set[str]
    ingredient_lots: list[str]
    production_doc: str | None
    analyses: list[dict]


def _context(lot_id: str) -> LotContext:
    graph = store.graph()
    if lot_id not in graph or graph.nodes[lot_id].get("type") != "finished_lot":
        raise ValueError(f"{lot_id} bir bitmiş ürün partisi değil")
    lot = dict(graph.nodes[lot_id])
    product = store.one_record("products", lot["product_id"])
    ancestors = nx.ancestors(graph, lot_id)
    ingredient_lots = sorted(a for a in ancestors if graph.nodes[a].get("type") == "ingredient_lot")
    production_doc = next((d.get("source_id") for _a, _b, d in graph.in_edges(lot_id, data=True)), None)
    analyses = [a for a in store.all_records("analyses") if a["lot_id"] == lot_id]
    return LotContext(lot_id, lot, product, graph, ancestors, ingredient_lots, production_doc, analyses)


def _mentions(text: str, allergen: str) -> bool:
    low = text.lower()
    return any(word in low for word in ALLERGEN_KEYWORDS.get(allergen, (allergen,)))


def _material(ctx: LotContext, node_id: str) -> str:
    node = ctx.graph.nodes[node_id]
    if node.get("material"):
        return node["material"]
    label = node.get("label", node_id).split("·")[-1].strip()
    return re.sub(r"\s+(partisi\s+)?[A-ZÇĞİÖŞÜ]+-\d+.*$", "", label) or label


def _product_of(lot_node: dict) -> dict | None:
    return store.one_record("products", lot_node.get("product_id", "")) if lot_node.get("product_id") else None


def _tr(iso: str) -> str:
    months = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
    d = date.fromisoformat(iso[:10])
    return f"{d.day} {months[d.month - 1]}"


def _line_runs(ctx: LotContext) -> list[dict]:
    """Earlier (or same-day) runs of *other* products on this lot's line within the window."""
    line = ctx.lot.get("production_line_id")
    if not line or not ctx.lot.get("production_date"):
        return []
    when = date.fromisoformat(ctx.lot["production_date"])
    runs = []
    for node_id, data in ctx.graph.nodes(data=True):
        if (data.get("type") != "finished_lot" or node_id == ctx.lot_id or data.get("production_line_id") != line
                or data.get("product_id") == ctx.lot.get("product_id") or not data.get("production_date")):
            continue
        run_day = date.fromisoformat(data["production_date"])
        if when - timedelta(days=LINE_WINDOW_DAYS) <= run_day <= when:
            runs.append(dict(data, id=node_id))
    return sorted(runs, key=lambda r: (r["production_date"], r["id"]))


def _cleaning_between(ctx: LotContext, run: dict) -> tuple[str, dict | None]:
    """validated | visual | none | unordered — the best cleaning record between ``run`` and this lot."""
    line = ctx.lot["production_line_id"]
    lots = sorted(((n, d) for n, d in ctx.graph.nodes(data=True)
                   if d.get("type") == "finished_lot" and d.get("production_line_id") == line and d.get("production_date")),
                  key=lambda item: (item[1]["production_date"], item[0]))
    order = [n for n, _ in lots]
    i, j = order.index(run["id"]), order.index(ctx.lot_id)
    if i > j:  # same day but recorded after: the order of runs is not documented
        return "unordered", None
    records = {(c["after_lot"], c["before_lot"]): c for c in store.all_records("cleanings") if c["line_id"] == line}
    steps = [records.get((order[k], order[k + 1])) for k in range(i, j)]
    if any(s and s["allergen_validated"] for s in steps):
        return "validated", next(s for s in steps if s and s["allergen_validated"])
    if any(steps):
        return "visual", next(s for s in steps if s)
    return "none", None


def _line_label(ctx: LotContext) -> str:
    line = ctx.lot.get("production_line_id")
    node = ctx.graph.nodes[line] if line in ctx.graph else {}
    return (node.get("label") or line or "üretim hattı").split("·")[-1].strip()


# ---------------------------------------------------------------------------------------------
# allergen rule

def allergen_verdict(lot_id: str, allergens: tuple[str, ...], profile: str = "", label: str = "") -> Verdict:
    ctx = _context(lot_id)
    product = ctx.product
    warnings = set(product.get("warnings", []))
    name = " / ".join(ALLERGEN_NAMES.get(a, a) for a in allergens)
    cap = name[:1].upper() + name[1:]
    evidence: list[Evidence] = []
    highlight: set[str] = set()
    levels: set[str] = set()
    facts: list[str] = []

    # 1. contains: label declaration, traced ingredients, ingredient text
    declared = [a for a in allergens if a in warnings]
    traced = [n for n in ctx.ingredient_lots if any(_mentions(_material(ctx, n), a) for a in allergens)]
    in_text = [i for i in product.get("ingredients", []) if any(_mentions(i, a) for a in allergens)]
    if declared:
        levels.add("contains")
        evidence.append(Evidence(f"Etiket beyanı: {cap} içerir", "alert", "Üreticinin alerjen beyanı",
                                 ctx.production_doc, (ctx.lot_id,)))
        facts.append(f"Etikette {name} içerdiği beyan edilmiş.")
    for node_id in traced:
        levels.add("contains")
        src = next((d.get("source_id") for _a, _b, d in ctx.graph.in_edges(node_id, data=True)), None)
        evidence.append(Evidence(f"Hammadde: {_material(ctx, node_id)}", "alert",
                                 f"{node_id} partisi üretimde kullanılmış", src, (node_id, ctx.lot_id)))
        highlight |= {node_id, ctx.lot_id}
    if traced and not declared:
        evidence.append(Evidence("Etikette beyan edilmemiş", "alert",
                                 "Hammadde kaydı alerjen gösteriyor ama etiket beyanında yok", ctx.production_doc))
        facts.append(f"Kullanılan hammaddelerde {name} var, ancak etikette beyan edilmemiş.")
    if in_text and not declared and not traced:
        levels.add("contains")
        evidence.append(Evidence(f"İçindekiler: {in_text[0]}", "alert", "İçindekiler listesinde geçiyor", ctx.production_doc))
        facts.append(f"İçindekiler listesinde {in_text[0]} geçiyor.")
    if traced and declared:
        facts.append("Bu bilgi kullanılan hammadde kayıtlarıyla da uyumlu.")

    # 2. possible: precautionary label, shared line, supplier plants
    precaution = [a for a in allergens if a in product.get("may_contain", [])]
    if precaution and "contains" not in levels:
        levels.add("possible")
        evidence.append(Evidence(f"Önlem beyanı: eser miktarda {name} içerebilir", "warn",
                                 "Üretici bulaşma ihtimalini etikette belirtmiş", ctx.production_doc))
        facts.append(f"Üretici etikette eser miktarda {name} içerebileceğini belirtmiş.")
    if "contains" not in levels:
        for run in _line_runs(ctx):
            other = _product_of(run)
            if not other or not any(a in other.get("warnings", []) for a in allergens):
                continue
            state, record = _cleaning_between(ctx, run)
            when = _tr(run["production_date"])
            title = f"Aynı hatta {when}: {other['name']}"
            if state == "validated":
                evidence.append(Evidence(title, "info", f"{name} içeren ürün; ara temizlik protein testiyle doğrulanmış",
                                         record["evidence_id"], (run["id"],)))
                continue
            levels.add("possible")
            highlight |= {run["id"], ctx.lot_id}
            detail = {"visual": "Ara temizlik yalnız gözle kontrol edilmiş; alerjen testi yok",
                      "none": "Hat temizlik kaydı bulunamadı",
                      "unordered": "Aynı gün üretilmiş; üretim sırası kayıtlı değil"}[state]
            evidence.append(Evidence(title, "warn", f"{name} içeren ürün. {detail}",
                                     record["evidence_id"] if record else None, (run["id"],)))
            facts.append(f"Aynı üretim hattında ({_line_label(ctx)}) {when} tarihinde {name} içeren {other['name']} üretilmiş; "
                         + {"visual": "arada yalnız gözle kontrol edilen bir temizlik var.",
                            "none": "arada kayıtlı bir hat temizliği yok.",
                            "unordered": "üretim sırası kayıtlı değil."}[state])
        for plant in sorted(a for a in ctx.ancestors if ctx.graph.nodes[a].get("facility_role") == "supplier_processing"):
            fed = [s for s in ctx.graph.successors(plant) if ctx.graph.nodes[s].get("type") == "ingredient_lot"]
            risky = [s for s in fed if any(_mentions(_material(ctx, s), a) for a in allergens)]
            ours = [s for s in fed if s in ctx.ancestors]
            if risky and ours and not set(risky) & set(ours):
                levels.add("possible")
                plant_name = ctx.graph.nodes[plant].get("label", plant).split("·")[-1].strip()
                evidence.append(Evidence(f"Tedarikçi tesiste {_material(ctx, risky[0]).lower()} da işleniyor",
                                         "warn", plant_name, None, (plant,)))
                facts.append(f"Hammaddenin işlendiği {plant_name} tesisinde {_material(ctx, risky[0]).lower()} da işleniyor.")
                highlight |= {plant, *ours}

    # 3. claims and analyses
    tests = [a for a in ctx.analyses if any(_mentions(a["parameter"], x) or a["parameter"].lower() == x for x in allergens)]
    claim = next((FREE_CLAIMS[a] for a in allergens if FREE_CLAIMS.get(a) in product.get("label_claims", [])), None)
    for test in tests:
        if test["result_status"] == "quantified":
            levels.add("contains")
            evidence.append(Evidence(f"Analiz: {test['parameter']} ölçüldü", "alert",
                                     f"{test['value']} {test['unit']}", test.get("evidence_id")))
            if claim:
                facts.append(f"Pakette '{claim}' yazıyor ama analizde {name} ölçülmüş.")
        elif test["result_status"] == "not_detected":
            evidence.append(Evidence(f"Analiz: {test['parameter']} tespit edilmedi", "info",
                                     f"Ölçüm sınırı {test['loq']} {test['unit']}", test.get("evidence_id")))
    if not tests:
        evidence.append(Evidence(f"{cap} analiz raporu", "missing", "Bu parti için bulunamadı"))
    if claim and not tests:
        levels.add("unverified")
        evidence.insert(0, Evidence(f"Paket beyanı: '{claim}'", "warn", "Analiz raporuyla doğrulanmamış", ctx.production_doc))
        facts.insert(0, f"Pakette '{claim}' yazıyor, ancak bunu doğrulayan bir analiz raporu yok.")
    if "bilgi_yetersiz" in warnings or product.get("allergen_declaration_status") == "incomplete":
        levels.add("unverified")
        evidence.insert(0, Evidence("Alerjen beyanı eksik", "warn", "Üreticinin beyanı tamamlanmamış", ctx.production_doc))
        facts.append("Ürünün alerjen beyanı eksik.")
    for node_id in ctx.ingredient_lots:
        if ctx.graph.nodes[node_id].get("origin_status") == "undocumented" or not any(
                ctx.graph.nodes[a].get("type") == "farm" for a in nx.ancestors(ctx.graph, node_id)):
            evidence.append(Evidence(f"{_material(ctx, node_id)} kaynağı", "missing", "Tarla/üretici kaydı yok"))

    level = next((lv for lv in LEVEL_ORDER if lv in levels), "no_finding")
    headline = {
        "contains": f"{cap} içerir",
        "possible": f"{cap} bulaşma ihtimali var",
        "unverified": (f"{claim[:1].upper() + claim[1:]} olduğu doğrulanamadı" if claim
                       else f"{cap} durumu doğrulanamadı"),
        "no_finding": f"Kayıtlarda {name} bulgusu yok",
    }[level]
    if level == "no_finding":
        facts.append(f"Etikette, hammaddelerde ve aynı hattın kayıtlarında {name} bulunmadı. "
                     "Bu, ürünün hiç içermediğinin kanıtı değildir.")
    order = {"alert": 0, "warn": 1, "missing": 2, "info": 3, "ok": 4}
    evidence.sort(key=lambda e: order.get(e.status, 9))
    return Verdict(profile, label or cap, level, headline, _dedupe(facts)[:3], evidence, highlight or {ctx.lot_id})


def _dedupe(items: list[str]) -> list[str]:
    seen: list[str] = []
    for item in items:
        if item not in seen:
            seen.append(item)
    return seen


# ---------------------------------------------------------------------------------------------
# halal, carbohydrate, overview

def halal_status(product: dict, cert: dict | None, today: date) -> dict:
    """Certificate state on ``today``. A facility certificate that does not list the product is
    out of scope, never treated as covering it."""
    if not cert:
        status = "none"
    elif not cert.get("product_ids") or product["id"] not in cert["product_ids"]:
        status = "out_of_scope"
    elif date.fromisoformat(cert["valid_until"]) < today:
        status = "expired"
    elif (date.fromisoformat(cert["valid_until"]) - today).days <= 30:
        status = "expiring"
    else:
        status = "valid"
    days_left = (date.fromisoformat(cert["valid_until"]) - today).days if cert else None
    text, tone = HALAL_STATUS[status]
    return {"status": status, "text": text, "tone": tone, "certificate": cert, "days_left": days_left}


def product_halal(product: dict, today: date | None = None) -> dict:
    cert_id = product.get("halal_certificate_id")
    cert = store.one_record("certificates", cert_id) if cert_id else None
    return halal_status(product, cert, today or clock.today())


def halal_verdict(lot_id: str, today: date | None = None) -> Verdict:
    ctx = _context(lot_id)
    state = product_halal(ctx.product, today)
    cert = state["certificate"]
    evidence: list[Evidence] = []
    facts: list[str] = []
    if cert:
        tone = {"valid": "ok", "expiring": "warn", "expired": "alert", "out_of_scope": "warn"}[state["status"]]
        evidence.append(Evidence(f"Helal belgesi {cert['certificate_no']}", tone,
                                 f"{cert['issuer_name']} · bitiş {_tr(cert['valid_until'])} {cert['valid_until'][:4]}",
                                 cert.get("evidence_id")))
        evidence.append(Evidence("Son denetim", "info", f"{_tr(cert['last_audit_on'])} {cert['last_audit_on'][:4]} · "
                                 f"{cert['last_audit_result']}", cert.get("evidence_id")))
        for point in cert.get("critical_points", [])[:2]:
            evidence.append(Evidence("Kontrol noktası", "info", point, cert.get("evidence_id")))
    else:
        evidence.append(Evidence("Helal belgesi", "missing", "Bu ürün için kayıtlı belge yok"))
    risky = [i for i in ctx.product.get("ingredients", []) if any(w in i.lower() for w in HALAL_RISK_WORDS)]
    for item in risky:
        evidence.append(Evidence(f"İçindekiler: {item}", "warn", "Kaynağı helal açısından kontrol gerektirir", ctx.production_doc))
    level, headline = {
        "valid": ("certified", "Helal belgesi geçerli"),
        "expiring": ("certified", "Helal belgesi geçerli, yakında bitiyor"),
        "expired": ("unverified", "Helal belgesinin süresi dolmuş"),
        "out_of_scope": ("unverified", "Ürün helal belgesi kapsamında değil"),
        "none": ("unverified", "Helal belgesi bulunamadı"),
    }[state["status"]]
    if state["status"] in ("valid", "expiring"):
        facts.append(f"{cert['issuer_name']} tarafından verilen belge {_tr(cert['valid_until'])} "
                     f"{cert['valid_until'][:4]} tarihine kadar geçerli; son denetim sonucu {cert['last_audit_result']}.")
    elif state["status"] == "expired":
        facts.append(f"Belgenin geçerliliği {_tr(cert['valid_until'])} {cert['valid_until'][:4]} tarihinde bitmiş; "
                     "yenilendiğine dair kayıt yok.")
    elif state["status"] == "out_of_scope":
        facts.append("Üretim tesisinin belgesi var, ancak bu ürün belgenin ürün listesinde yer almıyor.")
    else:
        facts.append("Kayıtlarda bu ürüne ait helal belgesi yok. Bu, ürünün helal olmadığı anlamına gelmez; "
                     "yalnız doğrulanamadığını gösterir.")
    if risky:
        facts.append(f"İçindekilerde kaynağı kontrol edilmesi gereken bileşen var: {risky[0]}.")
    return Verdict("halal", "Helal", level, headline, facts, evidence, {ctx.lot_id})


def carb_verdict(lot_id: str) -> Verdict:
    ctx = _context(lot_id)
    product = ctx.product
    n = product.get("nutrition_per_100g") or {"carbohydrate_g": product.get("carbs_per_100g")}
    serving = product.get("serving_g", 30)

    def per(key: str) -> float | None:
        value = n.get(key)
        return None if value is None else round(value * serving / 100, 1)

    def num(v: float | None) -> str:
        return "—" if v is None else str(v).replace(".", ",")

    carb, sugar, fiber = per("carbohydrate_g"), per("sugars_g"), per("fiber_g")
    evidence = [Evidence("Etiket besin beyanı", "info",
                         f"100 g'da {num(n.get('carbohydrate_g'))} g karbonhidrat, {num(n.get('sugars_g'))} g şeker",
                         ctx.production_doc),
                Evidence("Besin değeri analizi", "missing", "Etiket değerleri laboratuvarda doğrulanmamış")]
    facts = [f"Bir porsiyonda ({serving} g) {num(carb)} g karbonhidrat var; bunun {num(sugar)} g'ı şeker"
             + (f", lif {num(fiber)} g." if fiber else "."),
             "Değerler etiket beyanıdır; kişisel diyet ya da ilaç önerisi değildir."]
    return Verdict("diabetes", "Diyabet (karbonhidrat)", "info",
                   f"Porsiyonda {num(carb)} g karbonhidrat", facts, evidence, {ctx.lot_id})


def allergen_overview(lot_id: str) -> dict[str, list[str]]:
    """Allergens grouped by verdict level, for the product screen banner."""
    out: dict[str, list[str]] = {level: [] for level in LEVEL_ORDER}
    for allergen in ("gluten", "süt", "fındık", "sert kabuklu meyve", "yer fıstığı", "yumurta", "susam", "soya"):
        verdict = allergen_verdict(lot_id, (allergen,))
        if verdict.level != "no_finding" or allergen in ("gluten", "süt"):
            out[verdict.level].append(allergen)
    product = _context(lot_id).product
    if "bilgi_yetersiz" in product.get("warnings", []) or product.get("allergen_declaration_status") == "incomplete":
        # One incomplete declaration should read as one gap, not as eight separate allergens.
        out["unverified"] = ["alerjen beyanı"]
    if "fındık" in out["contains"] and "sert kabuklu meyve" in out["contains"]:
        out["contains"].remove("sert kabuklu meyve")
    if "fındık" in out["possible"] and "sert kabuklu meyve" in out["possible"]:
        out["possible"].remove("sert kabuklu meyve")
    return out


def overview_verdict(lot_id: str, today: date | None = None) -> Verdict:
    ctx = _context(lot_id)
    groups = allergen_overview(lot_id)
    halal = product_halal(ctx.product, today)
    score = evidence_index(lot_id, today)
    evidence: list[Evidence] = []
    if groups["contains"]:
        evidence.append(Evidence("İçerir: " + ", ".join(groups["contains"]), "alert", "Etiket ve hammadde kayıtları",
                                 ctx.production_doc))
    if groups["possible"]:
        evidence.append(Evidence("Bulaşma ihtimali: " + ", ".join(groups["possible"]), "warn",
                                 "Önlem beyanı, ortak hat veya tedarikçi tesis"))
    if groups["unverified"]:
        evidence.append(Evidence("Doğrulanamadı: " + ", ".join(groups["unverified"]), "warn", "Beyan veya analiz eksik"))
    evidence.append(Evidence(halal["text"], {"ok": "ok", "warn": "warn", "alert": "alert", "muted": "missing"}[halal["tone"]],
                             "", halal["certificate"].get("evidence_id") if halal["certificate"] else None))
    evidence.append(Evidence(f"Kanıt yeterliliği {score['score']}/100", "info", score["label"]))
    facts = []
    if groups["contains"]:
        facts.append(f"Etikete ve hammaddelere göre {', '.join(groups['contains'])} içeriyor.")
    if groups["possible"]:
        facts.append(f"{', '.join(groups['possible']).capitalize()} için bulaşma ihtimali kayıtlarda görülüyor.")
    facts.append(f"Kayıtların eksiksizliği 100 üzerinden {score['score']}; {halal['text'].lower()}.")
    return Verdict("overview", "Genel bakış", "info", "Bu ürün hakkında kayıtlar ne diyor?", facts, evidence, {ctx.lot_id})


def verdict(lot_id: str, profile: str, today: date | None = None) -> Verdict:
    label, allergens = PROFILES[profile]
    if allergens:
        return allergen_verdict(lot_id, allergens, profile, label)
    if profile == "halal":
        return halal_verdict(lot_id, today)
    if profile == "diabetes":
        return carb_verdict(lot_id)
    return overview_verdict(lot_id, today)


# ---------------------------------------------------------------------------------------------
# Evidence Sufficiency Index

INDEX_WEIGHTS = (("Hammadde kayıtları", 25), ("Laboratuvar analizleri", 30), ("Geçerli sertifikalar", 20),
                 ("Belge bütünlüğü", 15), ("Lojistik kayıtları", 10))


def evidence_index(lot_id: str, today: date | None = None) -> dict:
    """How complete the records are (0-100). It measures documentation, not food safety."""
    from foodchain.documents import verify_document

    ctx = _context(lot_id)
    graph = ctx.graph
    parts: list[dict] = []

    lots = ctx.ingredient_lots
    documented = [n for n in lots if any(graph.nodes[a].get("type") == "farm" for a in nx.ancestors(graph, n))]
    raw = 25 * (len(documented) / len(lots)) if lots else 0
    parts.append({"name": "Hammadde kayıtları", "max": 25, "points": round(raw),
                  "note": f"{len(documented)}/{len(lots)} hammaddenin kaynağı kayıtlı" if lots else "Hammadde kaydı yok"})

    params = {a["parameter"] for a in ctx.analyses}
    conflicting = any(len({a["result_status"] for a in ctx.analyses if a["parameter"] == p} & {"quantified", "not_detected"}) == 2
                      for p in params)
    lab = 0 if not params else 15 if conflicting else 20 if len(params) == 1 else 30
    parts.append({"name": "Laboratuvar analizleri", "max": 30, "points": lab,
                  "note": "Rapor yok" if not params else "Raporlar çelişiyor" if conflicting
                  else f"{len(params)} parametre raporlanmış"})

    halal = product_halal(ctx.product, today)
    cert_points = {"valid": 20, "expiring": 15, "out_of_scope": 5, "expired": 5, "none": 0}[halal["status"]]
    parts.append({"name": "Geçerli sertifikalar", "max": 20, "points": cert_points, "note": halal["text"]})

    docs = sorted({d.get("source_id") for a, b, d in graph.edges(data=True)
                   if a in ctx.ancestors | {ctx.lot_id} and b in ctx.ancestors | {ctx.lot_id} | set(graph.successors(ctx.lot_id))
                   and d.get("source_id")})
    good = [d for d in docs if (r := verify_document(store.connect, d)) and r["integrity_status"] == "matches_manifest"]
    parts.append({"name": "Belge bütünlüğü", "max": 15, "points": round(15 * len(good) / len(docs)) if docs else 0,
                  "note": f"{len(good)}/{len(docs)} belge eksiksiz ve değişmemiş"})

    shipped = [s for s in graph.successors(ctx.lot_id) if graph.nodes[s].get("type") == "transport"]
    delivered = [m for s in shipped for m in graph.successors(s) if graph.nodes[m].get("type") == "market"]
    logistics = 10 if shipped and delivered else 5 if shipped else 0
    parts.append({"name": "Lojistik kayıtları", "max": 10, "points": logistics,
                  "note": "Sevkiyat ve teslim kayıtlı" if logistics == 10 else "Teslim kaydı eksik" if shipped
                  else "Sevkiyat kaydı yok"})

    score = sum(p["points"] for p in parts)
    label = ("Kanıtlar yeterli" if score >= 80 else "Kanıtlar kısmen yeterli" if score >= 55 else "Kanıtlar yetersiz")
    return {"score": score, "label": label, "parts": parts}
