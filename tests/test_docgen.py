"""Document skeletons: fixed facts + deterministic decor; generated content may not invent numbers or codes."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = r"""
import json, sys
from foodchain import app as store
from foodchain.docgen import skeleton as sk
from foodchain.docgen.text import content_text
ids = [e["id"] for e in store.all_records("evidence")]
kinds = {i: sk.skeleton(i)["kind"] for i in ids}
a, b = sk.skeleton("EV-SEVK-CIK-001-A"), sk.skeleton("EV-SEVK-CIK-001-A")
ok_content = {"title": a["title"], "sections": [{"heading": "Sevkiyat", "paragraphs": [
    "CIK-001-A partisinden 600 paket 9 Kasım 2026 tarihinde teslim edilmiştir."]}],
    "table": {"columns": ["Parti", "Miktar"], "rows": [["CIK-001-A", "600 paket"]]}, "notes": [], "signatory_role": "Sevkiyat sorumlusu"}
bad_number = json.loads(json.dumps(ok_content)); bad_number["sections"][0]["paragraphs"].append("Araç sıcaklığı 17,4 °C ölçülmüştür.")
bad_code = json.loads(json.dumps(ok_content)); bad_code["table"]["rows"].append(["BIS-999-Z", "600 paket"])
bad_shape = json.loads(json.dumps(ok_content)); bad_shape["sections"][0]["heading"] = None; bad_shape["notes"] = [7]
claim = json.loads(json.dumps(ok_content)); claim["title"] = "Ürün güvenlidir, kesinlikle risk yok"
merged = store.one_record("evidence", "EV-HM-KAKAO-LRV")
print(json.dumps({"n": len(ids), "kinds": kinds, "same": a == b, "decor": a["decor"],
                  "ok": sk.check_content(a, ok_content), "bad_number": sk.check_content(a, bad_number),
                  "bad_code": sk.check_content(a, bad_code),
                  "bad_shape": sk.check_content(a, bad_shape), "claim": sk.check_content(a, claim),
                  "merged_body": merged["body"], "merged_source": merged.get("source_body", ""),
                  "expected_body": content_text(json.load(open(sys.argv[1]))["documents"]["EV-HM-KAKAO-LRV"]["content"]),
                  "skeleton_uses_source": "HM-KAKAO-LRV" in json.dumps(sk.skeleton("EV-HM-KAKAO-LRV"), ensure_ascii=False)}))
"""

DOCS = {"dataset": "foodatlas-shelf-v1", "documents": {"EV-HM-KAKAO-LRV": {"skeleton": {}, "content": {
    "title": "Hammadde Kabul Kaydı", "sections": [{"heading": "Kabul", "paragraphs": ["Kakao partisi kabul edildi."]}],
    "table": {"columns": ["Alan", "Değer"], "rows": [["Miktar", "1200 kg"]]}, "notes": ["Sentetik."],
    "signatory_role": "Kalite sorumlusu"}}}}


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("docgen")
    docs = tmp / "docs.json"
    docs.write_text(json.dumps(DOCS, ensure_ascii=False), encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"),
               FOODCHAIN_DOCUMENTS=str(docs), FOODCHAIN_DB=str(tmp / "shelf.sqlite3"))
    out = subprocess.run([sys.executable, "-c", SCRIPT, str(docs)], cwd=ROOT, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


KINDS = {"raw_material_receipt", "production_record", "line_cleaning", "lab_report", "halal_certificate",
         "shipment", "facility_record"}


def test_every_evidence_gets_a_kind(result):
    assert len(result["kinds"]) == result["n"] == 83
    assert set(result["kinds"].values()) <= KINDS
    assert result["kinds"]["EV-SEVK-CIK-001-A"] == "shipment"
    assert result["kinds"]["EV-TMZ-LRV-HAT-2-01"] == "line_cleaning"
    assert result["kinds"]["EV-RAP-GOF-001-A-1"] == "lab_report"
    assert result["kinds"]["EV-HLL-CIK-001"] == "halal_certificate"
    assert result["kinds"]["EV-UN-01"] == "raw_material_receipt"
    assert result["kinds"]["EV-CIK-001-A"] == "production_record"
    assert result["kinds"]["EV-FAB-LRV"] == "facility_record"


def test_decor_is_deterministic(result):
    assert result["same"]
    assert result["decor"]


def test_check_content_rejects_invented_values(result):
    assert result["ok"] == []
    assert any("17,4" in e or "17.4" in e for e in result["bad_number"])
    assert any("BIS-999-Z" in e for e in result["bad_code"])


def test_check_content_rejects_wrong_types_and_forbidden_claims(result):
    assert any(e.startswith("biçim") for e in result["bad_shape"])
    assert any("yasak" in e for e in result["claim"])


def test_generated_content_becomes_evidence_body(result):
    assert result["merged_body"] == result["expected_body"]
    assert "HM-KAKAO-LRV" in result["merged_source"]
    assert result["skeleton_uses_source"]


BATCH_SCRIPT = r"""
import json, os
from pathlib import Path
from foodchain.rag import batch
from foodchain.docgen import skeleton as sk
batch.export("document", "d1", lots=["EV-SEVK-CIK-001-A", "EV-TMZ-LRV-HAT-2-01"])
jobs = {j.job_id: j for j in batch.load_jobs("d1")}
skel = sk.skeleton("EV-SEVK-CIK-001-A")
good = {"title": "Sevk İrsaliyesi", "sections": [{"heading": "Sevkiyat", "paragraphs": ["CIK-001-A partisinden 600 paket gönderilmiştir."]}],
        "table": {"columns": ["Parti", "Miktar"], "rows": [["CIK-001-A", "600"]]}, "notes": [], "signatory_role": "Sevk sorumlusu"}
