"""Realistic synthetic PDFs from generated document content (runs on the development computer, not the Pi).

    uv run python -m foodchain.docgen.pdf            # every document with generated content -> data/docs/

Each page: letterhead with a drawn logo of the fictional issuer, document number/date, body, table,
signature and stamp area, a QR with the evidence id and the SHA-256 of the text, a light watermark and
the footer "SENTETİK ÖRNEK BELGE — gerçek bir kuruluşa ait değildir. TÜBİTAK 2204-A prototipi."
The kiosk shows PNG bands of the pages (pdftoppm + Pillow); the Pi never renders PDF.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape

from foodchain import app as store
from foodchain.docgen import skeleton as sk
from foodchain.docgen.text import content_text, documents_path

ROOT = Path(__file__).resolve().parents[3]
FOOTER = "SENTETİK ÖRNEK BELGE — gerçek bir kuruluşa ait değildir. TÜBİTAK 2204-A prototipi."
FONT_DIRS = (Path("/usr/share/fonts/truetype/dejavu"), Path("/usr/share/fonts/dejavu"), Path("/usr/share/fonts/TTF"))
FONT_DIR = next((d for d in FONT_DIRS if (d / "DejaVuSans.ttf").exists()), FONT_DIRS[0])
BAND_MARK = "SENTETİK ÖRNEK BELGE"
MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
PALETTE = ["#1E6B4F", "#2F5BA8", "#8B3A62", "#9A6A12", "#0E7470", "#5B4FA8", "#A0442C"]
INK = colors.HexColor("#1B2430")
MUTED = colors.HexColor("#5C6773")


def _fonts() -> None:
    if "DejaVu" in pdfmetrics.getRegisteredFontNames():
        return
    pdfmetrics.registerFont(TTFont("DejaVu", str(FONT_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold")


def _tr(iso: str | None) -> str:
    if not iso:
        return "—"
    try:
        d = date.fromisoformat(iso[:10])
    except ValueError:
        return iso
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def _brand_color(name: str) -> colors.Color:
    return colors.HexColor(PALETTE[int(hashlib.sha256(name.encode("utf-8")).hexdigest(), 16) % len(PALETTE)])


def _initials(name: str) -> str:
    words = [w for w in name.replace("·", " ").split() if w[:1].isalpha()]
    return "".join(w[0] for w in words[:2]).upper() or "K"


class Stamp(Flowable):
    """Round stamp of the fictional issuer, drawn in code (no real seal)."""

    def __init__(self, name: str, color: colors.Color, size: float = 30 * mm):
        super().__init__()
        self.name, self.color, self.size = name, color, size
        self.width = self.height = size

    def draw(self) -> None:
        c, r = self.canv, self.size / 2
        c.saveState()
        c.setStrokeColor(self.color)
        c.setFillColor(self.color)
        c.setLineWidth(1.6)
        c.circle(r, r, r - 1, stroke=1, fill=0)
        c.setLineWidth(0.6)
        c.circle(r, r, r - 5, stroke=1, fill=0)
        words = self.name.split()
        lines = [" ".join(words[:2]), " ".join(words[2:4])] if len(words) > 2 else [self.name, ""]
        c.setFont("DejaVu-Bold", 6.2)
        c.drawCentredString(r, r + 5, lines[0][:24].upper())
        c.drawCentredString(r, r - 2, lines[1][:24].upper())
        c.setFont("DejaVu", 5)
        c.drawCentredString(r, r - 10, "SENTETİK ÖRNEK")
        c.restoreState()


def _qr(data: str, size: float = 24 * mm) -> Drawing:
    widget = QrCodeWidget(data)
    x0, y0, x1, y1 = widget.getBounds()
    drawing = Drawing(size, size, transform=[size / (x1 - x0), 0, 0, size / (y1 - y0), 0, 0])
    drawing.add(widget)
    return drawing


def _document(evidence_id: str) -> tuple[dict, dict]:
    path = documents_path(store.SEED_PATH)
    documents = json.loads(path.read_text(encoding="utf-8")).get("documents", {}) if path.exists() else {}
    entry = documents.get(evidence_id) or {}
    skel = entry.get("skeleton") or sk.skeleton(evidence_id)
    content = entry.get("content")
    if not content:
        raise ValueError(f"{evidence_id} için üretilmiş içerik yok")
    return skel, content


def render_pdf(evidence_id: str, out: Path) -> Path:
    _fonts()
    skel, content = _document(evidence_id)
    issuer = skel.get("issuer") or {}
    name = issuer.get("name") or "Kuruluş"
    brand = _brand_color(name)
    text = content_text(content)
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    styles = {
        "title": ParagraphStyle("t", fontName="DejaVu-Bold", fontSize=15, leading=19, textColor=INK, spaceAfter=4),
        "kind": ParagraphStyle("k", fontName="DejaVu", fontSize=8.5, leading=11, textColor=MUTED),
        "h": ParagraphStyle("h", fontName="DejaVu-Bold", fontSize=10.5, leading=14, textColor=brand, spaceBefore=8, spaceAfter=3),
        "p": ParagraphStyle("p", fontName="DejaVu", fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=4),
        "cell": ParagraphStyle("c", fontName="DejaVu", fontSize=8.5, leading=11, textColor=INK),
        "cellb": ParagraphStyle("cb", fontName="DejaVu-Bold", fontSize=8.5, leading=11, textColor=colors.white),
        "note": ParagraphStyle("n", fontName="DejaVu", fontSize=8, leading=11, textColor=MUTED),
        "right": ParagraphStyle("r", fontName="DejaVu", fontSize=8.5, leading=11, textColor=INK, alignment=TA_RIGHT),
    }

    def on_page(canvas, doc) -> None:
        w, h = A4
        canvas.saveState()
        # watermark
        canvas.setFont("DejaVu-Bold", 54)
        canvas.setFillColor(colors.Color(0.85, 0.2, 0.2, alpha=0.07))
        canvas.translate(w / 2, h / 2)
        canvas.rotate(35)
        canvas.drawCentredString(0, 0, "SENTETİK ÖRNEK")
        canvas.restoreState()
        canvas.saveState()
        # letterhead
        canvas.setFillColor(brand)
        canvas.circle(22 * mm, h - 20 * mm, 8 * mm, stroke=0, fill=1)
        canvas.setFillColor(colors.white)
        canvas.setFont("DejaVu-Bold", 12)
        canvas.drawCentredString(22 * mm, h - 21.6 * mm, _initials(name))
        canvas.setFillColor(INK)
        canvas.setFont("DejaVu-Bold", 11.5)
        canvas.drawString(33 * mm, h - 17 * mm, name)
        canvas.setFont("DejaVu", 7.8)
        canvas.setFillColor(MUTED)
        canvas.drawString(33 * mm, h - 21.5 * mm, issuer.get("address", ""))
        canvas.drawString(33 * mm, h - 25.5 * mm, f"Tel: {issuer.get('phone', '')}")
        canvas.setFont("DejaVu-Bold", 8.5)
        canvas.setFillColor(INK)
        canvas.drawRightString(w - 15 * mm, h - 16 * mm, skel.get("kind_title", "").upper())
        canvas.setFont("DejaVu", 8)
        canvas.drawRightString(w - 15 * mm, h - 20.5 * mm, f"Belge no: {skel.get('document_no', '')}")
        canvas.drawRightString(w - 15 * mm, h - 25 * mm, f"Tarih: {_tr(skel.get('date'))}")
        canvas.setStrokeColor(brand)
        canvas.setLineWidth(1.2)
        canvas.line(15 * mm, h - 31 * mm, w - 15 * mm, h - 31 * mm)
        # footer
        canvas.setStrokeColor(colors.HexColor("#D9D4C8"))
        canvas.setLineWidth(0.5)
        canvas.line(15 * mm, 16 * mm, w - 15 * mm, 16 * mm)
        canvas.setFont("DejaVu-Bold", 7.2)
        canvas.setFillColor(colors.HexColor("#B42318"))
        canvas.drawString(15 * mm, 11.5 * mm, FOOTER)
        canvas.setFont("DejaVu", 7.2)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(w - 15 * mm, 11.5 * mm, f"Sayfa {doc.page}")
        canvas.drawString(15 * mm, 7.5 * mm, f"Kayıt kimliği {evidence_id} · SHA-256 {sha[:16]}…")
        canvas.restoreState()

    story: list = [Paragraph(escape(content.get("title", skel.get("title", ""))), styles["title"]),
                   Paragraph(escape(skel.get("title", "")), styles["kind"]), Spacer(1, 6)]
    for section in content.get("sections", []):
        block = [Paragraph(escape(section.get("heading", "")), styles["h"])]
        block += [Paragraph(escape(p), styles["p"]) for p in section.get("paragraphs", [])]
        story.append(KeepTogether(block))
    table = content.get("table") or {}
    if table.get("rows"):
        columns = table.get("columns") or [""] * len(table["rows"][0])
        data = [[Paragraph(escape(str(c)), styles["cellb"]) for c in columns]]
        data += [[Paragraph(escape(str(c)), styles["cell"]) for c in row] for row in table["rows"]]
        width = A4[0] - 30 * mm
        grid = Table(data, colWidths=[width / len(columns)] * len(columns), repeatRows=1)
        grid.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), brand),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F2EC")]),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CFC9BC")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        story += [Spacer(1, 8), grid]
    for note in content.get("notes", []):
        story.append(Paragraph(escape(note), styles["note"]))
    signature = Table([[
        [Paragraph("Onaylayan", styles["note"]), Paragraph(escape(content.get("signatory_role", "")), styles["p"]),
         Spacer(1, 14), Paragraph("İmza: ............................", styles["note"])],
        Stamp(name, brand),
        [_qr(f"{evidence_id}|sha256:{sha}"), Paragraph("Doğrulama: kayıt kimliği ve SHA-256", styles["note"])],
    ]], colWidths=[75 * mm, 45 * mm, 60 * mm])
    signature.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (1, 0), (2, 0), "CENTER")]))
    story += [Spacer(1, 14), KeepTogether(signature)]

    out.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(out), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=36 * mm,
                            bottomMargin=22 * mm, title=content.get("title", ""), author=name,
                            subject="Sentetik örnek belge (TÜBİTAK 2204-A prototipi)")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return out


def rasterize(pdf_path: Path, out_dir: Path, dpi: int = 110, aspect: float = 1.9) -> list[Path]:
    """Pages -> PNG bands with the kiosk's aspect ratio (width/height), so a page reads without scrolling."""
    from PIL import Image

    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.png"):
        old.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-png", "-r", str(dpi), str(pdf_path), f"{tmp}/p"], check=True)
        pages = sorted(Path(tmp).glob("p-*.png"), key=lambda p: int(p.stem.split("-")[-1]))
        bands: list[Path] = []
        for page in pages:
            image = Image.open(page).convert("RGB")
            w, h = image.size
            band = int(w / aspect)
            step = band - int(band * 0.08)
            top = 0
            while top < h:
                crop = image.crop((0, top, w, min(h, top + band)))
                if crop.getbbox() and _has_ink(crop):
                    path = out_dir / f"s{len(bands) + 1:02d}.png"
                    _stamp(crop).save(path, optimize=True)
                    bands.append(path)
                if top + band >= h:
                    break
                top += step
    return bands


