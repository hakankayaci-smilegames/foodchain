"""QR carrier for local demo lot IDs."""

import argparse
from pathlib import Path

import cv2
import numpy as np
import qrcode

from foodchain.kiosk_core import normalize_qr_payload


def make_qr_image(payload: str) -> np.ndarray:
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=4)
    qr.add_data(payload)
    qr.make(fit=True)
    return cv2.cvtColor(np.array(qr.make_image(fill_color="black", back_color="white").convert("RGB")), cv2.COLOR_RGB2BGR)


try:  # zbar: on a Pi 3 it read a glare-heavy screen QR in ~0.1 s where OpenCV failed after ~0.5 s
    from pyzbar.pyzbar import ZBarSymbol
    from pyzbar.pyzbar import decode as _zbar_decode
except ImportError:  # pyzbar or the libzbar shared library is missing
    _zbar_decode = None


def decode_frame(frame: np.ndarray, detector: cv2.QRCodeDetector | None = None) -> str | None:
    """Return the normalised lot code in ``frame``; any non-demo QR content is ignored."""
    if _zbar_decode is not None:
        gray = frame if frame.ndim == 2 else cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        for symbol in _zbar_decode(gray, symbols=[ZBarSymbol.QRCODE]):
            code = normalize_qr_payload(symbol.data.decode("utf-8", "replace"))
            if code:
                return code
        return None
    text, _, _ = (detector or cv2.QRCodeDetector()).detectAndDecode(frame)
    return normalize_qr_payload(text) if text else None


class QRWorker:
    """Decodes the most recent camera frame off the GUI thread.

    On a Raspberry Pi 3 one decode takes ~0.3-0.5 s, so running it in the Tk loop froze the
    preview. The GUI hands over frames with ``submit`` (older unprocessed frames are dropped)
    and polls ``take_result``.
    """

    def __init__(self, max_width: int = 640):
        import threading

        self.max_width = max_width
        self._detector = cv2.QRCodeDetector()
        self._cond = threading.Condition()
        self._frame: np.ndarray | None = None
        self._result: str | None = None
        self._running = True
        self.last_decode_ms: float | None = None
        self._thread = threading.Thread(target=self._run, name="qr-decode", daemon=True)
        self._thread.start()

    def submit(self, frame: np.ndarray) -> None:
        with self._cond:
            self._frame = frame
            self._cond.notify()

    def take_result(self) -> str | None:
        with self._cond:
            result, self._result = self._result, None
            return result

    def clear(self) -> None:
        with self._cond:
            self._frame = None
            self._result = None

    def stop(self) -> None:
        with self._cond:
            self._running = False
            self._cond.notify()
        self._thread.join(timeout=2)

    def _run(self) -> None:
        import time

        while True:
            with self._cond:
                while self._running and self._frame is None:
                    self._cond.wait()
                if not self._running:
                    return
                frame, self._frame = self._frame, None
            if frame.shape[1] > self.max_width:
                scale = self.max_width / frame.shape[1]
                frame = cv2.resize(frame, (self.max_width, int(frame.shape[0] * scale)))
            started = time.perf_counter()
            code = decode_frame(frame, self._detector)
            self.last_decode_ms = (time.perf_counter() - started) * 1000
            if code:
                with self._cond:
                    self._result = code


def _font(size: int, bold: bool = False):
    """A TrueType font with Turkish glyphs; Pillow's bitmap default lacks ş/ğ/ı."""
    import subprocess

    from PIL import ImageFont

    family = "Noto Sans:bold" if bold else "Noto Sans"
    for query in (family, "DejaVu Sans:bold" if bold else "DejaVu Sans"):
        try:
            path = subprocess.run(["fc-match", "-f", "%{file}", query], capture_output=True, text=True,
                                  check=True).stdout.strip()
            return ImageFont.truetype(path, size)
        except (OSError, subprocess.CalledProcessError, FileNotFoundError):
            continue
    return ImageFont.load_default(size)


def _fit(draw, text: str, font, width: int) -> str:
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + "…", font=font) > width:
        text = text[:-1]
    return text.rstrip() + "…"


