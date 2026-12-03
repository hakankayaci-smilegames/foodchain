"""Kiosk screens. Each builder returns a fresh fixed-size page: nothing on screen scrolls; long
content is split into pages with explicit previous/next touch buttons."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

import cv2
from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from foodchain.ui import theme as t
from foodchain.ui.data import ALLERGEN_TEXT, ANALYSIS_STATUS, INCOMPLETE, QUESTIONS, tr_date
from foodchain.ui.layout import TYPE_EXPLAINERS, TYPE_TITLES, journey_order, paginate, split_label
from foodchain.ui.lineage import LineageView
from foodchain.ui.widgets import back_button, button, card, chip, font, label, top_bar

if TYPE_CHECKING:
    from foodchain.ui.main import KioskWindow

TONE = {"ok": (t.OK, t.OK_SOFT), "warn": (t.WARN, t.WARN_SOFT), "alert": (t.ALERT, t.ALERT_SOFT),
        "muted": (t.MUTED, "#ECE8DF")}

NODE_FACTS = [
    ("production_date", "Üretim tarihi", tr_date),
    ("shipment_date", "Sevk tarihi", tr_date),
    ("best_before_date", "Son tüketim", tr_date),
    ("manufacturer_lot_code", "Üretici parti kodu", str),
    ("material", "Hammadde", str),
    ("quantity", "Miktar", None),
    ("quantity_packs", "Paket sayısı", lambda v: f"{v:,}".replace(",", ".") + " paket"),
    ("recipe_version", "Tarif sürümü", str),
]


def page(th, bar: QWidget, *, bg: str = t.PAPER) -> tuple[QWidget, QVBoxLayout]:
    root = QWidget()
    root.setStyleSheet(f"background:{bg};")
    outer = QVBoxLayout(root)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)
    outer.addWidget(bar)
    body = QVBoxLayout()
    m = th.px(12)
    body.setContentsMargins(m, th.px(10), m, m)
    body.setSpacing(th.px(10))
    outer.addLayout(body, 1)
    return root, body


def pager(th, total: int, index: int, go: Callable[[int], None], *, noun: str = "sayfa") -> QWidget:
    """Previous / position / next row. Hidden entirely when there is a single page."""
    row_w = QWidget()
    row = QHBoxLayout(row_w)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(th.px(10))
    if total <= 1:
        row_w.setFixedHeight(0)
        return row_w
    prev = button(th, f"‹ Önceki {noun}", lambda: go(index - 1), kind="secondary")
    nxt = button(th, f"Sonraki {noun} ›", lambda: go(index + 1), kind="primary")
    prev.setEnabled(index > 0)
    nxt.setEnabled(index < total - 1)
    pos = label(th, f"{index + 1} / {total}", th.body, color=t.MUTED, bold=True, align=Qt.AlignmentFlag.AlignCenter)
    pos.setFixedWidth(th.px(90))
    row.addWidget(prev)
    row.addWidget(pos)
    row.addWidget(nxt)
    return row_w


class Tappable(QWidget):
    def __init__(self, on_tap: Callable[[], None]):
        super().__init__()
        self.on_tap = on_tap
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

    def mouseReleaseEvent(self, _event) -> None:  # noqa: N802
        self.on_tap()


# 1. Attract / idle -----------------------------------------------------------------------------
class IdleScreen(QWidget):
    """Text-free attract screen: one pulsing QR glyph, the whole screen is the start button."""

    def __init__(self, w: "KioskWindow"):
        super().__init__()
        self.w = w
        self.phase = 0.0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._step)
        self.timer.start(50)

    def _step(self) -> None:
        self.phase = (self.phase + 0.05) % 1.0
        self.update()

    def mouseReleaseEvent(self, _event) -> None:  # noqa: N802
        self.timer.stop()
        self.w.show_scan()

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(t.BRAND_DARK))
        c = QPointF(self.width() / 2, self.height() / 2)
        base = min(self.width(), self.height()) * 0.22
        # expanding ring = "touch here"
        ring = QColor("#6FB898")
        ring.setAlphaF(max(0.0, 0.55 * (1 - self.phase)))
        p.setPen(QPen(ring, self.w.th.px(4)))
        p.setBrush(Qt.BrushStyle.NoBrush)
        r = base * (1.05 + 0.45 * self.phase)
        p.drawEllipse(c, r, r)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#2E8B66"))
        p.drawEllipse(c, base, base)
        # QR viewfinder glyph: four corner brackets and three finder squares
        g = base * 0.95
        x0, y0 = c.x() - g / 2, c.y() - g / 2
        pen = QPen(QColor("#FFFFFF"), self.w.th.px(7))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        k = g * 0.28
        for cx, cy, dx, dy in ((x0, y0, 1, 1), (x0 + g, y0, -1, 1), (x0, y0 + g, 1, -1), (x0 + g, y0 + g, -1, -1)):
            p.drawLine(QPointF(cx, cy), QPointF(cx + dx * k, cy))
            p.drawLine(QPointF(cx, cy), QPointF(cx, cy + dy * k))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#FFFFFF"))
        s = g * 0.2
        for fx, fy in ((0.2, 0.2), (0.6, 0.2), (0.2, 0.6)):
            p.drawRoundedRect(QRectF(x0 + g * fx, y0 + g * fy, s, s), s * 0.2, s * 0.2)
        p.drawRoundedRect(QRectF(x0 + g * 0.62, y0 + g * 0.62, s * 0.55, s * 0.55), 2, 2)
        p.setFont(font(self.w.th, self.w.th.px(22), QFont.Weight.DemiBold))
        p.setPen(QColor("#D7EBE1"))
        top = c.y() + base * 1.3
        p.drawText(QRectF(0, top, self.width(), self.w.th.px(40)), Qt.AlignmentFlag.AlignCenter, "Okutmak için basın")
        p.end()


def idle_screen(w: "KioskWindow") -> QWidget:
    return IdleScreen(w)


# 2. Scan ---------------------------------------------------------------------------------------
class ScanScreen(QWidget):
    def __init__(self, w: "KioskWindow"):
        super().__init__()
        self.w = w
        th = w.th
        self.seq = -1
        root, body = page(th, top_bar(th, back_button(th, "← Vazgeç", w.show_idle), "Ürünü okutun"))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(root)

        row = QHBoxLayout()
        row.setSpacing(th.px(14))
        self.preview = QLabel("Kamera açılıyor…")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFont(font(th, th.body))
        self.preview.setStyleSheet(f"background:#0B1915; color:#CFE7DC; border-radius:{th.px(16)}px;")
        self.preview.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        row.addWidget(self.preview, 3)

        side_w, side = card(th, padding=16, spacing=10)
        side_w.setFixedWidth(th.px(270))
        side.addWidget(label(th, "QR kodu çerçeveye tutun", th.title, bold=True))
        side.addWidget(label(th, "Paketi kameradan 20–30 cm uzakta, düz tutun. Kod okununca ürün kendiliğinden açılır.",
                             th.small, color=t.MUTED))
        self.status = label(th, "", th.small, color=t.WARN, bold=True)
        side.addWidget(self.status)
        side.addStretch()
        side.addWidget(label(th, "QR yoksa örnek ürünler", th.caption, color=t.MUTED, bold=True))
        for code, name in w.data.featured_codes(3):
            side.addWidget(button(th, name, lambda c=code: w.open_code(c), kind="quiet", height=th.px(46)))
        row.addWidget(side_w)
        body.addLayout(row, 1)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def start(self) -> None:
        if not self.w.camera.start():
            self.preview.setText("Kamera bulunamadı")
            self.status.setText("Kamera açılamadı. Örnek ürünlerden birini seçin.")
            return
        self.timer.start(66)

    def stop(self) -> None:
        self.timer.stop()
        self.w.camera.stop()
        self.w.qr.clear()

    def _tick(self) -> None:
        code = self.w.qr.take_result()
        if code:
            self.w.open_code(code)
            return
        if self.w.camera.failed:
            self.status.setText("Görüntü alınamıyor. Örnek ürünlerden birini seçin.")
        seq, frame = self.w.camera.latest()
        if frame is None or seq == self.seq:
            return
        self.seq = seq
        self.w.qr.submit(frame)
        size = self.preview.size()
        h, wd = frame.shape[:2]
        scale = min(size.width() / wd, size.height() / h)
        if scale <= 0:
            return
        small = cv2.resize(frame, (max(1, int(wd * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        image = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.strides[0], QImage.Format.Format_RGB888)
        self.preview.setPixmap(QPixmap.fromImage(image.copy()))


# 3. Product ------------------------------------------------------------------------------------
def allergen_chips(th, warnings: list[str], may_contain: list[str] | None = None) -> QWidget:
    holder = QWidget()
    holder.setStyleSheet("background:transparent;")
    grid = QGridLayout(holder)
    grid.setContentsMargins(0, 0, 0, 0)
    grid.setHorizontalSpacing(th.px(6))
    grid.setVerticalSpacing(th.px(6))
    items = [w for w in warnings if w != INCOMPLETE]
    for i, item in enumerate(items):
        grid.addWidget(chip(th, ALLERGEN_TEXT.get(item, item.capitalize()) + " içerir", t.ALERT, t.ALERT_SOFT),
                       i // 2, i % 2, Qt.AlignmentFlag.AlignLeft)
    row = (len(items) + 1) // 2
    traces = [m for m in (may_contain or []) if m not in items]
    if traces:
        names = ", ".join(ALLERGEN_TEXT.get(m, m).lower() for m in traces)
        grid.addWidget(chip(th, f"Eser miktarda {names} içerebilir", t.WARN, t.WARN_SOFT),
                       row, 0, 1, 2, Qt.AlignmentFlag.AlignLeft)
        row += 1
    if INCOMPLETE in warnings:
        grid.addWidget(chip(th, "Alerjen beyanı eksik", t.WARN, t.WARN_SOFT), row, 0, 1, 2, Qt.AlignmentFlag.AlignLeft)
    elif not items and not traces:
        grid.addWidget(chip(th, "Etikette alerjen uyarısı yok", t.MUTED, "#ECE8DF"), row, 0, 1, 2, Qt.AlignmentFlag.AlignLeft)
    return holder


def product_screen(w: "KioskWindow") -> QWidget:
    th, p = w.th, w.passport
    product, lot = p["product"], next(n for n in p["history"] if n["id"] == p["lot_id"])
    root, body = page(th, top_bar(th, back_button(th, "← Yeni ürün", w.show_scan),
                                  product.get("name", "Ürün")))
    info_w, info_box = card(th, padding=10, spacing=0)
    info = QHBoxLayout()
    info.setSpacing(th.px(16))
    info_box.addLayout(info)
    who = QVBoxLayout()
    who.setSpacing(th.px(2))
    brand = " · ".join(x for x in [product.get("brand_name"), f"{product.get('net_weight_g')} g"
                                   if product.get("net_weight_g") else None] if x)
    who.addWidget(label(th, brand.upper(), th.caption, color=t.MUTED, bold=True, wrap=False))
    who.addWidget(label(th, product.get("product_description") or product.get("name", ""), th.title, bold=True))
    info.addLayout(who, 1)
    info.addWidget(allergen_chips(th, product.get("warnings", []), product.get("may_contain")), 0,
                   Qt.AlignmentFlag.AlignVCenter)
    dates = QVBoxLayout()
    dates.setSpacing(th.px(2))
    for title, value in (("Üretim", tr_date(lot.get("production_date"))),
                         ("Son tüketim", tr_date(lot.get("best_before_date")))):
        line = QHBoxLayout()
        line.setSpacing(th.px(8))
        line.addWidget(label(th, title, th.small, color=t.MUTED, wrap=False))
        line.addStretch()
        line.addWidget(label(th, value, th.small, bold=True, wrap=False))
        dates.addLayout(line)
    missing = p.get("missing_evidence", [])
    status = (chip(th, f"{len(missing)} belge eksik", t.WARN, t.WARN_SOFT, size=th.caption) if missing
              else chip(th, f"{len(p['evidence'])} belgeyle kayıtlı", t.OK, t.OK_SOFT, size=th.caption))
    status_row = QHBoxLayout()
    status_row.setSpacing(th.px(6))
    status_row.addStretch()
    status_row.addWidget(status)
    if product.get("shelf_demo") or product.get("halal_certificate_id"):
        halal = w.data.halal(product)
        fg, bg = TONE.get(halal["tone"], (t.MUTED, "#ECE8DF"))
        short = {"valid": "Helal ✓", "expiring": "Helal · bitiyor", "expired": "Helal · süresi dolmuş",
                 "out_of_scope": "Helal · kapsam dışı", "none": "Helal belgesi yok"}[halal["status"]]
        hb = button(th, short + "  ›", w.show_certificate, height=th.px(30))
        hb.setFont(font(th, th.caption, QFont.Weight.Bold))
        hb.setMinimumWidth(1)
        hb.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        hb.setStyleSheet(f"QPushButton{{background:{bg}; color:{fg}; border:none; border-radius:{th.px(10)}px;"
                         f" padding:0 {th.px(10)}px;}} QPushButton:pressed{{background:{t.LINE};}}")
        status_row.addWidget(hb)
    dates.addLayout(status_row)
    info.addLayout(dates)
    body.addWidget(info_w)

    graph_w, graph = card(th, padding=10, spacing=4)
    head = QHBoxLayout()
    head.addWidget(label(th, "Bu paketin yolculuğu", th.title, bold=True, wrap=False))
    head.addStretch()
    head.addWidget(label(th, "Ayrıntı için bir kutuya dokunun", th.caption, color=t.MUTED, wrap=False))
    graph.addLayout(head)
    graph.addWidget(LineageView(th, p["history"], p["edges"], w.show_node, w.show_node_list), 1)
    body.addWidget(graph_w, 1)

    actions = QHBoxLayout()
    actions.setSpacing(th.px(10))
    for qtype, text in QUESTIONS.items():
        actions.addWidget(button(th, text, lambda q=qtype: w.show_question(q), kind="secondary"))
    actions.addWidget(button(th, "Etiket ve lab", w.show_label, kind="primary"))
    for i in range(actions.count()):
        b = actions.itemAt(i).widget()
        b.setFont(font(th, th.px(15), QFont.Weight.DemiBold))
        b.setMinimumWidth(1)  # share the row equally instead of growing past the screen
    body.addLayout(actions)
    return root


# 4. Node detail --------------------------------------------------------------------------------
def node_screen(w: "KioskWindow", node_id: str) -> QWidget:
    th, p = w.th, w.passport
    order = journey_order(p["history"], p["edges"])
    node = next(n for n in p["history"] if n["id"] == node_id)
    kind = node.get("type", "")
    index = order.index(node_id)
    root, body = page(th, top_bar(th, back_button(th, "← Yolculuğa dön", w.show_product),
                                  f"Adım {index + 1} / {len(order)} · {TYPE_TITLES.get(kind, 'Adım')}"))
    row = QHBoxLayout()
    row.setSpacing(th.px(12))
    color = t.NODE_COLORS.get(kind, t.MUTED)

    info_w, info = card(th, padding=18, spacing=8)
    title, org = split_label(node.get("label", node_id))
    info.addWidget(label(th, TYPE_TITLES.get(kind, "Adım").upper(), th.small, color=color, bold=True))
    info.addWidget(label(th, title, th.px(26), bold=True))
    if org:
        info.addWidget(label(th, org, th.body, color=t.MUTED))
    info.addWidget(label(th, TYPE_EXPLAINERS.get(kind, ""), th.body))
    info.addSpacing(th.px(6))
    shown = 0
    for key, caption, fmt in NODE_FACTS:
        if key not in node or node[key] in (None, "") or shown >= 4:
            continue
        value = node[key]
        if key == "quantity":
            value = f"{value} {node.get('unit', '')}".strip()
        elif fmt is not None:
            value = fmt(value)
        line = QHBoxLayout()
        line.addWidget(label(th, caption, th.small, color=t.MUTED, wrap=False))
        line.addStretch()
        line.addWidget(label(th, str(value), th.small, bold=True, wrap=False))
        info.addLayout(line)
        shown += 1
    if kind == "ingredient_lot" and node.get("origin_status") == "undocumented":
        info.addWidget(chip(th, "Kaynağı (tarla) kayıtlı değil", t.WARN, t.WARN_SOFT))
    info.addStretch()
    row.addWidget(info_w, 3)

    docs_w, docs = card(th, padding=16, spacing=8)
    docs.addWidget(label(th, "Bu adımın kaynak belgesi", th.title, bold=True))
    touching = [e for e in p["edges"] if e["to"] == node_id] or [e for e in p["edges"] if e["from"] == node_id]
    seen: list[str] = []
    for edge in touching:
        if edge["source_id"] not in seen:
            seen.append(edge["source_id"])
    if not seen:
        docs.addWidget(label(th, "Bu adım için belge bağlantısı yok.", th.body, color=t.MUTED))
    for evidence_id in seen[:3]:
        doc = w.data.evidence(evidence_id)
        status = w.data.integrity(evidence_id) if doc else "missing"
        tone = {"matches_manifest": ("Kayıt değişmemiş", "ok"), "mismatch": ("Kayıt değiştirilmiş!", "alert"),
                "missing": ("Belge bulunamadı", "warn")}[status]
        docs.addWidget(chip(th, tone[0], *TONE[tone[1]], size=th.caption))
        title_text = doc.get("title", evidence_id) if doc else evidence_id
        b = button(th, title_text, lambda e=evidence_id: w.show_document(e), kind="secondary", height=th.px(58))
        b.setFont(font(th, th.small, QFont.Weight.DemiBold))
        b.setEnabled(doc is not None)
        b.setStyleSheet(b.styleSheet() + "QPushButton{text-align:left;}")
        docs.addWidget(b)
    if len(seen) > 3:
        docs.addWidget(label(th, f"+{len(seen) - 3} belge daha", th.small, color=t.MUTED))
    docs.addStretch()
    row.addWidget(docs_w, 2)
    body.addLayout(row, 1)

    nav = QHBoxLayout()
    nav.setSpacing(th.px(10))
    prev = button(th, "‹ Önceki adım", lambda: w.show_node(order[index - 1]), kind="secondary")
    nxt = button(th, "Sonraki adım ›", lambda: w.show_node(order[index + 1]), kind="primary")
    prev.setEnabled(index > 0)
    nxt.setEnabled(index < len(order) - 1)
    nav.addWidget(prev)
    nav.addWidget(nxt)
    body.addLayout(nav)
    return root


# 5. Document (paged) ---------------------------------------------------------------------------
def document_screen(w: "KioskWindow", evidence_id: str, page_index: int = 0) -> QWidget:
    th = w.th
    doc = w.data.evidence(evidence_id) or {"title": evidence_id, "body": "Belge bulunamadı."}
    root, body = page(th, top_bar(th, back_button(th, "← Geri", w.back), "Kaynak belge"))
    pages = paginate(doc.get("body", ""), 640)
    page_index = max(0, min(page_index, len(pages) - 1))
    box_w, box = card(th, padding=20, spacing=10)
    head = QHBoxLayout()
    head.addWidget(label(th, doc.get("title", evidence_id), th.title, bold=True), 1)
    status = w.data.integrity(evidence_id)
    tone = ("SHA-256 özeti eşleşiyor", "ok") if status == "matches_manifest" else ("Özet eşleşmiyor", "alert")
    head.addWidget(chip(th, tone[0], *TONE[tone[1]], size=th.caption), 0, Qt.AlignmentFlag.AlignTop)
    box.addLayout(head)
    text = label(th, pages[page_index], th.px(18))
    text.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    box.addWidget(text, 1)
    box.addWidget(label(th, "Sentetik belge. Gerçek bir kuruluşa ait değildir.", th.caption, color=t.MUTED))
    body.addWidget(box_w, 1)
    body.addWidget(pager(th, len(pages), page_index, lambda i: w.show_document(evidence_id, i, push=False)))
    return root


# 6. Question / answer --------------------------------------------------------------------------
def question_screen(w: "KioskWindow", qtype: str, page_index: int = 0) -> QWidget:
    th, p = w.th, w.passport
    answer = w.answer(qtype)
    root, body = page(th, top_bar(th, back_button(th, "← Ürüne dön", w.show_product), answer.title))
    row = QHBoxLayout()
    row.setSpacing(th.px(12))

    left_w, left = card(th, padding=18, spacing=10)
    left_w.setFixedWidth(th.px(330))
    origin = ("Kayıtlardan otomatik özet", t.MUTED, "#ECE8DF") if answer.origin == "template" \
        else ("Yapay zekâ kayıtlardan özetledi", t.BRAND_DARK, t.BRAND_SOFT)
    left.addWidget(chip(th, origin[0], origin[1], origin[2], size=th.caption))
    pages = paginate(answer.text, 260)
    page_index = max(0, min(page_index, len(pages) - 1))
    text = label(th, pages[page_index], th.px(19))
    text.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    left.addWidget(text, 1)
    left.addWidget(pager(th, len(pages), page_index, lambda i: w.show_question(qtype, i, push=False), noun=""))
    sources = button(th, f"Dayandığı {len(answer.sources)} belge", lambda: w.show_sources(answer.sources),
                     kind="quiet", height=th.px(48))
    sources.setEnabled(bool(answer.sources))
    left.addWidget(sources)
    row.addWidget(left_w)

    graph_w, graph = card(th, padding=12, spacing=4)
    graph.addWidget(label(th, "Cevabın dayandığı yol", th.title, bold=True))
    graph.addWidget(LineageView(th, p["history"], p["edges"], w.show_node, w.show_node_list,
                                highlight=answer.highlight, only_lit=True), 1)
    if answer.gaps:
        graph.addWidget(label(th, "Not: " + answer.gaps[0], th.caption, color=t.WARN))
    row.addWidget(graph_w, 1)
    body.addLayout(row, 1)
    return root


# 7. Paged list (folded graph nodes, answer sources) --------------------------------------------
def list_screen(w: "KioskWindow", title: str, items: list[tuple[str, str, Callable[[], None]]],
                page_index: int, go: Callable[[int], None]) -> QWidget:
    th = w.th
    root, body = page(th, top_bar(th, back_button(th, "← Geri", w.back), title))
    per_page = 6
    pages = max(1, (len(items) + per_page - 1) // per_page)
    page_index = max(0, min(page_index, pages - 1))
    grid = QGridLayout()
    grid.setSpacing(th.px(10))
    for i, (caption, text, action) in enumerate(items[page_index * per_page:(page_index + 1) * per_page]):
        tile = button(th, f"{caption}\n{text}" if caption else text, action, kind="secondary", height=th.px(84))
        tile.setFont(font(th, th.small, QFont.Weight.DemiBold))
        grid.addWidget(tile, i // 2, i % 2)
    body.addLayout(grid)
    body.addStretch()
    body.addWidget(pager(th, pages, page_index, go))
    return root


# 8. Label & lab --------------------------------------------------------------------------------
NUTRIENTS = [("energy_kcal", "Enerji", "kcal"), ("fat_g", "Yağ", "g"), ("saturated_fat_g", "Doymuş yağ", "g"),
             ("carbohydrate_g", "Karbonhidrat", "g"), ("sugars_g", "Şeker", "g"), ("fiber_g", "Lif", "g"),
             ("protein_g", "Protein", "g"), ("salt_g", "Tuz", "g")]


def label_screen(w: "KioskWindow", page_index: int = 0) -> QWidget:
    th, p = w.th, w.passport
    product = p["product"]
    root, body = page(th, top_bar(th, back_button(th, "← Ürüne dön", w.show_product), "Etiket ve laboratuvar"))
    row = QHBoxLayout()
    row.setSpacing(th.px(12))

    left_w, left = card(th, padding=16, spacing=8)
    left.addWidget(label(th, "Besin değerleri · 100 g", th.title, bold=True))
    grid = QGridLayout()
    grid.setSpacing(th.px(8))
    nutrition = product.get("nutrition_per_100g") or {}
    if not nutrition and product.get("carbs_per_100g") is not None:
        nutrition = {"carbohydrate_g": product["carbs_per_100g"]}
    for i, (key, name, unit) in enumerate(n for n in NUTRIENTS if n[0] in nutrition):
        tile_w, tile = card(th, color=t.PAPER, padding=8, spacing=0)
        tile.addWidget(label(th, name, th.caption, color=t.MUTED, bold=True))
        value = str(nutrition[key]).replace(".", ",")
        tile.addWidget(label(th, f"{value} {unit}", th.title, bold=True))
        grid.addWidget(tile_w, i // 4, i % 4)
    left.addLayout(grid)
    ingredients = ", ".join(product.get("ingredients", []))
    if ingredients:
        left.addSpacing(th.px(4))
        left.addWidget(label(th, "İçindekiler", th.body, bold=True))
        left.addWidget(label(th, paginate(ingredients, 230)[0], th.small))
    left.addStretch()
    left.addWidget(label(th, "Etiket beyanıdır; kişisel sağlık önerisi değildir.", th.caption, color=t.MUTED))
    row.addWidget(left_w, 1)

    lab_w, lab = card(th, padding=16, spacing=8)
    lab_w.setFixedWidth(th.px(300))
    lab.addWidget(label(th, "Laboratuvar sonuçları", th.title, bold=True))
    report = w.data.analyses(p["lot_id"])
    if report["status"] == "no_report":
        lab.addWidget(chip(th, "Rapor yok", t.WARN, t.WARN_SOFT))
        lab.addWidget(label(th, "Bu parti için laboratuvar raporu kayıtlı değil. Rapor olmaması ürünün "
                                "test edildiği ya da sorunsuz olduğu anlamına gelmez.", th.body))
        lab.addStretch()
    else:
        by_param: dict[str, dict] = {}
        for item in report["analyses"]:
            by_param.setdefault(item["parameter"], item)
        params = sorted(report["parameter_summary"].items())
        per_page = 4
        pages = max(1, (len(params) + per_page - 1) // per_page)
        page_index = max(0, min(page_index, pages - 1))
        for param, status in params[page_index * per_page:(page_index + 1) * per_page]:
            text, tone = ANALYSIS_STATUS.get(status, (status, "warn"))
            item = by_param.get(param, {})
            value = ""
            if status == "quantified" and item.get("value") is not None:
                value = f"{str(item['value']).replace('.', ',')} {item.get('unit', '')}"
            elif status == "not_detected" and item.get("loq") is not None:
                value = f"< {str(item['loq']).replace('.', ',')} {item.get('unit', '')}"
            line = QHBoxLayout()
            line.addWidget(label(th, param.capitalize(), th.body, bold=True, wrap=False))
            line.addStretch()
            line.addWidget(label(th, value, th.small, color=t.MUTED, wrap=False))
            line.addWidget(chip(th, text, *TONE[tone], size=th.caption))
            lab.addLayout(line)
        lab.addStretch()
        lab.addWidget(label(th, "Sonuçlar yasal sınırla karşılaştırılmadı.", th.caption, color=t.MUTED))
        lab.addWidget(pager(th, pages, page_index, lambda i: w.show_label(i, push=False), noun=""))
    row.addWidget(lab_w)
    body.addLayout(row, 1)
    return root


# 9. Halal certificate --------------------------------------------------------------------------
def certificate_screen(w: "KioskWindow") -> QWidget:
    th, p = w.th, w.passport
    product = p["product"]
    halal = w.data.halal(product)
    cert = halal["certificate"]
    root, body = page(th, top_bar(th, back_button(th, "← Ürüne dön", w.show_product), "Helal sertifikası"))
    row = QHBoxLayout()
    row.setSpacing(th.px(12))

    left_w, left = card(th, padding=18, spacing=8)
    left.addWidget(chip(th, halal["text"], *TONE[halal["tone"]]))
    if cert is None:
        left.addWidget(label(th, f"{product['name']} için kayıtlı bir helal uygunluk belgesi yok.", th.title, bold=True))
        left.addWidget(label(th, "Belge olmaması ürünün helal olmadığı anlamına gelmez; yalnız bu kayıtlarda "
                                 "doğrulanamadığını gösterir.", th.body, color=t.MUTED))
        left.addStretch()
        row.addWidget(left_w, 1)
        body.addLayout(row, 1)
        return root
    left.addWidget(label(th, cert["issuer_name"], th.title, bold=True))
    rows = [("Belge no", cert["certificate_no"]),
            ("Kapsam", "Ürün ve tesis" if cert["scope"] == "product" else "Yalnız tesis (ürün listede yok)"),
            ("Tesis", cert["facility_label"].split("·")[-1].strip()),
            ("Düzenlenme", tr_date(cert["issued_on"])),
            ("Geçerlilik bitişi", tr_date(cert["valid_until"])
             + ("" if halal["days_left"] is None or halal["days_left"] < 0 else f"  ({halal['days_left']} gün kaldı)")),
            ("Son denetim", f"{tr_date(cert['last_audit_on'])} · {cert['last_audit_result']}")]
    for caption, value in rows:
        line = QHBoxLayout()
        line.addWidget(label(th, caption, th.small, color=t.MUTED, wrap=False))
        line.addStretch()
        line.addWidget(label(th, value, th.small, bold=True, wrap=False))
        left.addLayout(line)
    left.addStretch()
    left.addWidget(label(th, "Sentetik belge; gerçek bir belgelendirme kuruluşuna ait değildir.", th.caption, color=t.MUTED))
    row.addWidget(left_w, 3)

    right_w, right = card(th, padding=16, spacing=8)
    right.addWidget(label(th, "Kritik kontrol noktaları", th.title, bold=True))
    points = cert.get("critical_points") or []
    if not points:
        right.addWidget(label(th, "Belgede ayrıca belirtilmiş kontrol noktası yok.", th.body, color=t.MUTED))
    for point in points[:4]:
        right.addWidget(label(th, "• " + point, th.small))
    right.addStretch()
    doc = button(th, "Belgenin tamamını oku", lambda: w.show_document(cert["evidence_id"]), kind="quiet",
                 height=th.px(48))
    right.addWidget(doc)
    row.addWidget(right_w, 2)
    body.addLayout(row, 1)
    return root
