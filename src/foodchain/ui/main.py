"""Kiosk window and navigation. Run: python -m foodchain.ui [--windowed] [--size 800x480]"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import QEasingCurve, QEvent, QObject, QPoint, QPropertyAnimation, QTimer
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import QApplication, QLabel, QMainWindow, QStackedWidget, QWidget

from foodchain.qr import QRWorker
from foodchain import analysis
from foodchain.ui import hardware, screens, verdicts
from foodchain.ui.camera import CameraSource
from foodchain.ui.data import Answer, KioskData
from foodchain.ui.layout import TYPE_TITLES, split_label
from foodchain.ui.theme import make_theme

IDLE_AFTER_MS = 60_000   # product pages fall back to the attract screen
SCAN_IDLE_MS = 30_000    # an abandoned camera screen turns the camera off sooner
SLIDE_MS = 220

# Screen depth decides slide direction: deeper slides in from the right, shallower from the left.
DEPTH = {"IdleScreen": 0, "ScanScreen": 1, "product": 2, "detail": 3, "leaf": 4}


class KioskWindow(QMainWindow):
    def __init__(self, width: int, height: int, camera_index: int = 0, data: KioskData | None = None):
        super().__init__()
        self.setWindowTitle("Gıda Atlası")
        self.th = make_theme(width, height, QFontDatabase.families())
        self.data = data or KioskData()
        self.camera = CameraSource(camera_index)
        self.qr = QRWorker()
        # No serial hardware in headless renders/tests, even if a Nano is plugged into this machine.
        offscreen = QApplication.platformName() == "offscreen"
        self.nano = hardware.Nano(None if offscreen else hardware.find_port())
        self.nano.button.connect(self.read_aloud)
        self.speaker = hardware.Speaker()
        self.passport: dict | None = None
        self._answers: dict[str, Answer] = {}
        self.selected_profile: str | None = None  # profile whose evidence the star graph lights up
        self._cache: dict[str, object] = {}  # per-lot analysis results (verdicts, overview, index, halal)
        self._history: list[Callable[[], None]] = []
        self._current: Callable[[], None] | None = None
        self._depth = 0
        self._overlay: QLabel | None = None
        # Off for headless renders/tests and when FOODCHAIN_UI_ANIM=0 (e.g. a slow display).
        self.animate = (QApplication.platformName() != "offscreen"
                        and os.environ.get("FOODCHAIN_UI_ANIM", "1") != "0")
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.idle_timer = QTimer(self)
        self.idle_timer.setSingleShot(True)
        self.idle_timer.timeout.connect(self.show_idle)
        self.show_idle()

    # navigation -----------------------------------------------------------------------------
    def _show(self, widget: QWidget, rebuild: Callable[[], None], *, push: bool = True,
              idle_ms: int | None = IDLE_AFTER_MS, depth: int = DEPTH["detail"]) -> None:
        old = self.stack.currentWidget()
        if isinstance(old, screens.ScanScreen) and not isinstance(widget, screens.ScanScreen):
            old.stop()
        if push and self._current is not None:
            self._history.append(self._current)
        self._current = rebuild
        snapshot = old.grab() if old is not None and self.animate else None
        self.stack.addWidget(widget)
        self.stack.setCurrentWidget(widget)
        if old is not None:
            self.stack.removeWidget(old)
            old.deleteLater()
        if snapshot is not None:
            self._slide_out(snapshot, direction=1 if depth >= self._depth else -1)
        self._depth = depth
        if idle_ms:
            self.idle_timer.start(idle_ms)
        else:
            self.idle_timer.stop()

    def _slide_out(self, snapshot, direction: int) -> None:
        """Slide a still image of the previous screen off the edge. Moving one pixmap is cheap
        enough for a Raspberry Pi 3, unlike animating the live widget tree."""
        if self._overlay is not None:
            self._overlay.deleteLater()
        overlay = QLabel(self.stack)
        overlay.setPixmap(snapshot)
        overlay.setGeometry(0, 0, self.stack.width(), self.stack.height())
        overlay.show()
        overlay.raise_()
        anim = QPropertyAnimation(overlay, b"pos", overlay)
        anim.setDuration(SLIDE_MS)
        anim.setStartValue(QPoint(0, 0))
        anim.setEndValue(QPoint(-direction * self.stack.width(), 0))
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.finished.connect(overlay.deleteLater)
        anim.start()
        self._overlay = overlay
        overlay.destroyed.connect(lambda: setattr(self, "_overlay", None) if self._overlay is overlay else None)

    def back(self) -> None:
        if self._history:
            self._current = None
            target = self._history.pop()
            target()
            # rebuilding pushed nothing because _current was cleared; restore its rebuild hook
        else:
            self.show_product()

    def _reset_history(self) -> None:
        self._history.clear()
        self._current = None

    def show_idle(self) -> None:
        self._reset_history()
        self.passport = None
        self.selected_profile = None
        self._answers.clear()
        self._cache.clear()
        self.nano.send(b"R")
        self._show(screens.idle_screen(self), self.show_idle, push=False, idle_ms=None, depth=DEPTH["IdleScreen"])

    def show_scan(self) -> None:
        self._reset_history()
        scan = screens.ScanScreen(self)
        self._show(scan, self.show_scan, push=False, idle_ms=SCAN_IDLE_MS, depth=DEPTH["ScanScreen"])
        scan.start()
        self.nano.send(b"R")

    def open_code(self, code: str) -> None:
        try:
            self.passport = self.data.passport(code)
        except ValueError as exc:
            current = self.stack.currentWidget()
            if isinstance(current, screens.ScanScreen):
                current.status.setText(str(exc))
            self.nano.send(b"E")
            return
        self.nano.send(b"S")
        self._answers.clear()
        self._cache.clear()
        self.selected_profile = None
        self._reset_history()
        self.show_product()

    def show_product(self) -> None:
        if self.passport is None:
            return self.show_idle()
        self._history.clear()
        self._current = None
        self._show(verdicts.product_screen(self), self.show_product, push=False, depth=DEPTH["product"])

    def show_graph(self, profile: str | None) -> None:
        """Back to the product screen with this profile's evidence lit in the star graph."""
        self.selected_profile = profile
        self.show_product()

    def open_star_node(self, node) -> None:
        history = {n["id"] for n in self.passport["history"]}
        if node.evidence_id:
            self.show_document(node.evidence_id)
        elif node.node_ids and node.node_ids[0] in history:
            self.show_node(node.node_ids[0])
        elif node.id in ("risk", "profile") and self.selected_profile:
            self.show_verdict(self.selected_profile)
        elif node.id.startswith("risk:"):
            self.show_verdict(node.id.split(":", 1)[1])

    def open_star_more(self, nodes, page_index: int = 0, push: bool = True) -> None:
        """Hidden star nodes as a list: steps of this lot's history and documents alike."""
        items = [(n.title, n.subtitle or n.title, lambda n=n: self.open_star_node(n)) for n in nodes
                 if n.evidence_id or (n.node_ids and n.node_ids[0] in {h["id"] for h in self.passport["history"]})]
        if not items:
            return
        self._show(screens.list_screen(self, "Diğer kayıtlar", items, page_index,
                                       lambda i: self.open_star_more(nodes, i, push=False)),
                   lambda: self.open_star_more(nodes, page_index, push=False), push=push, depth=DEPTH["leaf"])

    def show_node(self, node_id: str) -> None:
        # Steps replace each other (prev/next); "back" from a step always returns to the journey.
        self._history = [self.show_product]
        self._current = None
        self._show(screens.node_screen(self, node_id), lambda: self.show_node(node_id), push=False)

    def show_node_list(self, node_ids: list[str], page_index: int = 0, push: bool = True) -> None:
        nodes = {n["id"]: n for n in self.passport["history"]}
        items = []
        for node_id in node_ids:
            title, _ = split_label(nodes[node_id].get("label", node_id))
            items.append((TYPE_TITLES.get(nodes[node_id].get("type", ""), "Adım"), title,
                          lambda n=node_id: self.show_node(n)))
        self._show(screens.list_screen(self, "Diğer kayıtlar", items, page_index,
                                       lambda i: self.show_node_list(node_ids, i, push=False)),
                   lambda: self.show_node_list(node_ids, page_index, push=False), push=push, depth=DEPTH["leaf"])

    def show_document(self, evidence_id: str, page_index: int = 0, push: bool = True) -> None:
        self._show(screens.document_screen(self, evidence_id, page_index),
                   lambda: self.show_document(evidence_id, page_index, push=False), push=push, depth=DEPTH["leaf"])

    def answer(self, qtype: str) -> Answer:
        if qtype not in self._answers:
            self._answers[qtype] = self.data.answer(self.passport["lot_id"], qtype)
        return self._answers[qtype]

    def show_question(self, qtype: str, page_index: int = 0, push: bool = True) -> None:
        if push:
            self._history = [self.show_product]
            self._current = None
        self._show(screens.question_screen(self, qtype, page_index),
                   lambda: self.show_question(qtype, page_index, push=False), push=False)

    def show_sources(self, sources: list[dict], page_index: int = 0, push: bool = True) -> None:
        items = [("", s["title"], lambda e=s["id"]: self.show_document(e)) for s in sources]
        self._show(screens.list_screen(self, "Dayandığı belgeler", items, page_index,
                                       lambda i: self.show_sources(sources, i, push=False)),
                   lambda: self.show_sources(sources, page_index, push=False), push=push, depth=DEPTH["leaf"])

    def show_label(self, page_index: int = 0, push: bool = True) -> None:
        if push:
            self._history = [self.show_product]
            self._current = None
        self._show(screens.label_screen(self, page_index),
                   lambda: self.show_label(page_index, push=False), push=False)

    # analysis (cached per scanned lot) ------------------------------------------------------
    def _cached(self, key: str, build):
        if key not in self._cache:
            self._cache[key] = build()
        return self._cache[key]

    def verdicts(self) -> dict:
        lot = self.passport["lot_id"]
        return self._cached("verdicts", lambda: {p: analysis.verdict(lot, p) for p in analysis.PROFILES})

    def overview(self) -> dict:
        return self._cached("overview", lambda: analysis.allergen_overview(self.passport["lot_id"]))

    def index(self) -> dict:
        return self._cached("index", lambda: analysis.evidence_index(self.passport["lot_id"]))

    def halal(self) -> dict:
        return self._cached("halal", lambda: analysis.product_halal(self.passport["product"]))

    def llm_answer(self, profile: str) -> dict | None:
        """Validated, still-current GraphRAG answer from the offline cache (D23), if any.
        Offline-template entries are not shown as AI answers."""
        def find():
            try:
                from foodchain.rag import cache
                entry = cache.lookup(self.passport["lot_id"], profile, self._answer_cache())
            except Exception:  # a broken cache must never take the kiosk down
                return None
            return entry if entry and entry.get("provider") != "offline" else None
        return self._cached(f"llm:{profile}", find)

    def _answer_cache(self) -> dict:
        if not hasattr(self, "_answers_file"):
            from foodchain.rag import cache
            try:
                self._answers_file = cache.load()
            except Exception:
                self._answers_file = {"entries": {}}
        return self._answers_file

    def show_verdict(self, profile: str, text_page: int = 0, ev_page: int = 0, push: bool = True) -> None:
        if push:
            self._history = [self.show_product]
            self._current = None
        self._show(verdicts.verdict_screen(self, profile, text_page, ev_page),
                   lambda: self.show_verdict(profile, text_page, ev_page, push=False), push=False)

    def show_index(self) -> None:
        self._history = [self.show_product]
        self._current = None
        self._show(verdicts.index_screen(self), self.show_index, push=False)

    def show_journey(self, highlight: set[str] | None = None) -> None:
        self._history = [self.show_product]
        self._current = None
        self._show(verdicts.journey_screen(self, highlight), lambda: self.show_journey(highlight), push=False)

    def show_certificate(self) -> None:
        self._history = [self.show_product]
        self._current = None
        self._show(screens.certificate_screen(self), self.show_certificate, push=False)

    # accessibility button ------------------------------------------------------------------
    def read_aloud(self) -> None:
        """Nano button: read the scanned product aloud; before a scan, open the camera and say how."""
        if self.passport is None:
            if not isinstance(self.stack.currentWidget(), screens.ScanScreen):
                self.show_scan()
            return self.speaker.say(hardware.IDLE_TEXT)
        lot = next(n for n in self.passport["history"] if n["id"] == self.passport["lot_id"])
        self.speaker.say(hardware.summary_text(self.passport["product"], lot, self.overview(), verdicts._name))
        if self.idle_timer.isActive():  # listening counts as activity
            self.idle_timer.start(self.idle_timer.interval())

    # lifecycle ------------------------------------------------------------------------------
    def closeEvent(self, event) -> None:  # noqa: N802
        self.camera.stop()
        self.qr.stop()
        self.speaker.stop()
        self.nano.close()
        super().closeEvent(event)


