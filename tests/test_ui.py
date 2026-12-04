"""Kiosk UI: Qt-free layout helpers and an offscreen render of every screen at 7" size."""
import os

import pytest

from foodchain.kiosk_core import load_passport
from foodchain.ui.data import template_answer
from foodchain.ui.layout import build_stages, journey_order, paginate


@pytest.fixture(scope="module")
def qapp():
    """One QApplication for the module; it must stay referenced or Qt aborts on the next widget."""
    pytest.importorskip("PyQt6.QtWidgets")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


@pytest.fixture(scope="module")
def passport():
    return load_passport("FC-BIS-001-A")


def test_stages_fold_raw_lineage_into_five_consumer_steps(passport):
    graph = build_stages(passport["history"], passport["edges"])
    assert [col[0].stage for col in graph.columns] == ["ingredients", "production", "package", "transport", "market"]
    ingredients = {item.title: item for item in graph.columns[0]}
    assert set(ingredients) == {"Buğday unu", "Süt tozu"}
    assert "TARLA-01" in ingredients["Buğday unu"].members and "DEGIRMEN-01" in ingredients["Buğday unu"].members
    assert ingredients["Süt tozu"].warn and ingredients["Süt tozu"].subtitle == "Kaynak kaydı yok"
    production = graph.columns[1][0]
    assert {"FAB-01", "URETIM-BIS-001-A"} <= production.members and "DEGIRMEN-01" not in production.members
    covered = {m for col in graph.columns for item in col for m in item.members}
    assert covered == {n["id"] for n in passport["history"]}


def test_stage_columns_fold_overflow_instead_of_scrolling(passport):
    nodes = passport["history"] + [{"id": f"X-{i}", "type": "ingredient_lot", "label": f"Ek girdi {i}"} for i in range(6)]
    edges = passport["edges"] + [{"from": f"X-{i}", "to": "URETIM-BIS-001-A", "source_id": "EV"} for i in range(6)]
    graph = build_stages(nodes, edges, max_rows=4)
    assert len(graph.columns[0]) == 3 and len(graph.hidden[0]) == 5


def test_journey_order_reads_from_source_to_shop(passport):
    order = journey_order(passport["history"], passport["edges"])
    assert order.index("TARLA-01") < order.index("UN-01") < order.index("URETIM-BIS-001-A")
    assert order.index("BIS-001-A") < order.index("SEVK-BIS-001-A") < order.index("MARKET-01")
    assert sorted(order) == sorted(n["id"] for n in passport["history"])


def test_paginate_respects_budget_and_keeps_all_words():
    text = "Birinci cümle kısa. " * 30 + "Ç" * 50
    pages = paginate(text, 120)
    assert all(len(p) <= 122 for p in pages)
    assert " ".join(pages).replace(" …", "").split() == text.split()


def test_template_answers_never_claim_safety():
    shared = template_answer("shared_facility", {"product_name": "Ürün", "shared_facilities": ["A · Tesis"],
                                                 "other_lots_in_shared_facility": [{"label": "Başka · parti"}]},
                             "retrieved_only")
    assert "temas olduğu anlamına gelmez" in shared
    warning = template_answer("why_warning", {"product_name": "Ürün", "declared_warnings": ["süt", "bilgi_yetersiz"]},
                              "retrieved_only")
    assert "beyanı eksik" in warning and "sağlık önerisi değildir" in warning


def test_every_screen_fits_7_inch_display(tmp_path, qapp):
    from foodchain.ui.main import KioskWindow, render_shots

    window = KioskWindow(800, 480)
    window.resize(800, 480)
    window.show()
    try:
        render_shots(window, tmp_path, "FC-BIS-001-A")
    finally:
        window.close()
    shots = sorted(tmp_path.glob("*.png"))
    assert len(shots) >= 8
    from PyQt6.QtGui import QImage
    for shot in shots:
        image = QImage(str(shot))
        assert (image.width(), image.height()) == (800, 480), shot.name


def test_tapping_every_button_and_graph_box_raises_nothing(qapp):
    """PyQt6 aborts on an exception in a slot; on the Pi that looked like the kiosk closing."""
    from foodchain.ui.crawl import crawl
    from foodchain.ui.main import KioskWindow

    window = KioskWindow(800, 480)
    window.resize(800, 480)
    window.show()
    try:
        errors = crawl(window, ["FC-BIS-001-A", "FC-BIS-002-A"], max_actions=600)
    finally:
        window.close()
    assert errors == [], "\n\n".join(errors)


def _document_window(qapp):
    from foodchain.ui.main import KioskWindow

    window = KioskWindow(800, 480)
    window.resize(800, 480)
    window.show()
    window.open_code("FC-BIS-001-A")
    return window, window.passport["evidence"][0]["id"]


def test_document_screen_shows_rendered_page_bands(qapp, tmp_path, monkeypatch):
    from PyQt6.QtGui import QColor, QImage

    from foodchain.ui.screens import PageImage

    window, evidence = _document_window(qapp)
    (tmp_path / evidence).mkdir()
    for n in (1, 2):
        image = QImage(900, 470, QImage.Format.Format_RGB32)
        image.fill(QColor("white"))
        image.save(str(tmp_path / evidence / f"s0{n}.png"))
    monkeypatch.setenv("FOODCHAIN_DOCS_DIR", str(tmp_path))
    try:
        window.show_document(evidence)
        qapp.processEvents()
        views = window.stack.currentWidget().findChildren(PageImage)
        assert len(views) == 1 and not views[0].pixmap.isNull()
    finally:
        window.close()


def test_document_screen_falls_back_to_text_without_pages(qapp, tmp_path, monkeypatch):
    from foodchain.ui.screens import PageImage

    window, evidence = _document_window(qapp)
    monkeypatch.setenv("FOODCHAIN_DOCS_DIR", str(tmp_path))
    try:
        window.show_document(evidence)
        qapp.processEvents()
        assert window.stack.currentWidget().findChildren(PageImage) == []
    finally:
        window.close()
