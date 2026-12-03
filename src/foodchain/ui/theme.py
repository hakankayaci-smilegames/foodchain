"""Visual tokens for the kiosk. Everything is designed on an 800x480 canvas (7" touch display)
and multiplied by ``Theme.scale`` so a 1024x600 or 1280x720 screen keeps the same layout."""

from __future__ import annotations

from dataclasses import dataclass

BASE_W, BASE_H = 800, 480

PAPER = "#F4F2EC"
SURFACE = "#FFFFFF"
INK = "#15202B"
MUTED = "#5C6773"
LINE = "#E3DFD6"
BRAND = "#1E6B4F"
BRAND_DARK = "#123F2F"
BRAND_SOFT = "#E3F0EA"
ALERT = "#B42318"
ALERT_SOFT = "#FDE9E7"
WARN = "#9A4A00"
WARN_SOFT = "#FDF0DC"
OK = "#11734A"
OK_SOFT = "#E4F4EA"

# One hue per stage family so the graph reads as source → ingredient → factory → package → shop.
NODE_COLORS = {
    "farm": "#4F7F2E",
    "ingredient_lot": "#9A6A12",
    "facility": "#2F5BA8",
    "production_line": "#2F5BA8",
    "production": "#2F5BA8",
    "finished_lot": BRAND_DARK,
    "transport": "#0E7470",
    "market": "#0E7470",
}

FONT_PREFERENCE = ("Inter", "Noto Sans", "DejaVu Sans")


@dataclass(frozen=True)
class Theme:
    scale: float
    family: str

    def px(self, value: float) -> int:
        return max(1, round(value * self.scale))

    # Type ramp (base px). Body never goes below 16 base px: the kiosk is read at arm's length.
    @property
    def display(self) -> int:
        return self.px(30)

    @property
    def title(self) -> int:
        return self.px(22)

    @property
    def body(self) -> int:
        return self.px(17)

    @property
    def small(self) -> int:
        return self.px(14)

    @property
    def caption(self) -> int:
        return self.px(12)

    @property
    def touch(self) -> int:
        """Minimum touch target height."""
        return self.px(52)


def make_theme(width: int, height: int, families: list[str]) -> Theme:
    family = next((f for f in FONT_PREFERENCE if f in families), "Sans Serif")
    return Theme(scale=min(width / BASE_W, height / BASE_H), family=family)