def _stamp(image):
    """Every band the kiosk shows carries the synthetic mark, not only the page's last one."""
    from PIL import ImageDraw, ImageFont

    draw = ImageDraw.Draw(image)
    size = max(10, image.width // 70)
    try:
        face = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), size)
    except OSError:
        face = ImageFont.load_default()
    w, h = image.size
    box = draw.textbbox((0, 0), BAND_MARK, font=face)
    tw, th = box[2] - box[0], box[3] - box[1]
    x, y = w - tw - size, h - th - size // 2 - 2
    draw.rectangle((x - 4, y - 2, x + tw + 4, y + th + 4), fill=(255, 255, 255))
    draw.text((x, y - box[1]), BAND_MARK, font=face, fill=(180, 35, 24))
    return image


def _has_ink(image) -> bool:
    """Skip near-empty bands (only margins / watermark)."""
    gray = image.convert("L").resize((150, max(1, int(150 * image.height / image.width))))
    return sum(gray.histogram()[:220]) > 250   # a text band scores ~700-2000, margins/watermark ~0


def render_all(out_dir: Path | None = None, dpi: int = 110, only: list[str] | None = None) -> int:
    """Render every document with generated content; drop pages of documents that no longer have any."""
    import shutil

    out_dir = out_dir or ROOT / "data" / "docs"
    path = documents_path(store.SEED_PATH)
    documents = json.loads(path.read_text(encoding="utf-8")).get("documents", {}) if path.exists() else {}
    keep = {k for k, v in documents.items() if v.get("content")}
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.iterdir():
        name = stale.name.removesuffix(".pdf")
        if name not in keep and (stale.is_dir() or stale.suffix == ".pdf"):
            shutil.rmtree(stale) if stale.is_dir() else stale.unlink()
    done = 0
    for evidence_id in sorted(keep if only is None else keep & set(only)):
        pdf_path = render_pdf(evidence_id, out_dir / f"{evidence_id}.pdf")
        rasterize(pdf_path, out_dir / evidence_id, dpi=dpi)
        done += 1
    return done


def main() -> None:
    parser = argparse.ArgumentParser(description="Üretilmiş belge içeriklerinden PDF ve kiosk PNG'leri")
    parser.add_argument("--dpi", type=int, default=110)
    args = parser.parse_args()
    print(f"{render_all(dpi=args.dpi)} belge çizildi")


if __name__ == "__main__":
    main()
