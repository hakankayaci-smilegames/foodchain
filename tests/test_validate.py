"""Validator level_conflict rule: label statements are not denials of a possible cross-contact."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
import json
from foodchain.rag.context import build_packet
from foodchain.rag.validate import check
p = build_packet("CIK-001-A", "nuts")
fact = {}
for f in p.facts:
    fact.setdefault(f.kind, f.id)
label = [f.id for f in p.facts if f.kind == "label"]
gemini = {"sentences": [
  {"text": "Bu çikolatanın içindekiler listesinde fındık yer almıyor ancak etiketinde eser miktarda fındık içerebileceği belirtiliyor.", "cites": label},
  {"text": "Aynı üretim hattında 5 Kasım 2026 tarihinde fındık içeren Nobira Fındıklı Gofret üretilmiş.", "cites": [fact["line"]]},
  {"text": "6 Kasım 2026 tarihli hat geçiş temizliği yalnız gözle kontrol edilmiş ve bu parti için laboratuvar analiz raporu bulunmuyor.", "cites": [fact["cleaning"], fact["absence"]]}]}
denial = {"sentences": [{"text": "Bu çikolata fındık içermez.", "cites": label}]}
print(json.dumps({"gemini": sorted(check(p, gemini).rules), "denial": sorted(check(p, denial).rules),
                  "level": p.verdict["level"]}))
"""


@pytest.fixture(scope="module")
def result():
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"))
    out = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_label_negation_with_possible_is_not_conflict(result):
    assert result["level"] == "possible"
    assert "level_conflict" not in result["gemini"]


def test_plain_denial_still_conflicts(result):
    assert "level_conflict" in result["denial"]
