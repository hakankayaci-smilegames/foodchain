"""A/B/C evaluation through batch jobs: same contexts as rag.evaluate, answers from any producer."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
import json
from foodchain.rag import batch
batch.export("eval", "e1")
jobs = batch.load_jobs("e1")
q01 = {j.meta["system"]: j for j in jobs if j.meta["id"] == "Q01"}
gold = {"level": "possible", "sentences": [{"text": "Aynı hatta acı biberli cips üretilmiş, temizlik kaydı yok; bulaşma ihtimali var.", "cites": []}]}
batch.put("e1", {q01["graphrag"].job_id: gold, q01["llm_only"].job_id: dict(gold, level="no_finding")}, producer="test")
summary = batch.import_run("e1")
print(json.dumps({"jobs": len(jobs), "systems": sorted(q01), "hidden": all("KURAL MOTORU" not in j.user for j in jobs),
                  "summary": summary}, ensure_ascii=False))
"""


def test_eval_jobs_score_like_evaluate(tmp_path):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"),
               FOODCHAIN_BATCH_DIR=str(tmp_path / "batch"), FOODCHAIN_EVAL_DIR=str(tmp_path / "eval"),
               FOODCHAIN_DB=str(tmp_path / "shelf.sqlite3"))
    out = subprocess.run([sys.executable, "-c", SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    r = json.loads(out.stdout.strip().splitlines()[-1])
    questions = len(json.loads((ROOT / "data/eval/questions.json").read_text(encoding="utf-8"))["questions"])
    assert r["jobs"] == questions * 3 and r["systems"] == ["classic", "graphrag", "llm_only"] and r["hidden"]
    s = r["summary"]["summary"]
    assert s["graphrag"]["answered"] == 1 and s["graphrag"]["level_accuracy"] == 1.0 and s["graphrag"]["evidence_recall"] == 1.0
    assert s["llm_only"]["level_accuracy"] == 0.0
    assert (tmp_path / "eval" / "results-e1.json").exists()
