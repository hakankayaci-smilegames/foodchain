"""Analysis engine on the shelf dataset. Expectations come from the scenarios designed in
foodchain.shelf (line order, cleaning policy, claims, certificates), not from engine output."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
import json
from datetime import date
from foodchain.analysis import PROFILES, allergen_overview, evidence_index, verdict
from foodchain import app as store
T = date(2026, 12, 3)
lots = sorted(n["id"] for n in store.all_records("nodes") if n["type"] == "finished_lot")
out = {"verdicts": {}, "index": {}, "overview": {}}
for lot in lots:
    for profile in PROFILES:
        v = verdict(lot, profile, T)
        out["verdicts"][f"{lot}|{profile}"] = {"level": v.level, "headline": v.headline, "text": v.text,
            "evidence": [[e.status, e.title, e.detail] for e in v.evidence]}
    out["index"][lot] = evidence_index(lot, T)
    out["overview"][lot] = allergen_overview(lot)
print(json.dumps(out, ensure_ascii=False))
"""


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    db = tmp_path_factory.mktemp("analysis") / "shelf.sqlite3"
    env = dict(os.environ, FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"), FOODCHAIN_DB=str(db))
    out = subprocess.run([sys.executable, "-c", SCRIPT], env=env, cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def v(result, lot, profile):
    return result["verdicts"][f"{lot}|{profile}"]


def test_unverified_gluten_free_claim_on_line_shared_with_wheat(result):
    corn = v(result, "CPS-002-A", "gluten")
    assert corn["level"] == "possible"
    titles = " ".join(e[1] for e in corn["evidence"])
    assert "glutensiz" in titles and "Kumbel Acı Biberli" in titles
    assert any(e[0] == "missing" and "analiz" in e[1].lower() for e in corn["evidence"])
    assert "temizliği yok" in corn["text"]


def test_validated_cleaning_does_not_raise_but_visual_cleaning_does(result):
    # LRV-HAT-1: soy cream biscuit ran before petit beurre, cleaning verified by swab.
    petibor = v(result, "BIS-004-A", "nuts")
    assert petibor["level"] == "no_finding"
    soy = [e for e in result["verdicts"]["BIS-004-A|gluten"]["evidence"]]
    assert soy  # gluten is declared anyway
    # LRV-HAT-2: hazelnut wafer ran before chocolate, cleaning only visually checked.
    choc = v(result, "CIK-001-A", "nuts")
    assert choc["level"] == "possible"
    assert any("gözle" in e[2] for e in choc["evidence"])


def test_declared_and_traced_allergens_are_contains(result):
    assert v(result, "GOF-001-A", "nuts")["level"] == "contains"
    assert v(result, "SUT-001-A", "milk")["level"] == "contains"
    assert v(result, "BIS-001-A", "gluten")["level"] == "contains"
    assert v(result, "CPS-001-A", "gluten")["level"] == "no_finding"


def test_no_finding_never_reads_as_safe(result):
    allowed = {"contains", "possible", "unverified", "no_finding", "certified", "info"}
    for key, item in result["verdicts"].items():
        assert item["level"] in allowed, key
        assert "güvenli" not in (item["headline"] + item["text"]).lower(), key
        if item["level"] == "no_finding":
            assert "kanıtı değildir" in item["text"], key


def test_halal_states(result):
    assert v(result, "SUT-001-A", "halal")["level"] == "certified"
    assert v(result, "PNR-001-A", "halal")["headline"] == "Helal belgesinin süresi dolmuş"
    assert v(result, "CIK-001-A", "halal")["headline"] == "Ürün helal belgesi kapsamında değil"
    none = v(result, "CPS-003-A", "halal")
    assert none["level"] == "unverified" and "anlamına gelmez" in none["text"]


def test_incomplete_declaration_is_one_gap(result):
    assert result["overview"]["BIS-003-A"]["unverified"] == ["alerjen beyanı"]
    assert v(result, "BIS-003-A", "egg")["level"] == "unverified"


def test_evidence_index_weights_and_bounds(result):
    for lot, index in result["index"].items():
        assert [p["max"] for p in index["parts"]] == [25, 30, 20, 15, 10], lot
        assert 0 <= index["score"] <= 100 and index["score"] == sum(p["points"] for p in index["parts"])
    assert result["index"]["SUT-001-A"]["score"] == 100      # origin, 2 lab params, valid cert, docs, delivery
    assert result["index"]["PNR-001-A"]["score"] < result["index"]["YOG-001-A"]["score"]  # expired cert
    assert result["index"]["BIS-001-A"]["parts"][0]["points"] < 25  # milk powder origin undocumented
