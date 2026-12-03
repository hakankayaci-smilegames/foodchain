"""Tap every button and every graph box on every kiosk screen; report exceptions.

PyQt6 aborts the process on an exception inside a slot, which on the Pi looks like the kiosk
"closing". This crawler installs its own excepthook so every failure is collected instead.

Usage: QT_QPA_PLATFORM=offscreen python -m foodchain.ui.crawl [LOT_CODE ...]
"""

from __future__ import annotations

import os
import sys
import traceback

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QApplication, QPushButton

from foodchain.ui.lineage import LineageView


def _tap_view(view: LineageView, point: QPointF) -> None:
    for kind in (QMouseEvent.Type.MouseButtonPress, QMouseEvent.Type.MouseButtonRelease):
        event = QMouseEvent(kind, point, point, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
                            Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(view, event)


def crawl(window, codes: list[str], max_actions: int = 4000) -> list[str]:
    app = QApplication.instance()
    errors: list[str] = []
    seen_errors: set[str] = set()

    def hook(exc_type, exc, tb):
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        key = text.strip().splitlines()[-1] + (traceback.extract_tb(tb)[-1].line or "" if tb else "")
        if key not in seen_errors:
            seen_errors.add(key)
            errors.append(f"[{trail[-1] if trail else '?'}]\n{text}")

    old_hook, sys.excepthook = sys.excepthook, hook
    trail: list[str] = []
    actions = 0
    visited: set[tuple] = set()

    def screen_key() -> tuple:
        widget = window.stack.currentWidget()
        texts = tuple(sorted(str(b.property("crawl_name") or b.text()) for b in widget.findChildren(QPushButton)))
        return (type(widget).__name__, texts, id(window._current) if False else window.windowTitle())

    def targets():
        widget = window.stack.currentWidget()
        # Composite buttons (tiles, evidence rows) draw their text in child labels; they carry a
        # crawl_name so each one is a distinct target instead of all sharing the empty text.
        found = [("button", b.property("crawl_name") or b.text(), b) for b in widget.findChildren(QPushButton)
                 if b.isEnabled() and b.isVisible()
                 and not b.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)]
        for view in widget.findChildren(LineageView):
            view._place()
            for item_id, rect in view.rects.items():
                found.append(("node", item_id, (view, rect.center())))
            for index, rect in view.more_rects.items():
                found.append(("more", str(index), (view, rect.center())))
        return found

    def replay(path: list[tuple[str, str]]) -> bool:
        window.open_code(code)
        app.processEvents()
        for kind, name in path:
            match = next((t for t in targets() if t[0] == kind and t[1] == name), None)
            if match is None:
                return False
            fire(match)
        return True

    def fire(target) -> None:
        kind, name, obj = target
        trail.append(f"{code} › {kind}:{name}")
        if kind == "button":
            obj.click()
        else:
            view, point = obj
            _tap_view(view, point)
        app.processEvents()

    try:
        for code in codes:
            frontier: list[list[tuple[str, str]]] = [[]]
            while frontier and actions < max_actions:
                path = frontier.pop(0)
                if not replay(path):
                    continue
                key = (code, screen_key())
                if key in visited and path:
                    continue
                visited.add(key)
                for kind, name, _obj in targets():
                    if name.startswith("←") or "Vazgeç" in name or len(path) >= 4:
                        # back/escape buttons are fired but not expanded further
                        if not replay(path):
                            break
                        match = next((t for t in targets() if t[0] == kind and t[1] == name), None)
                        if match:
                            fire(match)
                            actions += 1
                        continue
                    frontier.append(path + [(kind, name)])
                    actions += 1
    finally:
        sys.excepthook = old_hook
        window.camera.stop()
    return errors


def main() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from foodchain.ui.main import KioskWindow

    app = QApplication(sys.argv[:1])
    window = KioskWindow(800, 480)
    window.resize(800, 480)
    window.show()
    codes = sys.argv[1:] or [c for c, _ in window.data.featured_codes(50)]
    errors = crawl(window, codes)
    print(f"{len(codes)} parti tarandı, {len(errors)} farklı hata")
    for error in errors:
        print(error)
    window.close()
    app.quit()
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
