"""Star graph (reference image): product + lot in the centre, the records around it, coloured by category."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
import json
from foodchain.ui.star import star_nodes
def dump(lot, profile, n=8):
    shown, more = star_nodes(lot, profile, max_nodes=n)
    return {"shown": [[s.title, s.category, s.lit] for s in shown], "more": len(more)}
print(json.dumps({"nuts": dump("CIK-001-A", "nuts"), "plain": dump("CIK-001-A", None),
                  "small": dump("CIK-001-A", None, n=3), "milk": dump("SUT-001-A", "milk"),
                  "plain_milk": dump("SUT-001-A", None), "plain_crisps": dump("CPS-001-A", None),
                  "plain_ids": [n.id for n in star_nodes("CIK-001-A", None)[0] if n.category == "risk"]}, ensure_ascii=False))
"""


@pytest.fixture(scope="module")
def result():
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"))
    out = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


CATEGORIES = {"ingredient", "org", "document", "risk", "production"}


def test_profile_adds_risk_and_profile_nodes(result):
    shown = result["nuts"]["shown"]
    titles = [s[0] for s in shown]
    assert len(shown) <= 8 and {s[1] for s in shown} <= CATEGORIES
    assert "Alerji profili" in titles
    assert any(s[1] == "risk" and "Fındık" in s[0] for s in shown)
    assert "Üretim hattı" in titles
    assert any(s[2] for s in shown)          # the decision's evidence is lit


def test_no_profile_shows_the_product_history(result):
    titles = [s[0] for s in result["plain"]["shown"]]
    assert "Üretici" in titles and "Market" in titles and "Alerji profili" not in titles
    assert not any(s[2] for s in result["plain"]["shown"])


def test_overflow_goes_to_more(result):
    assert len(result["small"]["shown"]) == 3 and result["small"]["more"] >= 1


def test_contains_level_names_the_allergen(result):
    assert any(s[1] == "risk" and s[0] == "Süt alerjeni" for s in result["milk"]["shown"])


def test_default_view_shows_the_main_health_risks(result):
    risks = [s[0] for s in result["plain"]["shown"] if s[1] == "risk"]
    assert risks == ["Süt alerjeni", "Gluten bulaşması"]        # strongest first, at most two
    assert result["plain_ids"] == ["risk:milk", "risk:gluten"]   # tap opens that profile's card
    assert [s[0] for s in result["plain_milk"]["shown"] if s[1] == "risk"] == ["Süt alerjeni"]


def test_no_finding_product_has_no_red_node(result):
    assert not [s for s in result["plain_crisps"]["shown"] if s[1] == "risk"]
