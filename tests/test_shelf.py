"""Shelf dataset (16 products for the physical shelf) and halal certificate states."""
import json
from datetime import date

import pytest

from foodchain.shelf import MATERIALS, SPECS, build
from foodchain.ui.data import halal_status


@pytest.fixture(scope="module")
def shelf():
    return build()


def test_shelf_is_deterministic_and_matches_committed_file(shelf):
    from foodchain.shelf import OUTPUT
    assert json.dumps(build(), sort_keys=True) == json.dumps(shelf, sort_keys=True)
    assert json.loads(OUTPUT.read_text(encoding="utf-8")) == shelf, "data/shelf.json eskimiş: python -m foodchain.shelf"


def test_sixteen_products_each_with_one_scannable_lot_and_resolving_graph(shelf):
    products = [p for p in shelf["products"] if p.get("shelf_demo")]
    assert len(products) == 16
    ids = {n["id"] for n in shelf["nodes"]}
    lots = {n["product_id"] for n in shelf["nodes"] if n["type"] == "finished_lot"}
    assert {p["id"] for p in products} <= lots
    evidence = {e["id"] for e in shelf["evidence"]}
    for edge in shelf["edges"]:
        assert edge["from"] in ids and edge["to"] in ids, edge
        assert edge["source_id"] in evidence, edge
    assert len(ids) == len(shelf["nodes"])


def test_declared_allergens_cover_every_traced_allergenic_material():
    for spec in SPECS:
        traced = {a for key in spec.traced for a in MATERIALS[key].allergens}
        assert traced <= set(spec.warnings), (spec.id, traced - set(spec.warnings))
        assert not set(spec.may_contain) & set(spec.warnings), spec.id


def test_halal_states_are_never_upgraded(shelf):
    certs = {c["id"]: c for c in shelf["certificates"]}
    products = {p["id"]: p for p in shelf["products"]}
    today = date(2026, 12, 3)
    state = {pid: halal_status(p, certs.get(p.get("halal_certificate_id") or ""), today)["status"]
             for pid, p in products.items() if p.get("shelf_demo")}
    assert state["PNR-001"] == "expired"
    assert state["CIK-001"] == "out_of_scope"
    assert state["CPS-003"] == "none"
    assert state["SUT-001"] == "valid"
    assert halal_status(products["SUT-001"], certs["HLL-SUT-001"], date(2027, 2, 10))["status"] == "expiring"
