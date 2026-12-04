"""Provider-agnostic batch jobs: export -> answers (subagents or API) -> import with validation and audit."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
import json
from foodchain import analysis
from foodchain.rag import batch, cache
from foodchain.rag.context import build_packet

batch.export("decision", "t1", lots=["CIK-001-A"])
jobs = {j.job_id: j for j in batch.load_jobs("t1")}
job = jobs["CIK-001-A|nuts"]
p = build_packet("CIK-001-A", "nuts")
line = next(f.id for f in p.facts if f.kind == "line")
cleaning = next(f.id for f in p.facts if f.kind == "cleaning")
good = {"level": "possible", "headline": "Fındık bulaşma ihtimali var",
        "sentences": [{"text": "Aynı hatta 5 Kasım 2026 tarihinde fındıklı gofret üretilmiş, bu yüzden bulaşma ihtimali var.", "cites": [line]},
                      {"text": "Aradaki temizlik yalnız gözle kontrol edilmiş.", "cites": [cleaning]}],
        "evidence": [line, cleaning]}
wrong_level = dict(good, level="no_finding")
batch.put("t1", {"CIK-001-A|nuts": good, "CIK-001-A|milk": wrong_level,
                 "CIK-001-A|gluten": "bu json değil", "CIK-001-A|egg": {"level": "maybe", "headline": "x", "sentences": []},
                 "CIK-001-A|peanut": dict(good, level="no_finding", evidence=["F999"])}, producer="test")
batch.put("t1", {"CIK-001-A|halal": {"level": "unverified", "headline": 5, "sentences": [{"text": "x", "cites": 5}]},
                 "CIK-001-A|diabetes": dict(good, level="info", headline="Kesinlikle güvenli, yiyebilirsiniz")},
          producer="test")
before = len(batch.pending("t1"))
summary = batch.import_run("t1")
entries = cache.load()["entries"]
print(json.dumps({
  "user_has_rule": "KURAL MOTORU KARARI" in job.user or "Kural motoru kararı" in job.user,
  "meta_rule": job.meta.get("rule_level"), "jobs": len(jobs), "pending_after_put": before,
  "summary": summary,
  "nuts": {k: entries["CIK-001-A|nuts"].get(k) for k in ("valid", "level", "headline", "evidence", "provider")},
  "nuts_meta": entries["CIK-001-A|nuts"]["fact_meta"].get(line),
  "unit_meta": entries["CIK-001-A|nuts"]["fact_meta"].get("C1"),
  "report_meta": entries["CIK-001-A|nuts"]["fact_meta"].get("R1"),
  "milk_valid": entries["CIK-001-A|milk"]["valid"], "milk_audit": entries["CIK-001-A|milk"]["audit"],
  "lookup_nuts": cache.lookup("CIK-001-A", "nuts") is not None,
  "lookup_milk": cache.lookup("CIK-001-A", "milk") is not None,
}))
"""


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("batch")
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"),
               FOODCHAIN_BATCH_DIR=str(tmp / "batch"), FOODCHAIN_ANSWERS_DIR=str(tmp / "answers"),
               FOODCHAIN_DB=str(tmp / "shelf.sqlite3"))
    out = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_export_hides_rule_verdict(result):
    assert result["jobs"] == 8
    assert not result["user_has_rule"]
    assert result["meta_rule"] == "possible"


def test_only_missing_jobs_stay_pending(result):
    assert result["pending_after_put"] == 1   # 8 jobs, 7 answered


def test_import_accepts_agreeing_decision(result):
    nuts = result["nuts"]
    assert nuts["valid"] is True and nuts["level"] == "possible"
    assert nuts["headline"] == "Fındık bulaşma ihtimali var"
    assert nuts["provider"] == "test"
    assert result["nuts_meta"]["kind"] == "line" and result["nuts_meta"]["source_id"]
    assert result["lookup_nuts"]
    assert result["unit_meta"]["kind"] == "document" and result["unit_meta"]["source_id"].startswith("EV-")
    assert result["report_meta"]["kind"] == "community" and result["report_meta"]["title"]


def test_import_rejects_level_disagreement(result):
    assert result["milk_valid"] is False
    assert result["milk_audit"] == {"rule_level": "contains", "agree": False}
    assert result["summary"]["rejected_by_rule"]["audit_disagreement"] >= 1
    assert not result["lookup_milk"]


def test_import_survives_garbage(result):
    rules = result["summary"]["rejected_by_rule"]
    assert rules.get("bad_json") == 1
    assert rules.get("bad_level") == 1
    assert rules.get("unknown_evidence") == 1
    assert result["summary"]["valid"] == 1
    assert rules.get("bad_shape") == 1                     # malformed types: rejected, the run goes on


def test_headline_is_checked_for_forbidden_claims(result):
    assert result["summary"]["rejected_by_rule"].get("forbidden_claim", 0) >= 1
