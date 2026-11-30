"""Large synthetic catalog: determinism, integrity checks and independent scenario answers."""
import json
import os
import subprocess
import sys
from pathlib import Path

import networkx as nx
import pytest

from foodchain.catalog_gen import MATERIALS, Params, content_sha256, generate, validate
from foodchain.domain import RiskCaseRecord
from foodchain.risk import calculate_impact

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def large():
    return generate(Params())


def _graph(data: dict) -> nx.MultiDiGraph:
    g = nx.MultiDiGraph()
    for node in data["nodes"]:
        g.add_node(node["id"], **node)
    for edge in data["edges"]:
        g.add_edge(edge["from"], edge["to"], **edge)
    return g


def test_generation_is_deterministic_and_seed_sensitive():
    small = Params(products=14, lots_per_product=3)
    first, second = generate(small), generate(small)
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    other = generate(Params(seed=7, products=14, lots_per_product=3))
    assert other["dataset"]["generator"]["content_sha256"] != first["dataset"]["generator"]["content_sha256"]


def test_default_catalog_meets_working_targets_and_validates(large):
    counts = large["dataset"]["generator"]["counts"]
    assert counts["generated_products"] >= 60 and counts["families"] >= 6
    assert counts["finished_lots"] >= 300 and counts["brands"] >= 8
    assert validate(large) == []
    lot_ids = [n["id"] for n in large["nodes"] if n["type"] == "finished_lot"]
    assert len(lot_ids) == len(set(lot_ids))
    for product in large["products"]:
        assert product["synthetic"] and product["brand_name"] and product["manufacturer_id"]
        assert product["product_description"]


def test_validator_rejects_broken_references(large):
    broken = json.loads(json.dumps(large))
    broken["edges"].append({"from": "YOK-1", "to": broken["nodes"][0]["id"], "kind": "x", "source_id": "EV-UN-01"})
    broken["nodes"].append(dict(broken["nodes"][0]))
    errors = validate(broken)
    assert any("kenar çözülmüyor" in e for e in errors)
    assert any("yinelenen kimlik" in e for e in errors)
    assert any("content_sha256" in e for e in errors)
    tampered = json.loads(json.dumps(large))
    tampered["products"][5]["nutrition_per_100g"]["sugars_g"] = 999
    tampered["dataset"]["generator"]["content_sha256"] = content_sha256(tampered)
    assert any("besin beyanı" in e for e in validate(tampered))


def test_risk_impact_matches_generator_log_not_the_engine(large):
    g = _graph(large)
    products = large["products"]
    scenarios = [s for s in large["scenarios"] if s["kind"] == "risk_impact"]
    assert {s["case_id"] for s in scenarios} == {"RISK-SHARED-01", "RISK-SINGLE-01"}
    for scenario in scenarios:
        case = RiskCaseRecord.model_validate(next(r for r in large["risk_cases"] if r["id"] == scenario["case_id"]))
        got = {item.affected_lot_id for item in calculate_impact(case, g, products).impacts}
        assert got == set(scenario["expected_affected_lot_ids"])
        assert not got & set(scenario["negative_lot_ids"])
    shared = next(s for s in scenarios if s["case_id"] == "RISK-SHARED-01")
    single = next(s for s in scenarios if s["case_id"] == "RISK-SINGLE-01")
    assert len(shared["expected_families"]) >= 2
    assert len(single["expected_affected_lot_ids"]) == 1


def test_incomplete_allergen_labels_are_marked_not_hidden(large):
    products = {p["id"]: p for p in large["products"]}
    gaps = [s for s in large["scenarios"] if s["kind"] == "incomplete_allergen_declaration"]
    assert gaps
    for scenario in gaps:
        product = products[scenario["product_id"]]
        recipe_allergens = {a for r in product["recipe"] for a in MATERIALS[r["material"]].allergens}
        assert scenario["omitted_allergen"] in recipe_allergens
        assert scenario["omitted_allergen"] not in product["warnings"]
        assert "bilgi_yetersiz" in product["warnings"]
        assert product["allergen_declaration_status"] == "incomplete"


def test_analysis_statuses_are_distinct_and_carry_no_verdict(large):
    statuses = {a["result_status"] for a in large["analyses"]}
    assert {"quantified", "not_detected", "not_measured"} <= statuses
    assert all(a["threshold"] is None and a["threshold_basis"] == "none_defined" for a in large["analyses"])
    no_report = next(s for s in large["scenarios"] if s["kind"] == "no_analysis_report")
    assert no_report["total_lots_without_report"] > 0


SCRIPT = r"""
import json
from foodchain import app as store
from foodchain.domain import RetrievalRequest
from foodchain.graphrag import retrieve
from foodchain.kiosk_core import load_passport, normalize_qr_payload
scn = {s['kind']: s for s in store.SEED['scenarios']}
g = store.graph()
origin = scn['missing_origin']
lot = origin['affected_lot_ids'][0]
r = retrieve(RetrievalRequest(lot_id=lot, question_type='ingredient_origin', question='kaynak nedir'),
             g, store.all_records('products'), store.all_records('evidence'), store.all_records('risk_cases'), store.connect)
gap = scn['missing_evidence']
passport = load_passport('FC-' + gap['lot_id'])
conflict = scn['conflicting_analysis']
analyses = store.lot_analyses(conflict['lot_id'])
no_report = store.lot_analyses(scn['no_analysis_report']['lot_ids'][0])
shared = retrieve(RetrievalRequest(lot_id=lot, question_type='shared_facility', question='aynı hat'),
                  g, store.all_records('products'), store.all_records('evidence'), store.all_records('risk_cases'), store.connect)
print(json.dumps({
    'origin_missing': [m for m in r.missing if origin['ingredient_lot_id'] in m],
    'passport_missing': passport['missing_evidence'],
    'conflict': analyses['parameter_summary'].get(conflict['parameter']),
    'no_report': no_report['status'],
    'qr': normalize_qr_payload('FC-' + lot),
    'legacy_qr': normalize_qr_payload('FC-BIS-001-A'),
    'shared_lines': shared.facts.get('shared_lines'),
    'products_have_codes': all(p['code'] for p in store.products()),
}, ensure_ascii=False))
"""


def test_large_catalog_through_api_kiosk_and_retrieval(tmp_path, large):
    dataset = tmp_path / "large.json"
    dataset.write_text(json.dumps(large, ensure_ascii=False), encoding="utf-8")
    env = dict(os.environ, FOODCHAIN_DATASET=str(dataset), FOODCHAIN_DB=str(tmp_path / "large.sqlite3"))
    out = subprocess.run([sys.executable, "-c", SCRIPT], env=env, cwd=ROOT, capture_output=True, text=True, check=True)
    result = json.loads(out.stdout.strip().splitlines()[-1])
    assert result["origin_missing"], "kökeni belgelenmemiş girdi sessizce düşmemeli"
    gap = next(s for s in large["scenarios"] if s["kind"] == "missing_evidence")
    assert result["passport_missing"] == [gap["evidence_id"]]
    assert result["conflict"] == "conflicting"
    assert result["no_report"] == "no_report"
    assert result["qr"] and result["legacy_qr"] == "FC-BIS-001-A"
    assert result["shared_lines"]
    assert result["products_have_codes"]