bad = dict(good, sections=[{"heading": "Temizlik", "paragraphs": ["Swab testi 3,2 µg/kg çıktı."]}])
batch.put("d1", {"EV-SEVK-CIK-001-A": good, "EV-TMZ-LRV-HAT-2-01": bad}, producer="test")
summary = batch.import_run("d1")
docs = json.loads(Path(os.environ["FOODCHAIN_DOCUMENTS"]).read_text(encoding="utf-8"))["documents"]
print(json.dumps({"jobs": sorted(jobs), "skeleton_in_user": skel["document_no"] in jobs["EV-SEVK-CIK-001-A"].user,
                  "summary": summary, "stored": sorted(docs), "kind": docs["EV-SEVK-CIK-001-A"]["skeleton"]["kind"]}))
"""


def test_document_jobs_round_trip(tmp_path):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"),
               FOODCHAIN_DOCUMENTS=str(tmp_path / "docs.json"), FOODCHAIN_DB=str(tmp_path / "shelf.sqlite3"),
               FOODCHAIN_BATCH_DIR=str(tmp_path / "batch"))
    out = subprocess.run([sys.executable, "-c", BATCH_SCRIPT], cwd=ROOT, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    r = json.loads(out.stdout.strip().splitlines()[-1])
    assert r["jobs"] == ["EV-SEVK-CIK-001-A", "EV-TMZ-LRV-HAT-2-01"]
    assert r["skeleton_in_user"]
    assert r["summary"]["valid"] == 1 and r["summary"]["rejected"] == ["EV-TMZ-LRV-HAT-2-01"]
    assert r["stored"] == ["EV-SEVK-CIK-001-A"] and r["kind"] == "shipment"


PDF_SCRIPT = r"""
import json, sys
from pathlib import Path
from foodchain.docgen import pdf
out = Path(sys.argv[1])
path = pdf.render_pdf("EV-HM-KAKAO-LRV", out / "EV-HM-KAKAO-LRV.pdf")
pages = pdf.rasterize(path, out / "EV-HM-KAKAO-LRV", dpi=60)
print(json.dumps({"pdf": str(path), "pages": [str(p) for p in pages]}))
"""


def test_pdf_has_footer_and_turkish_glyphs(tmp_path):
    docs = tmp_path / "docs.json"
    content = dict(DOCS["documents"]["EV-HM-KAKAO-LRV"]["content"],
                   sections=[{"heading": "İşleme ve Kabul", "paragraphs": ["Kakao partisi işlenip kabul edildi; ağırlık ölçüldü."]}])
    docs.write_text(json.dumps({"documents": {"EV-HM-KAKAO-LRV": {"skeleton": {}, "content": content}}}, ensure_ascii=False),
                    encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), FOODCHAIN_DATASET=str(ROOT / "data/shelf.json"),
               FOODCHAIN_DOCUMENTS=str(docs), FOODCHAIN_DB=str(tmp_path / "shelf.sqlite3"))
    out = subprocess.run([sys.executable, "-c", PDF_SCRIPT, str(tmp_path)], cwd=ROOT, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    r = json.loads(out.stdout.strip().splitlines()[-1])
    text = subprocess.run(["pdftotext", "-layout", r["pdf"], "-"], capture_output=True, text=True, check=True).stdout
    assert "SENTETİK ÖRNEK BELGE" in text and "TÜBİTAK 2204-A" in text
    assert "İşleme ve Kabul" in text and "ağırlık" in text
    assert r["pages"] and all(Path(p).exists() and p.endswith(".png") for p in r["pages"])
