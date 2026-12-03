"""GraphRAG pipeline on the shelf dataset: context packets, validator, communities, cache."""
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
from foodchain.rag.context import build_packet, render
from foodchain.rag.communities import reports
from foodchain.rag.evaluate import _render_eval, context_for
from foodchain.rag.providers import OfflineProvider
from foodchain.rag.validate import check
T = date(2026, 12, 3)
p = build_packet("CIK-001-A", "nuts", "Fındık alerjim var", T)
same = build_packet("CIK-001-A", "nuts", "Fındık alerjim var", T)
ids = sorted(p.ids())
fact = {f.kind: f.id for f in p.facts}
cases = {
  "offline": OfflineProvider().answer(p),
  "uncited": {"sentences": [{"text": "Aynı hatta fındıklı gofret üretilmiş, bulaşma ihtimali var.", "cites": []}]},
  "unknown": {"sentences": [{"text": "Bulaşma ihtimali var.", "cites": ["F999"]}]},
  "forbidden": {"sentences": [{"text": "Bu ürün güvenli, bulaşma ihtimali düşük.", "cites": [fact["line"]]}]},
  "number": {"sentences": [{"text": "Bulaşma ihtimali var; 12 gün önce gofret üretilmiş.", "cites": [fact["line"]]}]},
  "conflict": {"sentences": [{"text": "Bu çikolata fındık içermez.", "cites": [fact["label"]]}]},
  "good": {"sentences": [{"text": "Aynı hatta 5 Kasım'da fındıklı gofret üretilmiş, bu yüzden bulaşma ihtimali var.", "cites": [fact["line"]]},
                         {"text": "Aradaki temizlik yalnız gözle kontrol edilmiş.", "cites": [fact["cleaning"]]}]},
}
checks = {k: sorted(check(p, v).rules) for k, v in cases.items()}
classic = _render_eval(context_for("classic", "CIK-001-A", "nuts", "Fındık alerjim var, bu çikolata uygun mu?"))
graph = _render_eval(context_for("graphrag", "CIK-001-A", "nuts", "Fındık alerjim var, bu çikolata uygun mu?"))
print(json.dumps({"digest_stable": p.digest() == same.digest(), "hops": p.graph_hops,
  "facts": [f.text for f in p.facts], "checks": checks,
  "classic_has_wafer": "Fındıklı Gofret üretildi" in classic, "graph_has_wafer": "Fındıklı Gofret üretildi" in graph,
  "graph_has_verdict": "KURAL MOTORU" in graph,
  "communities": [(r["title"], r["product_ids"]) for r in reports()]}, ensure_ascii=False))
"""


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    db = tmp_path_factory.mktemp("rag") / "shelf.sqlite3"
    env = dict(os.environ, FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"), FOODCHAIN_DB=str(db))
    out = subprocess.run([sys.executable, "-c", SCRIPT], env=env, cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_packet_walks_laterally_to_the_line_and_its_cleaning(result):
    facts = " ".join(result["facts"])
    assert "Nobira Fındıklı Gofret üretildi" in facts          # other product on the same line
    assert "yalnız gözle kontrol edildi" in facts             # the cleaning log between the runs
    assert "kapsamında değil" in facts                        # certificate state
    assert result["hops"]["lateral"] >= 3 and result["hops"]["upstream"] > 0
    assert result["digest_stable"]


def test_classic_rag_misses_the_lateral_evidence_graphrag_finds(result):
    assert not result["classic_has_wafer"] and result["graph_has_wafer"]
    assert not result["graph_has_verdict"], "değerlendirme bağlamı motor kararını gizlemeli"


def test_validator_rejects_each_failure_mode(result):
    c = result["checks"]
    assert c["offline"] == [] and c["good"] == []
    assert "uncited" in c["uncited"]
    assert "unknown_citation" in c["unknown"]
    assert "forbidden_claim" in c["forbidden"]
    assert "ungrounded_number" in c["number"]
    assert "level_conflict" in c["conflict"]


def test_communities_follow_factories_not_the_shop(result):
    titles = {title: set(products) for title, products in result["communities"]}
    kumbel = next(p for t, p in titles.items() if "Kumbel" in t)
    assert kumbel == {"CPS-001", "CPS-002", "CPS-003"}
    yelmira = next(p for t, p in titles.items() if "Yelmira" in t)
    assert {"SUT-001", "PNR-001", "YOG-001"} <= yelmira
    assert all(len(p) < 8 for p in titles.values())