class ActivityFilter(QObject):
    """Any touch or click restarts the idle countdown of the current screen."""

    def __init__(self, window: KioskWindow):
        super().__init__()
        self.window = window

    def eventFilter(self, _obj, event) -> bool:  # noqa: N802
        if event.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.TouchBegin, QEvent.Type.KeyPress):
            timer = self.window.idle_timer
            if timer.isActive():
                timer.start(timer.interval())
        return False


def render_shots(window: KioskWindow, out: Path, code: str) -> None:
    """Render every screen to PNG (used for design review and docs, works with QT_QPA_PLATFORM=offscreen)."""
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance()

    def shot(name: str) -> None:
        app.processEvents()
        window.stack.currentWidget().grab().save(str(out / f"{name}.png"))

    window.show_idle(); shot("01-idle")
    window.show_scan(); shot("01b-scan")
    window.open_code(code); shot("02-product")
    for profile in ("gluten", "nuts", "halal", "diabetes", "overview"):
        window.show_verdict(profile); shot(f"02v-{profile}")
    window.show_index(); shot("02i-index")
    window.show_journey(); shot("02j-journey")
    lot = window.passport["lot_id"]
    first = window.passport["history"][0]["id"]
    window.show_node(first); shot("03-node-first")
    window.show_node(lot); shot("04-node-lot")
    evidence = window.passport["evidence"][0]["id"] if window.passport["evidence"] else None
    if evidence:
        window.show_document(evidence); shot("05-document")
    for i, qtype in enumerate(("ingredient_origin", "why_warning", "shared_facility")):
        window.show_question(qtype); shot(f"06-question-{i + 1}")
    window.show_label(); shot("07-label")
    window.show_certificate(); shot("08-certificate")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Gıda Atlası dokunmatik kiosk (PyQt6)")
    parser.add_argument("--windowed", action="store_true", help="Tam ekran yerine pencerede aç")
    parser.add_argument("--size", default=None, help="Pencere boyutu, örn. 800x480 (varsayılan: ekran)")
    parser.add_argument("--camera", type=int, default=0, help="OpenCV kamera indeksi")
    parser.add_argument("--shots", type=Path, default=None, help="Tüm ekranları PNG olarak bu klasöre çiz ve çık")
    parser.add_argument("--code", default="FC-BIS-001-A", help="--shots için parti kodu")
    args = parser.parse_args(argv)

    app = QApplication(sys.argv[:1])
    screen = app.primaryScreen().geometry()
    if args.size:
        width, height = (int(v) for v in args.size.lower().split("x"))
    else:
        width, height = screen.width(), screen.height()
    window = KioskWindow(width, height, args.camera)
    window.resize(width, height)
    if args.shots:
        window.show()
        render_shots(window, args.shots, args.code)
        window.close()
        return
    app.installEventFilter(ActivityFilter(window))
    if args.windowed or args.size:
        window.show()
    else:
        window.showFullScreen()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
