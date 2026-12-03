"""Touchable journey ("food CV") graph drawn with QPainter. It always fits its box: no scrolling."""

from __future__ import annotations

from typing import Callable

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from foodchain.ui import theme as t
from foodchain.ui.layout import STAGE_TITLES, StageGraph, StageItem, build_stages
from foodchain.ui.theme import Theme
from foodchain.ui.widgets import font

STAGE_COLORS = {
    "ingredients": t.NODE_COLORS["ingredient_lot"],
    "production": t.NODE_COLORS["production"],
    "package": t.NODE_COLORS["finished_lot"],
    "transport": t.NODE_COLORS["transport"],
    "market": t.NODE_COLORS["market"],
}
STAGE_WEIGHT = {"ingredients": 1.35, "production": 1.2, "package": 0.95, "transport": 1.0, "market": 1.0}
MORE = "__more__"


class LineageView(QWidget):
    def __init__(self, th: Theme, nodes: list[dict], edges: list[dict],
                 on_node: Callable[[str], None], on_more: Callable[[list[str]], None],
                 highlight: set[str] | None = None, max_rows: int = 4, only_lit: bool = False):
        super().__init__()
        self.th = th
        self.on_node = on_node
        self.on_more = on_more
        self.highlight = highlight or set()
        self.graph: StageGraph = build_stages(nodes, edges, max_rows=max_rows)
        if only_lit and self.highlight:
            # Answer view: keep only the stages the answer actually rests on so boxes stay readable.
            keep = [i for i, col in enumerate(self.graph.columns)
                    if any(item.members & self.highlight for item in col)]
            self.graph.hidden = {new: self.graph.hidden[old] for new, old in enumerate(keep) if old in self.graph.hidden}
            self.graph.columns = [self.graph.columns[i] for i in keep]
        self.items: dict[str, StageItem] = {i.id: i for col in self.graph.columns for i in col}
        self.rects: dict[str, QRectF] = {}
        self.more_rects: dict[int, QRectF] = {}
        self.header_rects: list[tuple[QRectF, str]] = []
        self.pressed: str | None = None
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(th.px(140))

    def _lit(self, item: StageItem) -> bool:
        return not self.highlight or bool(item.members & self.highlight)

    # geometry -------------------------------------------------------------------------------
    def resizeEvent(self, event) -> None:  # noqa: N802
        self._place()
        super().resizeEvent(event)

    def _place(self) -> None:
        self.rects.clear()
        self.more_rects.clear()
        self.header_rects.clear()
        cols = self.graph.columns
        if not cols:
            return
        th = self.th
        header_h = QFontMetrics(font(th, th.caption, QFont.Weight.Bold)).height() + th.px(6)
        gap_x, gap_y = th.px(16), th.px(8)
        weights = [STAGE_WEIGHT[c[0].stage] for c in cols]
        usable = self.width() - gap_x * (len(cols) - 1)
        rows = max(len(c) + (1 if i in self.graph.hidden else 0) for i, c in enumerate(cols))
        area_h = self.height() - header_h
        node_h = min(th.px(76), (area_h - gap_y * (rows - 1)) / rows)
        x = 0.0
        for index, column in enumerate(cols):
            col_w = usable * weights[index] / sum(weights)
            self.header_rects.append((QRectF(x, 0, col_w, header_h), column[0].stage))
            count = len(column) + (1 if index in self.graph.hidden else 0)
            total = count * node_h + (count - 1) * gap_y
            y0 = header_h + (area_h - total) / 2
            for row, item in enumerate(column):
                self.rects[item.id] = QRectF(x, y0 + row * (node_h + gap_y), col_w, node_h)
            if index in self.graph.hidden:
                self.more_rects[index] = QRectF(x, y0 + len(column) * (node_h + gap_y), col_w, node_h)
            x += col_w + gap_x

    # painting -------------------------------------------------------------------------------
    def paintEvent(self, _event) -> None:  # noqa: N802
        if not self.rects:
            self._place()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        head_font = font(self.th, self.th.caption, QFont.Weight.Bold)
        p.setFont(head_font)
        for rect, stage in self.header_rects:
            p.setPen(QColor(STAGE_COLORS[stage]))
            p.drawText(rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, STAGE_TITLES[stage].upper())
        self._paint_edges(p)
        for item_id, rect in self.rects.items():
            self._paint_item(p, self.items[item_id], rect)
        for index, rect in self.more_rects.items():
            self._paint_more(p, len(self.graph.hidden[index]), rect)
        p.end()

    def _paint_edges(self, p: QPainter) -> None:
        for src, dst in self.graph.edges:
            if src not in self.rects or dst not in self.rects:
                continue
            a, b = self.rects[src], self.rects[dst]
            start, end = QPointF(a.right(), a.center().y()), QPointF(b.left(), b.center().y())
            dx = (end.x() - start.x()) * 0.55
            path = QPainterPath(start)
            path.cubicTo(QPointF(start.x() + dx, start.y()), QPointF(end.x() - dx, end.y()), end)
            lit = bool(self.highlight) and self._lit(self.items[src]) and self._lit(self.items[dst])
            pen = QPen(QColor(t.BRAND if lit else "#C9C3B6"), self.th.px(3 if lit else 2))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setOpacity(1.0 if lit or not self.highlight else 0.5)
            p.drawPath(path)
        p.setOpacity(1.0)

    def _paint_item(self, p: QPainter, item: StageItem, rect: QRectF) -> None:
        th = self.th
        color = QColor(STAGE_COLORS[item.stage])
        focus = item.stage == "package"
        body = rect.adjusted(1, 1, -1, -1)
        radius = th.px(10)
        fill = QColor(color) if focus else QColor(t.SURFACE)
        if self.pressed == item.id:
            fill = color.darker(125) if focus else QColor(color).lighter(185)
        p.setOpacity(1.0 if self._lit(item) else 0.3)
        p.setPen(QPen(QColor(t.WARN) if item.warn else color, th.px(2)))
        p.setBrush(fill)
        p.drawRoundedRect(body, radius, radius)
        if not focus:
            clip = QPainterPath()
            clip.addRoundedRect(body, radius, radius)
            p.save()
            p.setClipPath(clip)
            p.fillRect(QRectF(body.left(), body.top(), th.px(6), body.height()), color)
            p.restore()
        inner = body.adjusted(th.px(13), th.px(5), -th.px(7), -th.px(5))
        title_font = font(th, th.px(14), QFont.Weight.Bold)
        sub_font = font(th, th.caption)
        tm, sm = QFontMetrics(title_font), QFontMetrics(sub_font)
        sub_h = sm.height()
        title_lines = max(1, int((inner.height() - sub_h + th.px(2)) // tm.lineSpacing()))
        p.setFont(title_font)
        p.setPen(QColor("#FFFFFF") if focus else QColor(t.INK))
        p.drawText(QRectF(inner.left(), inner.top(), inner.width(), inner.height() - sub_h),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   _wrap(item.title, tm, int(inner.width()), title_lines))
        p.setFont(sub_font)
        p.setPen(QColor("#CFE7DC") if focus else QColor(t.WARN if item.warn else t.MUTED))
        p.drawText(QRectF(inner.left(), inner.bottom() - sub_h, inner.width(), sub_h),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   sm.elidedText(item.subtitle, Qt.TextElideMode.ElideRight, int(inner.width())))
        p.setOpacity(1.0)

    def _paint_more(self, p: QPainter, count: int, rect: QRectF) -> None:
        body = rect.adjusted(1, 1, -1, -1)
        p.setPen(QPen(QColor(t.MUTED), self.th.px(2), Qt.PenStyle.DashLine))
        p.setBrush(QColor("#E7E2D7") if self.pressed == MORE else QColor(t.PAPER))
        p.drawRoundedRect(body, self.th.px(10), self.th.px(10))
        p.setPen(QColor(t.INK))
        p.setFont(font(self.th, self.th.small, QFont.Weight.Bold))
        p.drawText(body, Qt.AlignmentFlag.AlignCenter, f"+{count} daha")

    # touch ----------------------------------------------------------------------------------
    def _hit(self, pos: QPointF) -> tuple[str | None, int | None]:
        for item_id, rect in self.rects.items():
            if rect.contains(pos):
                return item_id, None
        for index, rect in self.more_rects.items():
            if rect.contains(pos):
                return MORE, index
        return None, None

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self.pressed, _ = self._hit(event.position())
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        hit, index = self._hit(event.position())
        pressed, self.pressed = self.pressed, None
        self.update()
        if hit is None or hit != pressed:
            return
        if hit == MORE and index is not None:
            self.on_more(self.graph.hidden[index])
        else:
            self.on_node(hit)


def _wrap(text: str, metrics: QFontMetrics, width: int, max_lines: int) -> str:
    """Greedy word wrap to ``max_lines``; the last line is elided."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if metrics.horizontalAdvance(candidate) <= width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        lines = lines[:max_lines - 1] + [" ".join(lines[max_lines - 1:])]
    if lines:
        lines[-1] = metrics.elidedText(lines[-1], Qt.TextElideMode.ElideRight, width)
    return "\n".join(lines)
