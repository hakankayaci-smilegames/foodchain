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


def test_document_reader_shows_whole_page_and_pans_and_zooms(qapp, tmp_path, monkeypatch):
    from PyQt6.QtCore import QPointF
    from PyQt6.QtGui import QColor, QImage

    from foodchain.ui.screens import PageReader

    window, evidence = _document_window(qapp)
    (tmp_path / evidence).mkdir()
    for n in (1, 2):
        image = QImage(900, 1270, QImage.Format.Format_RGB32)   # A4 portrait
        image.fill(QColor("white"))
        image.save(str(tmp_path / evidence / f"p0{n}.png"))
    monkeypatch.setenv("FOODCHAIN_DOCS_DIR", str(tmp_path))
    try:
        window.show_document(evidence)
        qapp.processEvents()
        readers = window.stack.currentWidget().findChildren(PageReader)
        assert len(readers) == 1
        r = readers[0]
        assert r.zoom == 1.0 and r.offset.y() == 0 and r.max_offset().y() > 0     # fit width, page taller than view
        r.pan(QPointF(0, -200))                                                   # drag up -> scroll down
        assert r.offset.y() == 200
        r.pan(QPointF(0, -10_000))
        assert r.offset.y() == r.max_offset().y()                                 # clamped at the page end
        r.toggle_zoom(QPointF(r.width() / 2, r.height() / 2))
        assert r.zoom == 2.0 and r.max_offset().x() > 0                           # zoomed: sideways too
        r.zoom_by(10)
        assert r.zoom == r.MAX_ZOOM
        r.toggle_zoom(QPointF(0, 0))
        assert r.zoom == 1.0 and r.offset.x() == 0
    finally:
        window.close()


def test_document_screen_falls_back_to_text_without_pages(qapp, tmp_path, monkeypatch):
    from foodchain.ui.screens import PageReader

    window, evidence = _document_window(qapp)
    monkeypatch.setenv("FOODCHAIN_DOCS_DIR", str(tmp_path))
    try:
        window.show_document(evidence)
        qapp.processEvents()
        assert window.stack.currentWidget().findChildren(PageReader) == []
    finally:
        window.close()


def _write_decision(tmp_path, digest_ok=True):
    import json

    from foodchain import app as store
    from foodchain.rag.context import build_packet

    p = build_packet("BIS-001-A", "gluten")
    label = next(f for f in p.facts if f.kind == "label")
    entry = {"digest": p.digest() if digest_ok else "0" * 64, "provider": "claude-code", "model": "claude-opus-5-5",
             "valid": True, "level": p.verdict["level"], "headline": "Gluten içerir (GraphRAG)",
             "sentences": [{"text": "Etikette gluten beyan edilmiş.", "cites": [label.id]}], "evidence": [label.id],
             "facts": {label.id: label.text},
             "fact_meta": {label.id: {"kind": "label", "source_id": label.source_id, "node_ids": label.node_ids}},
             "audit": {"rule_level": p.verdict["level"], "agree": True}}
    (tmp_path / f"{store.SEED['dataset']['id']}.json").write_text(
        json.dumps({"entries": {"BIS-001-A|gluten": entry}}, ensure_ascii=False), encoding="utf-8")
    return label


def _verdict_texts(qapp, monkeypatch, tmp_path):
    from PyQt6.QtWidgets import QLabel

    from foodchain.ui.main import KioskWindow

    monkeypatch.setenv("FOODCHAIN_ANSWERS_DIR", str(tmp_path))
    window = KioskWindow(800, 480)
    window.resize(800, 480)
    window.show()
    try:
        window.open_code("FC-BIS-001-A")
        window.show_verdict("gluten")
        qapp.processEvents()
        widget = window.stack.currentWidget()
        texts = [lab.text() for lab in widget.findChildren(QLabel)]
        names = [b.property("crawl_name") for b in widget.findChildren(object) if hasattr(b, "property")]
        return texts, names
    finally:
        window.close()


def test_verdict_card_shows_audited_graphrag_decision(qapp, monkeypatch, tmp_path):
    label = _write_decision(tmp_path)
    texts, names = _verdict_texts(qapp, monkeypatch, tmp_path)
    assert "Gluten içerir (GraphRAG)" in texts
    assert any(t.startswith("GraphRAG değerlendirmesi · kayıtlardan yapay zekâ ile çıkarıldı") for t in texts)
    assert any(label.text[:30] in (n or "") for n in names)


def test_stale_decision_falls_back_to_rule_engine_card(qapp, monkeypatch, tmp_path):
    _write_decision(tmp_path, digest_ok=False)
    texts, _ = _verdict_texts(qapp, monkeypatch, tmp_path)
    assert "Gluten içerir (GraphRAG)" not in texts
    assert any(t.startswith("Kayıtlardan otomatik değerlendirme") for t in texts)


def test_show_in_graph_returns_to_product_with_profile_lit(qapp):
    from foodchain.ui.main import KioskWindow
    from foodchain.ui.star import StarView

    window = KioskWindow(800, 480)
    window.resize(800, 480)
    window.show()
    try:
        window.open_code("FC-BIS-001-A")
        qapp.processEvents()
        plain = window.stack.currentWidget().findChildren(StarView)
        assert len(plain) == 1 and not plain[0].any_lit
        window.show_verdict("gluten")
        window.show_graph("gluten")
        qapp.processEvents()
        assert window.selected_profile == "gluten"
        views = window.stack.currentWidget().findChildren(StarView)
        assert len(views) == 1 and views[0].any_lit
        assert any(n.title == "Alerji profili" for n in views[0].nodes)
    finally:
        window.close()


def test_more_node_lists_hidden_documents_too(qapp):
    from foodchain.ui.main import KioskWindow
    from foodchain.ui.star import StarNode

    window = KioskWindow(800, 480)
    window.resize(800, 480)
    window.show()
    try:
        window.open_code("FC-BIS-001-A")
        before = window.stack.currentWidget()
        evidence = window.passport["evidence"][0]["id"]
        window.open_star_more([StarNode(f"doc:{evidence}", "Belge", "", "document", (), evidence)])
        qapp.processEvents()
        assert window.stack.currentWidget() is not before
    finally:
        window.close()


def test_nano_serial_protocol_over_a_pty(qapp):
    """Kiosk -> Nano commands arrive as single bytes; a 'BTN' line (split across reads) fires the button."""
    import pty

    from foodchain.ui.hardware import Nano

    master, slave = pty.openpty()
    nano = Nano(os.ttyname(slave))
    presses = []
    nano.button.connect(lambda: presses.append(1))
    nano.send(b"S")
    assert os.read(master, 8) == b"S"
    os.write(master, b"BT")
    for _ in range(20):
        qapp.processEvents()
    os.write(master, b"N\r\nnoise\n")
    for _ in range(20):
        qapp.processEvents()
    assert presses == [1]
    nano.close()
    os.close(master)
    os.close(slave)
    Nano(None).send(b"R")  # no hardware: silently does nothing

    master, slave = pty.openpty()  # plugged in after start: the next send connects
    late = Nano(None, find=lambda: os.ttyname(slave))
    late.send(b"R")
    assert os.read(master, 8) == b"R"
    late.close()
    os.close(master)
    os.close(slave)


def test_spoken_summary_is_name_and_dangers_only(passport):
    from foodchain import analysis
    from foodchain.ui.hardware import summary_text

    text = summary_text(passport["product"], analysis.allergen_overview(passport["lot_id"]), str.capitalize)
    assert text.startswith(passport["product"]["name"]) and "İçerir: Gluten" in text and "tarih" not in text
