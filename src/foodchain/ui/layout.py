"""Pure (Qt-free) helpers for the kiosk UI: journey stages, short labels, text pages."""

from __future__ import annotations

import re
from dataclasses import dataclass

TYPE_TITLES = {
    "farm": "Tarla / Kaynak",
    "facility": "Tesis",
    "ingredient_lot": "Hammadde",
    "production_line": "Üretim hattı",
    "production": "Üretim",
    "finished_lot": "Bu paket",
    "transport": "Taşıma",
    "market": "Market",
}

TYPE_EXPLAINERS = {
    "farm": "Hammaddenin yetiştirildiği ya da elde edildiği yer.",
    "facility": "Hammaddenin işlendiği ya da ürünün yapıldığı tesis.",
    "ingredient_lot": "Bu üründe kullanılan bir hammadde partisi.",
    "production_line": "Ürünün fabrikada üretildiği hat.",
    "production": "Hammaddelerin bu ürüne dönüştüğü üretim adımı.",
    "finished_lot": "Elinizdeki paketin ait olduğu üretim partisi.",
    "transport": "Ürünün fabrikadan markete taşınması.",
    "market": "Ürünün satışa sunulduğu mağaza.",
}


@dataclass
class StageItem:
    """One box on the consumer-facing journey graph; ``members`` are the raw lineage nodes it covers."""
    id: str                # raw node opened when the box is tapped
    stage: str             # ingredients | production | package | transport | market
    title: str
    subtitle: str
    members: set[str]
    warn: bool = False


@dataclass
class StageGraph:
    columns: list[list[StageItem]]
    edges: list[tuple[str, str]]          # item id -> item id
    hidden: dict[int, list[str]]          # column index -> raw node ids folded into a "+N" box


STAGES = ("ingredients", "production", "package", "transport", "market")
STAGE_TITLES = {"ingredients": "Hammadde", "production": "Üretim", "package": "Bu paket",
                "transport": "Taşıma", "market": "Market"}
_LOT_SUFFIX = re.compile(r"\s+partisi\b.*$", re.IGNORECASE)


_MONTHS = ("Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara")


def short_date(iso: str | None) -> str:
    """'2026-11-24' -> '24 Kas 2026'; anything else is returned unchanged."""
    if not iso or len(iso) < 10 or iso[4] != "-":
        return iso or ""
    return f"{int(iso[8:10])} {_MONTHS[int(iso[5:7]) - 1]} {iso[:4]}"


def _short(label: str) -> str:
    return split_label(label)[0]


