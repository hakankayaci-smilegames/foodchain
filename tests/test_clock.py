"""Demo reference date: the kiosk, the GraphRAG context and the rule engine share one fixed 'today'."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
import json
from foodchain import clock, analysis
from foodchain import app as store
product = store.one_record("products", "PNR-001")
print(json.dumps({"today": clock.today().isoformat(),
                  "halal": analysis.product_halal(product)["status"]}))
"""


def _run(**env_extra):
    env = {k: v for k, v in os.environ.items() if k != "FOODCHAIN_TODAY"}
    env.update(PYTHONPATH=str(ROOT / "src"), FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"), **env_extra)
    out = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_dataset_reference_date():
    assert _run()["today"] == "2026-12-03"


def test_env_override_wins():
    assert _run(FOODCHAIN_TODAY="2027-03-01")["today"] == "2027-03-01"


def test_rule_engine_uses_reference_date():
    # cheese certificate is expired on the reference date; far in the past it would still be valid
    assert _run()["halal"] == "expired"
    assert _run(FOODCHAIN_TODAY="2026-01-15")["halal"] == "valid"
