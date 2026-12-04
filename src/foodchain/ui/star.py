"""Star graph shown right after a scan (reference image, design 2026-12-04 §7.4).

Centre: product + lot. Around it: the records GraphRAG walks for this lot — ingredients, producer,
production line, market, documents — and, once a profile is chosen, the health risk and the profile
itself. Nodes the decision rests on are lit; the rest are dimmed. Pure data in star_nodes(), drawing
in StarView.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import networkx as nx
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from foodchain import analysis
from foodchain import app as store
from foodchain.ui.theme import Theme
from foodchain.ui.widgets import font

STAR_COLORS = {"ingredient": "#2E9E5B", "org": "#3B6FD8", "document": "#8B5CF6", "risk": "#D64545",
               "production": "#E08A1E"}
LEGEND = (("ingredient", "Hammadde"), ("org", "Kurum"), ("document", "Belge"), ("risk", "Sağlık riski"),
          ("production", "Üretim"))
BACKGROUND, CENTER = "#101820", "#1E6B4F"
ALLERGEN_TITLES = {"gluten": "Gluten", "milk": "Süt", "nuts": "Fındık", "peanut": "Yer fıstığı", "egg": "Yumurta"}
MORE = "__more__"
# (column, row) of the 3x3 grid around the centre, clockwise from the top-left like the reference image
SLOTS = ((0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2), (0, 2), (0, 1))


@dataclass
class StarNode:
    id: str
    title: str
    subtitle: str
    category: str
    node_ids: tuple[str, ...] = ()
    evidence_id: str | None = None
    lit: bool = False
    members: list[str] = field(default_factory=list)   # for the "+N" node: hidden node ids


def _short(label: str) -> str:
    return label.split("·")[0].strip() if "·" in label else label


def _tail(label: str) -> str:
    return label.split("·")[-1].strip()


def _focus(lot_id: str, profile: str | None, entry: dict | None) -> tuple[set[str], set[str], str | None, str]:
    """(lit node ids, lit evidence ids, level, headline) of the decision for this profile."""
    if not profile:
        return set(), set(), None, ""
    verdict = analysis.verdict(lot_id, profile)
    if entry and entry.get("fact_meta"):
        meta = [entry["fact_meta"].get(ref) or {} for ref in entry.get("evidence", [])]
        nodes = {n for m in meta for n in m.get("node_ids") or []}
        docs = {m["source_id"] for m in meta if m.get("source_id")}
        return nodes, docs, entry.get("level") or verdict.level, entry.get("headline") or verdict.headline
    nodes = set(verdict.highlight) | {n for e in verdict.evidence for n in e.node_ids}
    docs = {e.evidence_id for e in verdict.evidence if e.evidence_id}
    return nodes, docs, verdict.level, verdict.headline


def _risk(profile: str, level: str | None, headline: str) -> StarNode | None:
    if profile in ALLERGEN_TITLES:
        name = ALLERGEN_TITLES[profile]
        title = {"contains": f"{name} alerjeni", "possible": f"{name} bulaşması",
                 "unverified": f"{name} doğrulanamadı"}.get(level or "", f"{name}: bulgu yok")
        return StarNode("risk", title, headline, "risk")
    if profile == "halal":
        return StarNode("risk", "Helal durumu", headline, "risk")
    if profile == "diabetes":
        return StarNode("risk", "Karbonhidrat", headline, "risk")
    return None


ALLERGEN_PROFILE = {"gluten": "gluten", "süt": "milk", "fındık": "nuts", "sert kabuklu meyve": "nuts",
                    "yer fıstığı": "peanut", "yumurta": "egg"}
NAMES = {"gluten": "Gluten", "süt": "Süt", "fındık": "Fındık", "sert kabuklu meyve": "Sert kabuklu",
         "yer fıstığı": "Yer fıstığı", "yumurta": "Yumurta", "susam": "Susam", "soya": "Soya"}


def _overview_risks(lot_id: str, limit: int = 2) -> list[StarNode]:
    """Right after a scan: the strongest health risks as red nodes (contains before possible before
    unverified; allergens with a profile card first). Not lit, so nothing else is dimmed."""
    groups = analysis.allergen_overview(lot_id)
    titles = {"contains": "{} alerjeni", "possible": "{} bulaşması", "unverified": "{} doğrulanamadı"}
    subtitles = {"contains": "İçerir", "possible": "Bulaşma ihtimali", "unverified": "Doğrulanamadı"}
    ranked = []
    for rank, level in enumerate(("contains", "possible", "unverified")):
        for item in groups.get(level, []):
            profile = ALLERGEN_PROFILE.get(item)
            ranked.append((profile is None, rank, item, level, profile))
    ranked.sort(key=lambda r: (r[0], r[1]))
    nodes, seen = [], set()
    for _no_card, _rank, item, level, profile in ranked:
        key = profile or "overview"
        if key in seen and profile:
            continue
        seen.add(key)
        title = "Alerjen beyanı eksik" if item == "alerjen beyanı" else titles[level].format(NAMES.get(item, item.capitalize()))
        nodes.append(StarNode(f"risk:{key}", title, subtitles[level], "risk"))
        if len(nodes) == limit:
            break
    return nodes


def star_nodes(lot_id: str, profile: str | None = None, entry: dict | None = None,
               max_nodes: int = 8) -> tuple[list[StarNode], list[StarNode]]:
    graph = store.graph()
    lot = graph.nodes[lot_id]
    lit_nodes, lit_docs, level, headline = _focus(lot_id, profile, entry)
    fixed: list[StarNode] = []
    if profile and profile != "overview":
        risk = _risk(profile, level, headline)
        if risk:
            fixed.append(risk)
        fixed.append(StarNode("profile", "Alerji profili" if profile in ALLERGEN_TITLES else "Profil",
                              analysis.PROFILES[profile][0], "risk"))
    for node in fixed:
        node.lit = True
    if not profile:
        fixed = _overview_risks(lot_id)

    candidates: list[StarNode] = []
    facility = lot.get("facility_id")
    if facility in graph:
        candidates.append(StarNode(facility, "Üretici", _short(graph.nodes[facility].get("label", facility)), "org", (facility,)))
    line = lot.get("production_line_id")
    if line in graph:
        candidates.append(StarNode(line, "Üretim hattı", _tail(graph.nodes[line].get("label", line)), "production", (line,)))
    ancestors = nx.ancestors(graph, lot_id)
    for node_id in sorted(a for a in ancestors if graph.nodes[a].get("type") == "ingredient_lot"):
        data = graph.nodes[node_id]
        title = data.get("material") or data.get("label", node_id).split(" partisi")[0]
        plant = next((p for p in graph.predecessors(node_id) if graph.nodes[p].get("type") == "facility"), None)
        subtitle = _short(graph.nodes[plant].get("label", "")) if plant else "Kaynak kaydı yok"
        candidates.append(StarNode(node_id, title, subtitle, "ingredient", (node_id,)))
    for node_id in sorted(d for d in nx.descendants(graph, lot_id) if graph.nodes[d].get("type") == "market"):
        candidates.append(StarNode(node_id, "Market", _short(graph.nodes[node_id].get("label", node_id)), "org", (node_id,)))
    for other in sorted(lit_nodes - ancestors - {lot_id}):
        data = graph.nodes.get(other, {}) if other in graph else {}
        if data.get("type") == "finished_lot":
            record = next((d.get("source_id") for _a, _b, d in graph.in_edges(other, data=True)), None)
            candidates.append(StarNode(other, "Aynı hatta", data.get("label", other).split("·")[0].strip(),
                                       "production", (other,), record))
    for doc in sorted({a["evidence_id"] for a in store.all_records("analyses")
                       if a.get("lot_id") == lot_id and a.get("evidence_id")}):
        lab = (store.one_record("evidence", doc) or {}).get("title", "")
        candidates.append(StarNode(f"doc:{doc}", "Analiz raporu", _short(lab), "document", (), doc))
    for doc in sorted(lit_docs):
        record = store.one_record("evidence", doc) or {}
        title = {"line_cleaning": "Hat temizliği", "lab_report": "Analiz raporu", "halal_certificate": "Helal belgesi",
                 "shipment": "Sevk irsaliyesi"}.get(record.get("doc_kind") or "", "")
        if not title:
            title = ("Hat temizliği" if doc.startswith("EV-TMZ") else "Analiz raporu" if doc.startswith("EV-RAP")
                     else "Helal belgesi" if doc.startswith("EV-HLL") else "")
        if title:
            candidates.append(StarNode(f"doc:{doc}", title, _short(record.get("title", "")), "document", (), doc))

    seen: set[str] = set()
    unique = []
    for node in candidates:
        if node.id not in seen:
            seen.add(node.id)
            node.lit = bool(set(node.node_ids) & lit_nodes) or (node.evidence_id in lit_docs if node.evidence_id else False)
            unique.append(node)
    unique.sort(key=lambda n: not n.lit)                    # stable: lit first, then history order
    room = max(0, max_nodes - len(fixed))
    shown = fixed + unique[:room]
    return shown[:max_nodes], unique[room:]


# ---------------------------------------------------------------------------------------------
# drawing

class StarView(QWidget):
    def __init__(self, th: Theme, center_title: str, center_subtitle: str, nodes: list[StarNode],
                 more: list[StarNode], on_node: Callable[[StarNode], None], on_more: Callable[[list[StarNode]], None]):
        super().__init__()
        self.th, self.center_title, self.center_subtitle = th, center_title, center_subtitle
        self.nodes, self.more, self.on_node, self.on_more = list(nodes), list(more), on_node, on_more
        if self.more or len(self.nodes) > len(SLOTS):
            # eight slots around the centre (reference image); the last one becomes "+N"
            self.more = self.nodes[len(SLOTS) - 1:] + self.more
            self.nodes = self.nodes[:len(SLOTS) - 1] + [StarNode(MORE, f"+{len(self.more)} kayıt", "Dokunun", "org")]
        self.any_lit = any(n.lit for n in self.nodes)
        self.rects: dict[str, QRectF] = {}
        self.pressed: str | None = None
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(th.px(200), th.px(160))

    def _layout(self) -> tuple[QPointF, float]:
        th = self.th
        legend_h = th.px(22)
        area = QRectF(0, 0, self.width(), self.height() - legend_h)
        center = area.center()
        bw, bh = min(th.px(140), area.width() * 0.31), th.px(44)
        pad = th.px(8)
        xs = (pad + bw / 2, center.x(), area.width() - pad - bw / 2)
        ys = (pad + bh / 2, center.y(), area.height() - pad / 2 - bh / 2)
        self.rects.clear()
        for node, (col, row) in zip(self.nodes, SLOTS):
            self.rects[node.id] = QRectF(xs[col] - bw / 2, ys[row] - bh / 2, bw, bh)
        radius = min(area.width() * 0.17, area.height() * 0.24)
        return center, radius

    def paintEvent(self, _event) -> None:  # noqa: N802
        th = self.th
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(BACKGROUND))
        p.drawRoundedRect(QRectF(self.rect()), th.px(14), th.px(14))
        center, radius = self._layout()
        for node in self.nodes:
            rect = self.rects[node.id]
            color = QColor(STAR_COLORS[node.category])
            dim = self.any_lit and not node.lit
            line = QColor(color if node.lit else "#5C6B7A")
            line.setAlpha(70 if dim else 220)
            p.setPen(QPen(line, th.px(2.2) if node.lit else th.px(1)))
            p.drawLine(center, rect.center())
        p.setPen(QPen(QColor("#2FBF8F"), th.px(3)))
        p.setBrush(QColor(CENTER))
        p.drawEllipse(center, radius, radius)
        p.setPen(QColor("white"))
        p.setFont(font(th, th.px(15), QFont.Weight.Bold))
        title_rect = QRectF(center.x() - radius * 0.9, center.y() - radius * 0.55, radius * 1.8, radius * 0.75)
        p.drawText(title_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom | Qt.TextFlag.TextWordWrap,
                   self.center_title)
        p.setFont(font(th, th.px(11)))
        p.setPen(QColor("#CDE7DC"))
        p.drawText(QRectF(center.x() - radius, center.y() + radius * 0.22, radius * 2, radius * 0.4),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, self.center_subtitle)
        for node in self.nodes:
            self._paint_node(p, node, self.rects[node.id])
        self._paint_legend(p)
        p.end()

    def _paint_node(self, p: QPainter, node: StarNode, rect: QRectF) -> None:
        th = self.th
        color = QColor(STAR_COLORS[node.category])
        dim = self.any_lit and not node.lit
        fill = QColor("#1A2430") if self.pressed != node.id else QColor("#26384A")
        border = QColor(color)
        border.setAlpha(90 if dim else 255)
        p.setPen(QPen(border, th.px(2.4) if node.lit else th.px(1.4)))
        p.setBrush(fill)
        p.drawRoundedRect(rect, th.px(9), th.px(9))
        text = QColor("white")
        text.setAlpha(120 if dim else 255)
        p.setPen(text)
        p.setFont(font(th, th.px(13), QFont.Weight.Bold))
        inner = rect.adjusted(th.px(6), th.px(3), -th.px(6), -th.px(3))
        metrics = QFontMetrics(p.font())
        p.drawText(QRectF(inner.x(), inner.y(), inner.width(), inner.height() * 0.55),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
                   metrics.elidedText(node.title, Qt.TextElideMode.ElideRight, int(inner.width())))
        p.setFont(font(th, th.px(10)))
        sub = QColor("#AFC0CF")
        sub.setAlpha(110 if dim else 255)
        p.setPen(sub)
        small = QFontMetrics(p.font())
        p.drawText(QRectF(inner.x(), inner.y() + inner.height() * 0.52, inner.width(), inner.height() * 0.48),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
                   small.elidedText(node.subtitle, Qt.TextElideMode.ElideRight, int(inner.width())))

    def _paint_legend(self, p: QPainter) -> None:
        th = self.th
        y = self.height() - th.px(14)
        x = th.px(12)
        p.setFont(font(th, th.px(10)))
        metrics = QFontMetrics(p.font())
        for category, name in LEGEND:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(STAR_COLORS[category]))
            p.drawEllipse(QPointF(x + th.px(4), y), th.px(4), th.px(4))
            p.setPen(QColor("#C8D3DC"))
            p.drawText(QPointF(x + th.px(11), y + metrics.ascent() / 2 - 1), name)
            x += th.px(11) + metrics.horizontalAdvance(name) + th.px(12)

    def _hit(self, pos: QPointF) -> StarNode | None:
        for node in self.nodes:
            if self.rects.get(node.id, QRectF()).contains(pos):
                return node
        return None

    def mousePressEvent(self, event) -> None:  # noqa: N802
        node = self._hit(event.position())
        self.pressed = node.id if node else None
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        node = self._hit(event.position())
        pressed, self.pressed = self.pressed, None
        self.update()
        if node and node.id == pressed:
            if node.id == MORE:
                self.on_more(self.more)
            else:
                self.on_node(node)