def build_stages(nodes: list[dict], edges: list[dict], max_rows: int = 4) -> StageGraph:
    """Collapse a lot's raw lineage into five consumer stages.

    Farms and supplier plants are folded into the ingredient they feed; the manufacturing
    facility and line are folded into the production step. Every raw node stays reachable
    through the step-by-step detail screens.
    """
    by_id = {n["id"]: n for n in nodes}
    parents: dict[str, set[str]] = {i: set() for i in by_id}
    for e in edges:
        if e["from"] in by_id and e["to"] in by_id:
            parents[e["to"]].add(e["from"])

    def ancestors(node_id: str) -> set[str]:
        seen: set[str] = set()
        todo = list(parents[node_id])
        while todo:
            cur = todo.pop()
            if cur not in seen:
                seen.add(cur)
                todo.extend(parents[cur])
        return seen

    def of_type(kind: str) -> list[str]:
        return sorted(i for i, n in by_id.items() if n.get("type") == kind)

    def supplier_side(node_id: str) -> bool:
        node = by_id[node_id]
        if node.get("type") == "farm":
            return True
        if node.get("type") != "facility":
            return False
        # Explicit role wins; the starter fixture has none, so a plant feeding an ingredient lot
        # (and not a production step) is treated as the supplier's plant.
        role = node.get("facility_role")
        return role == "supplier_processing" if role else not any(
            by_id[c].get("type") == "production" for c, ps in parents.items() if node_id in ps)

    columns: dict[str, list[StageItem]] = {s: [] for s in STAGES}
    claimed: set[str] = set()
    for lot in of_type("ingredient_lot"):
        ups = {a for a in ancestors(lot) if supplier_side(a)}
        farms = [a for a in sorted(ups) if by_id[a].get("type") == "farm"]
        name = _LOT_SUFFIX.sub("", _short(by_id[lot].get("label", lot))) or lot
        origin = _short(by_id[farms[0]].get("label", farms[0])) if farms else "Kaynak kaydı yok"
        columns["ingredients"].append(StageItem(lot, "ingredients", name, origin, {lot} | ups, warn=not farms))
        claimed |= {lot} | ups

    for prod in of_type("production"):
        site = {a for a in ancestors(prod) if a not in claimed
                and by_id[a].get("type") in ("facility", "production_line")}
        facility = next((a for a in sorted(site) if by_id[a].get("type") == "facility"), None)
        line = next((a for a in sorted(site) if by_id[a].get("type") == "production_line"), None)
        title = _short(by_id[facility]["label"]) if facility else _short(by_id[prod].get("label", prod))
        subtitle = _short(by_id[line]["label"]) if line else "Üretim"
        columns["production"].append(StageItem(prod, "production", title, subtitle, {prod} | site))
        claimed |= {prod} | site

    for lot in of_type("finished_lot"):
        part = by_id[lot].get("label", lot).split("·")[-1].strip()
        columns["package"].append(StageItem(lot, "package", "Bu paket", part[:1].upper() + part[1:], {lot}))
    for node_id in of_type("transport"):
        title, org = split_label(by_id[node_id].get("label", node_id))
        columns["transport"].append(StageItem(node_id, "transport", org or title,
                                              short_date(by_id[node_id].get("shipment_date")) or "Sevkiyat", {node_id}))
    for node_id in of_type("market"):
        title, org = split_label(by_id[node_id].get("label", node_id))
        columns["market"].append(StageItem(node_id, "market", title, org, {node_id}))

    ordered = [columns[s] for s in STAGES if columns[s]]
    hidden: dict[int, list[str]] = {}
    for index, column in enumerate(ordered):
        if len(column) > max_rows:
            hidden[index] = [item.id for item in column[max_rows - 1:]]
            del column[max_rows - 1:]
    owner = {m: item.id for column in ordered for item in column for m in item.members}
    item_edges = sorted({(owner[e["from"]], owner[e["to"]]) for e in edges
                         if e["from"] in owner and e["to"] in owner and owner[e["from"]] != owner[e["to"]]})
    return StageGraph(ordered, item_edges, hidden)


def journey_order(nodes: list[dict], edges: list[dict]) -> list[str]:
    """Raw node ids in the order a shopper reads the journey: each ingredient from its source,
    then the factory, the package, shipping and the shop. Nodes outside any stage go last."""
    graph = build_stages(nodes, edges, max_rows=10_000)
    rank = {"farm": 0, "facility": 1, "ingredient_lot": 2, "production_line": 3, "production": 4}
    types = {n["id"]: n.get("type", "") for n in nodes}
    order: list[str] = []
    for column in graph.columns:
        for item in column:
            order.extend(sorted(item.members, key=lambda i: (rank.get(types[i], 9), i)))
    order.extend(sorted(i for i in types if i not in order))
    return order


def split_label(label: str) -> tuple[str, str]:
    """'Hasvera Kooperatifi · Konya buğday parseli HV-42' -> ('Konya buğday parseli HV-42', 'Hasvera Kooperatifi')."""
    parts = [p.strip() for p in label.split("·") if p.strip()]
    if len(parts) >= 2:
        return parts[-1], " · ".join(parts[:-1])
    return label.strip(), ""


_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def paginate(text: str, max_chars: int) -> list[str]:
    """Split text into kiosk pages at sentence boundaries; a page never exceeds ``max_chars``
    unless a single sentence is longer, in which case it is cut at a word boundary."""
    pages: list[str] = []
    current = ""
    for sentence in _SENTENCE.split(" ".join(text.split())):
        while len(sentence) > max_chars:
            cut = sentence.rfind(" ", 0, max_chars)
            cut = cut if cut > 0 else max_chars
            if current:
                pages.append(current)
                current = ""
            pages.append(sentence[:cut].rstrip() + " …")
            sentence = sentence[cut:].lstrip()
        candidate = f"{current} {sentence}".strip()
        if len(candidate) <= max_chars:
            current = candidate
        else:
            pages.append(current)
            current = sentence
    if current:
        pages.append(current)
    return pages or [""]