def make_sheet(cards: list[tuple[str, str, str]], output: Path, cols: int = 4, rows: int = 4, dpi: int = 300) -> list[Path]:
    """Lay out (code, title, subtitle) cards on A4 pages with dashed cut lines. Returns written files
    (a multi-page PDF plus one PNG per page)."""
    from PIL import Image, ImageDraw

    width, height = round(210 / 25.4 * dpi), round(297 / 25.4 * dpi)
    margin, header = round(10 / 25.4 * dpi), round(14 / 25.4 * dpi)
    cell_w = (width - 2 * margin) // cols
    cell_h = (height - 2 * margin - header) // rows
    title_font, sub_font, code_font = _font(round(cell_w * 0.07), True), _font(round(cell_w * 0.056)), _font(round(cell_w * 0.055), True)
    head_font, note_font = _font(round(dpi * 0.2), True), _font(round(dpi * 0.11))
    pages = []
    per_page = cols * rows
    for start in range(0, len(cards), per_page):
        page = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(page)
        draw.text((margin, margin), "Gıda Atlası · Raf QR kartları", font=head_font, fill="#123F2F")
        draw.text((width - margin, margin + round(dpi * 0.05)), "Sentetik prototip · ürün kayıtları hayalîdir",
                  font=note_font, fill="#5C6773", anchor="ra")
        top = margin + header
        for i, (code, title, subtitle) in enumerate(cards[start:start + per_page]):
            col, row = i % cols, i // cols
            x0, y0 = margin + col * cell_w, top + row * cell_h
            qr_size = round(min(cell_w * 0.82, cell_h * 0.68))
            qr = Image.fromarray(cv2.cvtColor(make_qr_image(code), cv2.COLOR_BGR2RGB)).resize(
                (qr_size, qr_size), Image.Resampling.NEAREST)
            page.paste(qr, (x0 + (cell_w - qr_size) // 2, y0 + round(cell_h * 0.04)))
            ty = y0 + round(cell_h * 0.04) + qr_size + round(cell_h * 0.015)
            inner = cell_w - round(cell_w * 0.1)
            draw.text((x0 + cell_w // 2, ty), _fit(draw, title, title_font, inner), font=title_font, fill="#15202B", anchor="ma")
            ty += round(title_font.size * 1.25)
            draw.text((x0 + cell_w // 2, ty), _fit(draw, subtitle, sub_font, inner), font=sub_font, fill="#5C6773", anchor="ma")
            ty += round(sub_font.size * 1.3)
            draw.text((x0 + cell_w // 2, ty), code, font=code_font, fill="#1E6B4F", anchor="ma")
        dash = round(dpi * 0.04)
        for c in range(cols + 1):  # dashed cut lines
            x = margin + c * cell_w
            for y in range(top, top + rows * cell_h, dash * 2):
                draw.line([(x, y), (x, min(y + dash, top + rows * cell_h))], fill="#B9B4AA", width=2)
        for r in range(rows + 1):
            y = top + r * cell_h
            for x in range(margin, margin + cols * cell_w, dash * 2):
                draw.line([(x, y), (min(x + dash, margin + cols * cell_w), y)], fill="#B9B4AA", width=2)
        pages.append(page)
    output.parent.mkdir(parents=True, exist_ok=True)
    pdf = output.with_suffix(".pdf")
    pages[0].save(pdf, "PDF", resolution=dpi, save_all=True, append_images=pages[1:])
    written = [pdf]
    for n, page in enumerate(pages, start=1):
        png = output.with_name(f"{output.stem}-{n}.png") if len(pages) > 1 else output.with_suffix(".png")
        page.save(png, dpi=(dpi, dpi))
        written.append(png)
    return written


def shelf_cards() -> list[tuple[str, str, str]]:
    """One card per shelf product: the earliest lot of every product marked ``shelf_demo``."""
    from foodchain.app import all_records, first_lot_codes

    codes = first_lot_codes()
    products = [p for p in all_records("products") if p.get("shelf_demo")] or all_records("products")
    order = {"BIS": 0, "KRM": 1, "KRK": 2, "GOF": 3, "CIK": 4, "CPS": 5, "SUT": 6, "AYR": 7, "YOG": 8, "PNR": 9}
    products.sort(key=lambda p: (order.get(p["id"][:3], 99), p["id"]))
    return [(codes[p["id"]], p["name"], p.get("product_description", "")) for p in products if p["id"] in codes]


def main() -> None:
    parser = argparse.ArgumentParser(description="Sentetik parti QR kartları üretir")
    parser.add_argument("--output", type=Path, default=Path("demo_qr"))
    parser.add_argument("--sheet", type=Path, default=None,
                        help="Raf ürünleri için A4 QR sayfası (PDF + PNG), örn. demo_qr/raf-a4")
    args = parser.parse_args()
    if args.sheet:
        for path in make_sheet(shelf_cards(), args.sheet):
            print(path)
        return
    args.output.mkdir(parents=True, exist_ok=True)
    from foodchain.app import all_records

    for node in all_records("nodes"):
        if node["type"] == "finished_lot":
            code = f"FC-{node['id']}"
            path = args.output / f"{code}.png"
            cv2.imwrite(str(path), make_qr_image(code))
            print(path)


if __name__ == "__main__":
    main()
