"""Small styled building blocks shared by the kiosk screens."""

from __future__ import annotations

from typing import Callable

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from foodchain.ui import theme as t
from foodchain.ui.theme import Theme


def font(th: Theme, size: int, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    f = QFont(th.family)
    f.setPixelSize(size)
    f.setWeight(weight)
    return f


def label(th: Theme, text: str, size: int, *, color: str = t.INK, bold: bool = False,
          wrap: bool = True, align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft) -> QLabel:
    lab = QLabel(text)
    lab.setFont(font(th, size, QFont.Weight.Bold if bold else QFont.Weight.Normal))
    lab.setStyleSheet(f"color:{color}; background:transparent;")
    lab.setWordWrap(wrap)
    lab.setAlignment(align | Qt.AlignmentFlag.AlignVCenter)
    return lab


def button(th: Theme, text: str, on_click: Callable[[], None], *, kind: str = "primary",
           height: int | None = None) -> QPushButton:
    """kind: primary (filled brand), secondary (outlined), ghost (text on dark bar), quiet (soft fill)."""
    styles = {
        "primary": (t.BRAND, "#FFFFFF", t.BRAND, t.BRAND_DARK),
        "secondary": (t.SURFACE, t.INK, t.LINE, "#ECE8DF"),
        "quiet": (t.BRAND_SOFT, t.BRAND_DARK, t.BRAND_SOFT, "#CFE5DA"),
        "ghost": ("transparent", "#FFFFFF", "rgba(255,255,255,0.35)", "rgba(255,255,255,0.15)"),
    }
    bg, fg, border, pressed = styles[kind]
    b = QPushButton(text)
    b.setFont(font(th, th.body, QFont.Weight.DemiBold))
    b.setMinimumHeight(height or th.touch)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    b.setStyleSheet(
        f"QPushButton{{background:{bg}; color:{fg}; border:{th.px(2)}px solid {border};"
        f" border-radius:{th.px(12)}px; padding:0 {th.px(14)}px;}}"
        f"QPushButton:pressed{{background:{pressed};}}"
        f"QPushButton:disabled{{color:{t.MUTED}; background:#ECE8DF; border-color:#ECE8DF;}}")
    # clicked(bool) would overwrite default args of callers' lambdas (lambda q=x: ...); drop it.
    b.clicked.connect(lambda _checked=False: on_click())
    return b


def chip(th: Theme, text: str, fg: str, bg: str, *, size: int | None = None) -> QLabel:
    c = QLabel(text)
    c.setFont(font(th, size or th.small, QFont.Weight.Bold))
    c.setStyleSheet(f"color:{fg}; background:{bg}; border-radius:{th.px(10)}px;"
                    f" padding:{th.px(5)}px {th.px(11)}px;")
    c.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    return c


def card(th: Theme, *, color: str = t.SURFACE, padding: int = 16, spacing: int = 8) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("card")
    frame.setStyleSheet(f"QFrame#card{{background:{color}; border:1px solid {t.LINE};"
                        f" border-radius:{th.px(16)}px;}}")
    lay = QVBoxLayout(frame)
    p = th.px(padding)
    lay.setContentsMargins(p, p, p, p)
    lay.setSpacing(th.px(spacing))
    return frame, lay


def top_bar(th: Theme, left: QWidget | None, title: str, right_text: str = "SENTETİK PROTOTİP") -> QWidget:
    bar = QWidget()
    bar.setStyleSheet(f"background:{t.BRAND_DARK};")
    bar.setFixedHeight(th.px(54))
    row = QHBoxLayout(bar)
    row.setContentsMargins(th.px(12), th.px(6), th.px(16), th.px(6))
    row.setSpacing(th.px(12))
    if left is not None:
        left.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        row.addWidget(left)
    row.addWidget(label(th, title, th.title, color="#FFFFFF", bold=True, wrap=False), 1)
    row.addWidget(label(th, right_text, th.caption, color="#BFD8CC", bold=True, wrap=False))
    return bar


def back_button(th: Theme, text: str, on_click: Callable[[], None]) -> QPushButton:
    b = button(th, text, on_click, kind="ghost", height=th.px(42))
    b.setFont(font(th, th.small, QFont.Weight.DemiBold))
    b.setMinimumWidth(th.px(150))
    return b


def clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        if item.widget() is not None:
            item.widget().deleteLater()
        elif item.layout() is not None:
            clear_layout(item.layout())
