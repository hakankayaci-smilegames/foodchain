"""Follow-ups from the final review: display-time re-check, star taps, clock fallback, page bands."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _run(script: str, tmp_path: Path, **extra) -> dict:
    env = {k: v for k, v in os.environ.items() if k != "FOODCHAIN_TODAY"}
    env.update(PYTHONPATH=str(ROOT / "src"), FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"),
               FOODCHAIN_DB=str(tmp_path / "shelf.sqlite3"), **extra)
    out = subprocess.run([sys.executable, "-c", script, str(tmp_path)], cwd=ROOT, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


LOOKUP = r"""
import json, copy
from foodchain.rag import cache
c = cache.load()
entry = c["entries"]["CIK-001-A|nuts"]
forged = copy.deepcopy(c); forged["entries"]["CIK-001-A|nuts"]["level"] = "no_finding"
disagree = copy.deepcopy(c); disagree["entries"]["CIK-001-A|nuts"]["audit"]["agree"] = False
print(json.dumps({"real": cache.lookup("CIK-001-A", "nuts", c) is not None,
                  "forged": cache.lookup("CIK-001-A", "nuts", forged) is not None,
                  "disagree": cache.lookup("CIK-001-A", "nuts", disagree) is not None}))
"""


def test_lookup_rechecks_level_and_audit(tmp_path):
    r = _run(LOOKUP, tmp_path)
    assert r == {"real": True, "forged": False, "disagree": False}


STAR = r"""
import json
from foodchain.ui.star import star_nodes
shown, more = star_nodes("CIK-001-A", "nuts", max_nodes=20)
other = [n for n in shown + more if n.title == "Aynı hatta"]
print(json.dumps({"evidence": [n.evidence_id for n in other]}))
"""


def test_same_line_node_opens_the_other_lots_record(tmp_path):
    r = _run(STAR, tmp_path)
    assert r["evidence"] and all(e and e.startswith("EV-") for e in r["evidence"])


CLOCK = r"""
import json
from foodchain import clock
print(json.dumps({"today": clock.today().isoformat()}))
"""


def test_malformed_today_falls_back_to_reference_date(tmp_path):
    assert _run(CLOCK, tmp_path, FOODCHAIN_TODAY="03-12-2026")["today"] == "2026-12-03"


BANDS = r"""
import json, sys
from pathlib import Path
from PIL import Image
from foodchain.docgen import pdf
out = Path(sys.argv[1])
(out / "EV-GONE").mkdir(); (out / "EV-GONE" / "s01.png").write_bytes(b"x")
count = pdf.render_all(out, dpi=60, only=["EV-CIK-001-A", "EV-NOT-GENERATED"])
bands = sorted((out / "EV-CIK-001-A").glob("s*.png"))
def stamped(path):
    im = Image.open(path).convert("RGB"); w, h = im.size
    strip = im.crop((0, int(h * 0.85), w, h))
    return any(r > 140 and g < 80 and b < 80 for r, g, b in strip.getdata())
print(json.dumps({"count": count, "bands": len(bands), "stamped": [stamped(b) for b in bands],
                  "stale_removed": not (out / "EV-GONE").exists()}))
"""


def test_every_band_carries_the_synthetic_mark_and_stale_pages_go(tmp_path):
    pytest.importorskip("reportlab")
    r = _run(BANDS, tmp_path)
    assert r["count"] == 1 and r["bands"] >= 2 and all(r["stamped"])
    assert r["stale_removed"]
