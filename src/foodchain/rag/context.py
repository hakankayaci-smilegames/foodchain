"""Graph-scoped context packets: numbered facts and text units for one lot and one question.

Classic RAG retrieves text that *looks like* the question. Here retrieval follows the graph:
upstream (ingredients, farms, supplier plants), downstream (shipments, shop) and *laterally*
(other products on the same production line, the cleaning records between runs, other
materials handled by the same supplier plant, the product's certificate). Lateral facts are
what plain document retrieval cannot find: the reason a chocolate may contain hazelnut is in
the *wafer's* production record and the *line's* cleaning log, not in the chocolate's papers.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

import networkx as nx

from foodchain import analysis
from foodchain import app as store
from foodchain.documents import search_chunks

LINE_WINDOW_DAYS = analysis.LINE_WINDOW_DAYS
MAX_CHUNKS = 6


@dataclass
class Fact:
    id: str
    text: str
    kind: str                      # lineage | label | line | cleaning | supplier | certificate | analysis | absence | verdict
    source_id: str | None = None   # evidence document backing the fact (None = derived from the graph)
    node_ids: list[str] = field(default_factory=list)


@dataclass
class TextUnit:
    id: str
    document_id: str
    title: str
    text: str


@dataclass
class Packet:
    lot_id: str
    question_type: str
    question: str
    product_name: str
    verdict: dict                  # rule-engine result; the LLM may explain but not change it
    facts: list[Fact]
    units: list[TextUnit]
    reports: list[dict]            # community reports touching this lot ({id, title, summary})
    graph_hops: dict               # how many facts came from each walk direction (for the report)

    def ids(self) -> set[str]:
        return {f.id for f in self.facts} | {u.id for u in self.units} | {r["id"] for r in self.reports}

    def digest(self) -> str:
        """Hash of everything the LLM sees; a cached answer is only reused for the same digest."""
        body = json.dumps(asdict(self), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _label(graph: nx.MultiDiGraph, node_id: str) -> str:
    return graph.nodes[node_id].get("label", node_id) if node_id in graph else node_id


def _tr(iso: str | None) -> str:
    if not iso:
        return "tarihi kayıtsız"
    months = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
              "Kasım", "Aralık")
    d = date.fromisoformat(iso[:10])
    return f"{d.day} {months[d.month - 1]} {d.year}"


class _Facts:
    def __init__(self) -> None:
        self.items: list[Fact] = []
        self._seen: set[str] = set()

    def add(self, text: str, kind: str, source_id: str | None = None, nodes: list[str] | None = None) -> None:
        if text in self._seen:
            return
        self._seen.add(text)
        self.items.append(Fact(f"F{len(self.items) + 1}", text, kind, source_id, nodes or []))


def build_packet(lot_id: str, question_type: str, question: str = "", today: date | None = None) -> Packet:
    """question_type: an analysis profile (gluten, milk, nuts, peanut, egg, halal, diabetes, overview)."""
    graph = store.graph()
    if lot_id not in graph or graph.nodes[lot_id].get("type") != "finished_lot":
        raise ValueError(f"{lot_id} bir bitmiş ürün partisi değil")
    lot = graph.nodes[lot_id]
    product = store.one_record("products", lot["product_id"])
    verdict = analysis.verdict(lot_id, question_type, today)
    facts = _Facts()
    hops = {"upstream": 0, "downstream": 0, "lateral": 0, "label": 0, "derived": 0}

    def counted(direction: str, text: str, kind: str, source: str | None = None, nodes: list[str] | None = None):
        before = len(facts.items)
        facts.add(text, kind, source, nodes)
        hops[direction] += len(facts.items) - before

    # label facts (the product's own declarations)
    production_doc = next((d.get("source_id") for _a, _b, d in graph.in_edges(lot_id, data=True)), None)
    counted("label", f"Ürün: {product['name']} ({product.get('product_description', '')}), parti {lot_id}, "
                     f"üretim {_tr(lot.get('production_date'))}.", "label", production_doc, [lot_id])
    counted("label", "İçindekiler: " + ", ".join(product.get("ingredients", [])) + ".", "label", production_doc)
    declared = [w for w in product.get("warnings", []) if w != "bilgi_yetersiz"]
    counted("label", ("Etiket alerjen beyanı: " + ", ".join(declared) + " içerir.") if declared
            else "Etikette alerjen 'içerir' beyanı yok.", "label", production_doc)
    if "bilgi_yetersiz" in product.get("warnings", []):
        counted("label", "Ürünün alerjen beyanı eksik olarak işaretlenmiş.", "label", production_doc)
    if product.get("may_contain"):
        counted("label", "Önlem beyanı: eser miktarda " + ", ".join(product["may_contain"]) + " içerebilir.",
                "label", production_doc)
    for claim in product.get("label_claims", []):
        counted("label", f"Paket beyanı: '{claim}'.", "label", production_doc)

    # upstream: every edge inside the lot's ancestry
    ancestors = nx.ancestors(graph, lot_id)
    for a, b, d in sorted(graph.edges(data=True), key=lambda e: (e[0], e[1])):
        if a in ancestors | {lot_id} and b in ancestors | {lot_id}:
            counted("upstream", f"{_label(graph, a)} → {_label(graph, b)} ({d.get('kind', 'ilişki')}).",
                    "lineage", d.get("source_id"), [a, b])
    for node_id in sorted(ancestors):
        node = graph.nodes[node_id]
        if node.get("type") == "ingredient_lot" and not any(graph.nodes[x].get("type") == "farm"
                                                            for x in nx.ancestors(graph, node_id)):
            counted("derived", f"{_label(graph, node_id)} için tarla/üretici kaynağı kayıtlı değil.", "absence",
                    None, [node_id])

    # downstream: shipments and shop
    for a, b, d in sorted(graph.edges(data=True), key=lambda e: (e[0], e[1])):
        if a in {lot_id} | nx.descendants(graph, lot_id) and b in nx.descendants(graph, lot_id):
            when = graph.nodes[b].get("shipment_date")
            counted("downstream", f"{_label(graph, a)} → {_label(graph, b)} ({d.get('kind', 'ilişki')}"
                    + (f", {_tr(when)}" if when else "") + ").", "lineage", d.get("source_id"), [a, b])

    # lateral 1: other products on the same line in the window + cleaning between runs
    line = lot.get("production_line_id")
    if line and lot.get("production_date"):
        when = date.fromisoformat(lot["production_date"])
        runs = sorted(((n, d) for n, d in graph.nodes(data=True)
                       if d.get("type") == "finished_lot" and d.get("production_line_id") == line
                       and d.get("production_date")), key=lambda x: (x[1]["production_date"], x[0]))
        order = [n for n, _ in runs]
        cleanings = {(c["after_lot"], c["before_lot"]): c for c in store.all_records("cleanings") if c["line_id"] == line}
        line_label = _label(graph, line) if line in graph else line
        for other, data in runs:
            if other == lot_id or data.get("product_id") == lot.get("product_id"):
                continue
            day = date.fromisoformat(data["production_date"])
            if not when - timedelta(days=LINE_WINDOW_DAYS) <= day <= when:
                continue
            other_product = store.one_record("products", data.get("product_id", "")) or {}
            allergens = [w for w in other_product.get("warnings", []) if w != "bilgi_yetersiz"]
            src = next((d.get("source_id") for _a, _b, d in graph.in_edges(other, data=True)), None)
            counted("lateral", f"Aynı hatta ({line_label}) {_tr(data['production_date'])} tarihinde "
                               f"{other_product.get('name', other)} üretildi; bu ürün "
                               + (", ".join(allergens) + " içerir." if allergens else "alerjen beyanı taşımaz."),
                    "line", src, [other])
            i, j = order.index(other), order.index(lot_id)
            if i > j:
                counted("derived", f"{other_product.get('name', other)} ile bu parti aynı gün üretilmiş; "
                                   "üretim sırası kayıtlı değil.", "absence", None, [other, lot_id])
                continue
            steps = [cleanings.get((order[k], order[k + 1])) for k in range(i, j)]
            for step in steps:
                if step:
                    counted("lateral", f"{_tr(step['date'])} hat geçiş temizliği: {step['method']}", "cleaning",
                            step.get("evidence_id"), [step["after_lot"], step["before_lot"]])
            if not any(steps):
                counted("derived", f"{other_product.get('name', other)} üretimi ile bu parti arasında kayıtlı "
                                   "bir hat temizliği yok.", "absence", None, [other, lot_id])

    # lateral 2: supplier plants that also process other materials
    for plant in sorted(a for a in ancestors if graph.nodes[a].get("facility_role") == "supplier_processing"):
        others = sorted(s for s in graph.successors(plant)
                        if graph.nodes[s].get("type") == "ingredient_lot" and s not in ancestors)
        ours = {graph.nodes[s].get("material") for s in graph.successors(plant) if s in ancestors}
        materials = sorted({graph.nodes[s].get("material") or _label(graph, s) for s in others} - ours)
        if materials:
            counted("lateral", f"{_label(graph, plant)} tesisinde ayrıca şunlar işleniyor: {', '.join(materials)}.",
                    "supplier", None, [plant, *others])

    # certificate and analyses
    halal = analysis.product_halal(product, today)
    cert = halal["certificate"]
    if cert:
        counted("lateral", f"Helal belgesi {cert['certificate_no']} ({cert['issuer_name']}): kapsam "
                           f"{'ürün' if cert['scope'] == 'product' else 'yalnız tesis'}, geçerlilik bitişi "
                           f"{_tr(cert['valid_until'])}, son denetim {_tr(cert['last_audit_on'])} "
                           f"({cert['last_audit_result']}). Bugünkü durum: {halal['text'].lower()}.",
                "certificate", cert.get("evidence_id"))
        for point in cert.get("critical_points", []):
            counted("lateral", f"Helal kontrol noktası: {point}.", "certificate", cert.get("evidence_id"))
    else:
        counted("derived", "Bu ürün için kayıtlı helal belgesi yok.", "absence")
    tests = [a for a in store.all_records("analyses") if a["lot_id"] == lot_id]
    for test in tests:
        result = (f"{test['value']} {test['unit']}" if test["result_status"] == "quantified"
                  else f"tespit edilmedi (ölçüm sınırı {test['loq']} {test['unit']})"
                  if test["result_status"] == "not_detected" else "ölçülmedi")
        counted("lateral", f"Laboratuvar: {test['parameter']} {result}.", "analysis", test.get("evidence_id"))
    if not tests:
        counted("derived", "Bu parti için laboratuvar analiz raporu yok.", "absence")

    nutrition = product.get("nutrition_per_100g") or {}
    if question_type in ("diabetes", "overview") and nutrition:
        counted("label", f"100 g'da {nutrition.get('carbohydrate_g')} g karbonhidrat, {nutrition.get('sugars_g')} g şeker, "
                         f"{nutrition.get('fiber_g')} g lif; porsiyon {product.get('serving_g', 30)} g.", "label",
                production_doc)

    counted("derived", f"Kural motoru kararı ({verdict.profile_label}): {verdict.headline}.", "verdict")

    # text units: lexical search restricted to the documents behind the facts
    doc_ids = {f.source_id for f in facts.items if f.source_id}
    chunks, _bad = search_chunks(store.connect, doc_ids, question or verdict.headline, limit=MAX_CHUNKS)
    titles = {e["id"]: e.get("title", e["id"]) for e in store.all_records("evidence")}
    units = [TextUnit(f"C{i}", c.document_id, titles.get(c.document_id, c.document_id), c.text)
             for i, c in enumerate(chunks, start=1)]

    from foodchain.rag.communities import reports_for

    reports = [{"id": f"R{i}", "title": r["title"], "summary": r["summary"]}
               for i, r in enumerate(reports_for({lot_id} | ancestors), start=1)]

    return Packet(lot_id, question_type, question or verdict.profile_label, product["name"],
                  {"level": verdict.level, "headline": verdict.headline, "profile": verdict.profile_label,
                   "text": verdict.text},
                  facts.items, units, reports, hops)


def render(packet: Packet) -> str:
    """Plain-text context block given to the LLM."""
    lines = [f"ÜRÜN: {packet.product_name} (parti {packet.lot_id})",
             f"SORU: {packet.question}",
             f"KURAL MOTORU KARARI (değiştirilemez): seviye={packet.verdict['level']}; {packet.verdict['headline']}",
             "", "GRAF OLGULARI:"]
    lines += [f"[{f.id}] {f.text}" for f in packet.facts]
    if packet.reports:
        lines += ["", "TOPLULUK RAPORLARI:"] + [f"[{r['id']}] {r['title']}: {r['summary']}" for r in packet.reports]
    if packet.units:
        lines += ["", "BELGE PARÇALARI:"] + [f"[{u.id}] ({u.title}) {u.text}" for u in packet.units]
    return "\n".join(lines)
