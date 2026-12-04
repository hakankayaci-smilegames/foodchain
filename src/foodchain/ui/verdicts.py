"""Analysis-first kiosk screens: product overview, profile verdict card, evidence index, journey."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from foodchain.analysis import PROFILES
from foodchain.ui import theme as t
from foodchain.ui.data import ALLERGEN_TEXT, QUESTIONS, llm_evidence, tr_date
from foodchain.ui.layout import paginate
from foodchain.ui.lineage import LineageView
from foodchain.ui.screens import TONE, page, pager
from foodchain.ui.star import StarView, star_links, star_nodes
from foodchain.ui.widgets import back_button, button, card, chip, font, label, top_bar

if TYPE_CHECKING:
    from foodchain.analysis import Evidence, Verdict
    from foodchain.ui.main import KioskWindow

# verdict level -> (short tile text, fg, soft bg)
LEVEL_STYLE = {
    "contains": ("İçerir", t.ALERT, t.ALERT_SOFT),
    "possible": ("Bulaşma ihtimali", t.WARN, t.WARN_SOFT),
    "unverified": ("Doğrulanamadı", "#8A6100", "#FFF6D6"),
    "no_finding": ("Kayıtlarda bulgu yok", t.MUTED, "#ECE8DF"),
    "certified": ("Belgeli", t.OK, t.OK_SOFT),
    "info": ("Bilgi", "#2F5BA8", "#E6EEFB"),
}
STATUS_STYLE = {  # evidence row status -> (glyph, colour)
    "alert": ("x", t.ALERT), "warn": ("!", t.WARN), "missing": ("?", "#8A6100"),
    "ok": ("v", t.OK), "info": ("i", "#2F5BA8"),
}
PROFILE_ORDER = ("gluten", "milk", "nuts", "peanut", "egg", "halal", "diabetes", "overview")
TILE_TITLES = {"nuts": "Fındık / kabuklu", "diabetes": "Diyabet", "milk": "Süt alerjisi"}


def _name(allergen: str) -> str:
    return ALLERGEN_TEXT.get(allergen, allergen[:1].upper() + allergen[1:])


# ---------------------------------------------------------------------------------------------
# small painted widgets

class ScoreRing(QWidget):
    def __init__(self, th, score: int, diameter: int, *, caption: bool = True):
        super().__init__()
        self.th, self.score, self.caption = th, score, caption
        self.setFixedSize(diameter, diameter)

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.th.px(7) if self.width() > self.th.px(90) else self.th.px(5)
        rect = QRectF(w / 2, w / 2, self.width() - w, self.height() - w)
        p.setPen(QPen(QColor("#E3DFD6"), w))
        p.drawEllipse(rect)
        color = QColor(t.OK if self.score >= 80 else t.WARN if self.score >= 55 else t.ALERT)
        pen = QPen(color, w)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawArc(rect, 90 * 16, -int(360 * 16 * self.score / 100))
        p.setPen(QColor(t.INK))
        big = font(self.th, int(self.height() * 0.34), QFont.Weight.Bold)
        p.setFont(big)
        if self.caption:
            p.drawText(QRectF(0, 0, self.width(), self.height() * 0.68), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
                       str(self.score))
            p.setFont(font(self.th, max(8, int(self.height() * 0.12))))
            p.setPen(QColor(t.MUTED))
            p.drawText(QRectF(0, self.height() * 0.66, self.width(), self.height() * 0.2),
                       Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, "/ 100")
        else:
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, str(self.score))
        p.end()


class StatusGlyph(QWidget):
    def __init__(self, th, status: str, size: int):
        super().__init__()
        self.th, self.status = th, status
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, _event) -> None:  # noqa: N802
        glyph, color = STATUS_STYLE.get(self.status, ("i", t.MUTED))
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawEllipse(QRectF(0, 0, self.width(), self.height()))
        pen = QPen(QColor("#FFFFFF"), max(2, self.width() // 9))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        s = self.width()
        if glyph == "v":
            p.drawPolyline([QPointF(s * .28, s * .52), QPointF(s * .44, s * .68), QPointF(s * .72, s * .36)])
        elif glyph == "x":
            p.drawLine(QPointF(s * .32, s * .32), QPointF(s * .68, s * .68))
            p.drawLine(QPointF(s * .68, s * .32), QPointF(s * .32, s * .68))
        else:
            p.setFont(font(self.th, int(s * 0.62), QFont.Weight.Black))
            p.drawText(QRectF(0, 0, s, s), Qt.AlignmentFlag.AlignCenter, glyph)
        p.end()


def _tile(th, title: str, status: str, fg: str, bg: str, on_click, selected: bool = False) -> QPushButton:
    """Profile tile: name plus its verdict in colour. A QPushButton so the crawler and touch see it."""
    b = QPushButton()
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    b.setMinimumHeight(th.px(33))
    b.setMinimumWidth(1)
    b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    edge = fg if selected else t.LINE
    b.setStyleSheet(f"QPushButton{{background:{bg if selected else t.SURFACE}; border:{th.px(2)}px solid {edge};"
                    f" border-left:{th.px(6)}px solid {fg}; border-radius:{th.px(12)}px;}}"
                    f"QPushButton:pressed{{background:{bg};}}")
    lay = QVBoxLayout(b)
    lay.setContentsMargins(th.px(10), th.px(4), th.px(6), th.px(4))
    lay.setSpacing(0)
    for text, size, color, bold in ((title, th.px(14), t.INK, True), (status, th.caption, fg, True)):
        lab = label(th, text, size, color=color, bold=bold, wrap=False)
        lab.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        lay.addWidget(lab)
    b.setText("")
    b.setAccessibleName(title)
    b.clicked.connect(lambda _c=False: on_click())
    b.setProperty("crawl_name", title)
    return b


# ---------------------------------------------------------------------------------------------
# product overview

def product_screen(w: "KioskWindow") -> QWidget:
    th, p = w.th, w.passport
    product = p["product"]
    lot = next(n for n in p["history"] if n["id"] == p["lot_id"])
    root, body = page(th, top_bar(th, back_button(th, "← Yeni ürün", w.show_scan), product.get("name", "Ürün")))

    info_w, info_box = card(th, padding=6, spacing=0)
    info = QHBoxLayout()
    info.setSpacing(th.px(14))
    info_box.addLayout(info)
    who = QVBoxLayout()
    who.setSpacing(th.px(2))
    brand = " · ".join(x for x in [product.get("brand_name"),
                                   f"{product.get('net_weight_g')} g" if product.get("net_weight_g") else None] if x)
    who.addWidget(label(th, brand.upper(), th.caption, color=t.MUTED, bold=True, wrap=False))
    who.addWidget(label(th, product.get("product_description") or product.get("name", ""), th.px(19), bold=True))
    info.addLayout(who, 1)
    dates = QVBoxLayout()
    dates.setSpacing(th.px(2))
    for title, value in (("Üretim", tr_date(lot.get("production_date"))), ("Son tüketim", tr_date(lot.get("best_before_date")))):
        line = QHBoxLayout()
        line.setSpacing(th.px(8))
        line.addWidget(label(th, title, th.small, color=t.MUTED, wrap=False))
        line.addStretch()
        line.addWidget(label(th, value, th.small, bold=True, wrap=False))
        dates.addLayout(line)
    halal = w.halal()
    fg, bg = TONE.get(halal["tone"], (t.MUTED, "#ECE8DF"))
    short = {"valid": "Helal belgeli", "expiring": "Helal · bitiyor", "expired": "Helal · süresi dolmuş",
             "out_of_scope": "Helal · kapsam dışı", "none": "Helal belgesi yok"}[halal["status"]]
    hb = button(th, short + "  ›", w.show_certificate, height=th.px(26))
    hb.setFont(font(th, th.caption, QFont.Weight.Bold))
    hb.setMinimumWidth(1)
    hb.setStyleSheet(f"QPushButton{{background:{bg}; color:{fg}; border:none; border-radius:{th.px(10)}px;"
                     f" padding:0 {th.px(10)}px;}} QPushButton:pressed{{background:{t.LINE};}}")
    dates.addWidget(hb)
    info.addLayout(dates)
    index = w.index()
    ring_btn = QPushButton()
    ring_btn.setFlat(True)
    ring_btn.setCursor(Qt.CursorShape.PointingHandCursor)
    ring_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    ring_btn.setStyleSheet("QPushButton{border:none; background:transparent;}")
    ring_lay = QVBoxLayout(ring_btn)
    ring_lay.setContentsMargins(0, 0, 0, 0)
    ring_lay.setSpacing(0)
    ring = ScoreRing(th, index["score"], th.px(46))
    ring.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    ring_lay.addWidget(ring, 0, Qt.AlignmentFlag.AlignHCenter)
    cap = label(th, "Kanıt", th.caption, color=t.MUTED, bold=True, wrap=False, align=Qt.AlignmentFlag.AlignCenter)
    cap.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    ring_lay.addWidget(cap)
    ring_btn.setFixedSize(th.px(62), th.px(64))
    ring_btn.clicked.connect(lambda _c=False: w.show_index())
    ring_btn.setProperty("crawl_name", "Kanıt endeksi")
    info.addWidget(ring_btn)
    body.addWidget(info_w)

    row = QHBoxLayout()
    row.setSpacing(th.px(10))
    lot_id = p["lot_id"]
    profile = w.selected_profile
    shown, more = star_nodes(lot_id, profile, w.llm_answer(profile) if profile else None)
    star = StarView(th, product.get("name", ""), f"Parti {lot_id}", shown, more, w.open_star_node, w.open_star_more,
                    star_links(lot_id, shown))
    star.setProperty("crawl_name", "Yıldız graf")
    row.addWidget(star, 3)

    side = QVBoxLayout()
    side.setSpacing(th.px(6))
    # allergen banner: what the records say, strongest first
    groups = w.overview()
    banner_w, banner = card(th, padding=8, spacing=4)
    rows = [("İÇERİR", groups["contains"], t.ALERT, t.ALERT_SOFT),
            ("BULAŞMA İHT.", groups["possible"], t.WARN, t.WARN_SOFT),
            ("DOĞRULANAMADI", groups["unverified"], "#8A6100", "#FFF6D6")]
    shown_rows = 0
    for caption, items, fg, bg in rows:
        if not items:
            continue
        line = QHBoxLayout()
        line.setSpacing(th.px(4))
        cap_l = label(th, caption, th.px(11), color=fg, bold=True, wrap=False)
        cap_l.setFixedWidth(th.px(96))
        line.addWidget(cap_l)
        for item in items[:3]:
            line.addWidget(chip(th, _name(item), fg, bg, size=th.px(12)))
        line.addStretch()
        banner.addLayout(line)
        shown_rows += 1
    if not shown_rows:
        banner.addWidget(label(th, "Kayıtlarda alerjen bulgusu yok; bu, içermediğinin kanıtı değildir.",
                               th.px(12), color=t.MUTED))
    side.addWidget(banner_w)
    side.addWidget(label(th, "Size göre kontrol edin · tıbbi tavsiye değildir", th.px(12), color=t.MUTED, wrap=False))
    grid = QGridLayout()
    grid.setSpacing(th.px(5))
    verdicts = w.verdicts()
    for i, prof in enumerate(PROFILE_ORDER):
        verdict = verdicts[prof]
        text, fg, bg = LEVEL_STYLE[verdict.level]
        text = {"no_finding": "Bulgu yok", "possible": "Bulaşma ihtimali"}.get(verdict.level, text)
        if prof == "diabetes":
            text = verdict.headline.replace("Porsiyonda ", "").replace(" karbonhidrat", " karb.")
        if prof == "overview":
            text = "Tüm bulgular"
        tile = _tile(th, TILE_TITLES.get(prof, PROFILES[prof][0]), text, fg, bg, lambda pr=prof: w.show_verdict(pr),
                     selected=prof == profile)
        grid.addWidget(tile, i // 2, i % 2)
    grid.addWidget(_tile(th, "Yolculuğu gör", "Tarladan rafa", t.BRAND, t.BRAND_SOFT, w.show_journey), 4, 0)
    grid.addWidget(_tile(th, "Etiket ve lab", "Besin · analiz", t.BRAND, t.BRAND_SOFT, w.show_label), 4, 1)
    side.addLayout(grid, 1)
    side_w = QWidget()
    side_w.setLayout(side)
    side_w.setFixedWidth(th.px(300))
    row.addWidget(side_w)
    body.addLayout(row, 1)
    return root


# ---------------------------------------------------------------------------------------------
# verdict card

def _evidence_row(th, item: "Evidence", on_open) -> QPushButton:
    b = QPushButton()
    b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    b.setMinimumWidth(1)
    b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    b.setMinimumHeight(th.px(50))
    tappable = on_open is not None
    b.setStyleSheet(f"QPushButton{{background:{t.PAPER}; border:none; border-radius:{th.px(10)}px; text-align:left;}}"
                    + (f"QPushButton:pressed{{background:{t.LINE};}}" if tappable else ""))
    row = QHBoxLayout(b)
    row.setContentsMargins(th.px(8), th.px(4), th.px(8), th.px(4))
    row.setSpacing(th.px(8))
    row.addWidget(StatusGlyph(th, item.status, th.px(22)), 0, Qt.AlignmentFlag.AlignVCenter)
    text = QVBoxLayout()
    text.setSpacing(0)
    for value, size, color, bold in ((item.title, th.px(14), t.INK, True), (item.detail, th.caption, t.MUTED, False)):
        if not value:
            continue
        lab = label(th, value, size, color=color, bold=bold, wrap=False)
        lab.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        lab.setMinimumWidth(1)
        lab.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        text.addWidget(lab)
    row.addLayout(text, 1)
    if tappable:
        arrow = label(th, "›", th.title, color=t.MUTED, bold=True, wrap=False)
        arrow.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(arrow)
        b.clicked.connect(lambda _c=False: on_open())
        b.setCursor(Qt.CursorShape.PointingHandCursor)
    else:
        b.setEnabled(True)
        b.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    b.setProperty("crawl_name", item.title)
    return b


def verdict_screen(w: "KioskWindow", profile: str, text_page: int = 0, ev_page: int = 0) -> QWidget:
    th = w.th
    verdict: Verdict = w.verdicts()[profile]
    root, body = page(th, top_bar(th, back_button(th, "← Ürüne dön", w.show_product), verdict.profile_label))
    row = QHBoxLayout()
    row.setSpacing(th.px(12))

    left_w, left = card(th, padding=16, spacing=8)
    left_w.setFixedWidth(th.px(330))
    level_text, fg, bg = LEVEL_STYLE[verdict.level]
    left.addWidget(chip(th, level_text, fg, bg, size=th.caption))
    llm = w.llm_answer(profile)
    headline = (llm or {}).get("headline") or verdict.headline
    left.addWidget(label(th, headline, th.px(24), color=fg if verdict.level != "no_finding" else t.INK, bold=True))
    body_text = " ".join(s["text"] for s in llm["sentences"]) if llm else verdict.text
    pages = paginate(body_text, 330)
    text_page = max(0, min(text_page, len(pages) - 1))
    text = label(th, pages[text_page], th.px(16))
    text.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    left.addWidget(text, 1)
    left.addWidget(pager(th, len(pages), text_page, lambda i: w.show_verdict(profile, i, ev_page, push=False), compact=True))
    origin = ("GraphRAG değerlendirmesi · kayıtlardan yapay zekâ ile çıkarıldı; kural motoruyla denetlendi" if llm
              else "Kayıtlardan otomatik değerlendirme")
    left.addWidget(label(th, origin + " · Kişisel tıbbi tavsiye değildir.", th.caption, color=t.MUTED))
    row.addWidget(left_w)

    right_w, right = card(th, padding=12, spacing=6)
    head = QHBoxLayout()
    head.addWidget(label(th, "Dayandığı kanıtlar", th.body, bold=True, wrap=False))
    head.addStretch()
    gb = button(th, "Grafta göster", lambda: w.show_graph(profile), kind="quiet", height=th.px(34))
    gb.setFont(font(th, th.caption, QFont.Weight.Bold))
    gb.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    head.addWidget(gb)
    if verdict.highlight - {w.passport["lot_id"]}:
        jb = button(th, "Yolda", lambda: w.show_journey(verdict.highlight), kind="quiet", height=th.px(34))
        jb.setFont(font(th, th.caption, QFont.Weight.Bold))
        jb.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        head.addWidget(jb)
    right.addLayout(head)
    evidence = (llm_evidence(llm) if llm and llm.get("fact_meta") else []) or verdict.evidence
    per_page = 5
    ev_pages = max(1, (len(evidence) + per_page - 1) // per_page)
    ev_page = max(0, min(ev_page, ev_pages - 1))
    for item in evidence[ev_page * per_page:(ev_page + 1) * per_page]:
        opener = (lambda e=item.evidence_id: w.show_document(e)) if item.evidence_id else None
        right.addWidget(_evidence_row(th, item, opener))
    right.addStretch()
    right.addWidget(pager(th, ev_pages, ev_page, lambda i: w.show_verdict(profile, text_page, i, push=False), compact=True))
    row.addWidget(right_w, 1)
    body.addLayout(row, 1)
    return root


# ---------------------------------------------------------------------------------------------
# evidence index

def index_screen(w: "KioskWindow") -> QWidget:
    th = w.th
    index = w.index()
    root, body = page(th, top_bar(th, back_button(th, "← Ürüne dön", w.show_product), "Dijital Kanıt Yeterlilik Endeksi"))
    row = QHBoxLayout()
    row.setSpacing(th.px(12))
    left_w, left = card(th, padding=16, spacing=8)
    left_w.setFixedWidth(th.px(250))
    left.addWidget(ScoreRing(th, index["score"], th.px(130)), 0, Qt.AlignmentFlag.AlignHCenter)
    left.addWidget(label(th, index["label"], th.title, bold=True, align=Qt.AlignmentFlag.AlignCenter))
    left.addStretch()
    left.addWidget(label(th, "Kayıtların ne kadar eksiksiz olduğunu gösterir; ürünün güvenli olduğu anlamına gelmez.",
                         th.caption, color=t.MUTED))
    row.addWidget(left_w)
    right_w, right = card(th, padding=12, spacing=3)
    for n, part in enumerate(index["parts"]):
        if n:
            right.addSpacing(th.px(5))
        line = QHBoxLayout()
        line.addWidget(label(th, part["name"], th.body, bold=True, wrap=False))
        line.addStretch()
        line.addWidget(label(th, f"{part['points']} / {part['max']}", th.body, bold=True, wrap=False))
        right.addLayout(line)
        right.addWidget(_bar(th, part["points"] / part["max"] if part["max"] else 0))
        right.addWidget(label(th, part["note"], th.caption, color=t.MUTED, wrap=False))
    right.addStretch()
    row.addWidget(right_w, 1)
    body.addLayout(row, 1)
    return root


class _Bar(QWidget):
    def __init__(self, th, ratio: float):
        super().__init__()
        self.ratio = max(0.0, min(1.0, ratio))
        self.setFixedHeight(th.px(8))

    def paintEvent(self, _event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        r = self.height() / 2
        p.setBrush(QColor("#E3DFD6"))
        p.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), r, r)
        p.setBrush(QColor(t.OK if self.ratio >= 0.8 else t.WARN if self.ratio >= 0.5 else t.ALERT))
        p.drawRoundedRect(QRectF(0, 0, self.width() * self.ratio, self.height()), r, r)
        p.end()


def _bar(th, ratio: float) -> QWidget:
    return _Bar(th, ratio)


# ---------------------------------------------------------------------------------------------
# journey (moved off the product screen)

def journey_screen(w: "KioskWindow", highlight: set[str] | None = None) -> QWidget:
    th, p = w.th, w.passport
    root, body = page(th, top_bar(th, back_button(th, "← Ürüne dön", w.show_product), "Bu paketin yolculuğu"))
    graph_w, graph = card(th, padding=10, spacing=4)
    head = QHBoxLayout()
    head.addWidget(label(th, "Tarladan rafa", th.title, bold=True, wrap=False))
    head.addStretch()
    head.addWidget(label(th, "Ayrıntı için bir kutuya dokunun", th.caption, color=t.MUTED, wrap=False))
    graph.addLayout(head)
    graph.addWidget(LineageView(th, p["history"], p["edges"], w.show_node, w.show_node_list, highlight=highlight), 1)
    body.addWidget(graph_w, 1)
    actions = QHBoxLayout()
    actions.setSpacing(th.px(10))
    for qtype in ("ingredient_origin", "shared_facility"):
        b = button(th, QUESTIONS[qtype], lambda q=qtype: w.show_question(q), kind="secondary")
        b.setMinimumWidth(1)
        actions.addWidget(b)
    body.addLayout(actions)
    return root
