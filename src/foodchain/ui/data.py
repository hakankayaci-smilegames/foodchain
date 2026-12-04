"""Qt-free data facade for the kiosk screens (passport, node detail, questions, label/lab)."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from foodchain import app as store
from foodchain import clock
from foodchain.documents import verify_document
from foodchain.domain import RetrievalRequest
from foodchain.graphrag import retrieve
from foodchain.kiosk_core import load_passport

MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
          "Ekim", "Kasım", "Aralık"]

ALLERGEN_TEXT = {
    "gluten": "Gluten", "süt": "Süt", "fındık": "Fındık", "sert kabuklu meyve": "Sert kabuklu meyve",
    "yer fıstığı": "Yer fıstığı", "yumurta": "Yumurta", "susam": "Susam", "soya": "Soya",
    "hardal": "Hardal", "kereviz": "Kereviz", "balık": "Balık", "kabuklu": "Kabuklu deniz ürünü",
}
INCOMPLETE = "bilgi_yetersiz"

QUESTIONS = {
    "ingredient_origin": "Nereden geliyor?",
    "why_warning": "Neden uyarı var?",
    "shared_facility": "Aynı hatta ne var?",
}

ANALYSIS_STATUS = {
    "quantified": ("Ölçüldü", "ok"),
    "not_detected": ("Tespit edilmedi", "ok"),
    "not_measured": ("Ölçülmedi", "warn"),
    "conflicting": ("Raporlar çelişiyor", "alert"),
}


from foodchain.analysis import HALAL_STATUS, halal_status  # noqa: E402,F401  (re-exported for the UI)


def tr_date(value: str | None) -> str:
    if not value:
        return "—"
    try:
        d = date.fromisoformat(value[:10])
    except ValueError:
        return value
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


@dataclass
class Answer:
    question_type: str
    title: str
    text: str
    highlight: set[str]
    sources: list[dict]  # {"id", "title"}
    gaps: list[str] = field(default_factory=list)
    origin: str = "template"  # template | llm_cache


class KioskData:
    def featured_codes(self, limit: int = 3) -> list[tuple[str, str]]:
        """(scannable code, product name) shortcuts; products the dataset marks featured come first."""
        codes = store.first_lot_codes()
        products = sorted(store.all_records("products"), key=lambda p: (not p.get("featured"), p["id"]))
        return [(codes[p["id"]], p["name"]) for p in products if p["id"] in codes][:limit]

    def passport(self, code: str) -> dict:
        return load_passport(code)

    def evidence(self, evidence_id: str) -> dict | None:
        return store.one_record("evidence", evidence_id)

    def integrity(self, evidence_id: str) -> str:
        """matches_manifest | mismatch | missing (local SHA-256 manifest check; not a chain read)."""
        result = verify_document(store.connect, evidence_id)
        return "missing" if result is None else result["integrity_status"]

    def document_pages(self, evidence_id: str) -> list[Path]:
        """PNG bands of the rendered PDF (data/docs/<id>/s01.png...), or [] to show the text body."""
        base = Path(os.environ.get("FOODCHAIN_DOCS_DIR", store.ROOT / "data" / "docs"))
        return sorted((base / evidence_id).glob("s*.png"))

    def analyses(self, lot_id: str) -> dict:
        return store.lot_analyses(lot_id)

    def halal(self, product: dict, today: date | None = None) -> dict:
        return halal_status(product, store.one_record("certificates", product.get("halal_certificate_id") or "")
                            if product.get("halal_certificate_id") else None, today or clock.today())

    def answer(self, lot_id: str, question_type: str) -> Answer:
        result = retrieve(RetrievalRequest(lot_id=lot_id, question_type=question_type,
                                           question=QUESTIONS[question_type]),
                          store.graph(), store.all_records("products"), store.all_records("evidence"),
                          store.all_records("risk_cases"), store.connect)
        titles = {e["id"]: e.get("title", e["id"]) for e in store.all_records("evidence")}
        highlight = {node for path in result.graph_paths for node in path}
        sources = [{"id": eid, "title": titles.get(eid, eid)} for eid in result.evidence_ids]
        text = template_answer(question_type, result.facts, result.status)
        return Answer(question_type, QUESTIONS[question_type], text, highlight, sources,
                      gaps=[readable_gap(g) for g in result.missing])


_NODE_ID = re.compile(r"\b[A-Z]{2,}(?:-[A-Z0-9]+)+\b")


def readable_gap(text: str) -> str:
    """Swap raw node ids in retrieval notes for their short display names."""
    def name(match: re.Match) -> str:
        node = store.one_record("nodes", match.group(0))
        if not node:
            return match.group(0)
        title = node.get("label", match.group(0)).split("·")[-1].strip()
        return re.sub(r"\s+partisi\b.*$", "", title, flags=re.IGNORECASE)
    return _NODE_ID.sub(name, text)


def _join(items: list[str]) -> str:
    items = [i for i in items if i]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " ve " + items[-1]


def template_answer(question_type: str, facts: dict, status: str) -> str:
    """Deterministic answer built only from retrieval facts (used until an LLM answer is cached)."""
    name = facts.get("product_name", "Bu ürün")
    if question_type == "ingredient_origin":
        origins = [o.split("·")[-1].strip() for o in facts.get("origin_labels", [])]
        if not origins:
            return f"{name} için hammaddelerin kaynağına kadar uzanan kayıt bulunamadı."
        return (f"{name} paketindeki hammaddeler kayıtlara göre {len(origins)} kaynaktan geliyor: "
                f"{_join(origins)}. Her adım bir üretim ya da sevk belgesine bağlı.")
    if question_type == "why_warning":
        warnings = [ALLERGEN_TEXT.get(w, w) for w in facts.get("declared_warnings", []) if w != INCOMPLETE]
        text = (f"{name} etiketinde {_join(warnings).lower()} uyarısı var; çünkü tarifte bu maddeleri içeren "
                f"hammaddeler kullanıldı." if warnings else f"{name} için kayıtlı bir alerjen uyarısı yok.")
        if INCOMPLETE in facts.get("declared_warnings", []):
            text += " Alerjen beyanı eksik; bu yüzden içermediği söylenemez."
        return text + " Bu bir etiket bilgisidir, kişisel sağlık önerisi değildir."
    if question_type == "shared_facility":
        lines = facts.get("shared_lines") or facts.get("shared_facilities") or []
        others = facts.get("other_lots_on_shared_line") or facts.get("other_lots_in_shared_facility") or []
        place = _join([line.split("·")[-1].strip() for line in lines]) or "kayıtlı bir tesis"
        if not others:
            return f"{name}, {place} üzerinde üretildi. Kayıtlarda aynı yerde üretilen başka parti yok."
        names = sorted({o["label"].split("·")[0].strip() for o in others})
        shown = _join(names[:3]) + (f" ve {len(names) - 3} ürün daha" if len(names) > 3 else "")
        return (f"{name}, {place} üzerinde üretildi. Aynı yerde {len(others)} başka parti daha üretilmiş: "
                f"{shown}. Aynı hatta üretim, temas olduğu anlamına gelmez.")
    return "Bu soru için kayıt bulunamadı." if status != "retrieved_only" else ""


LLM_KIND_TITLES = {"line": "Aynı üretim hattı", "cleaning": "Hat temizliği", "absence": "Eksik kayıt",
                   "supplier": "Tedarikçi tesis", "label": "Etiket", "certificate": "Helal belgesi",
                   "analysis": "Laboratuvar analizi", "lineage": "Tedarik zinciri", "document": "Belge",
                   "community": "Topluluk raporu"}


def _short(text: str, limit: int = 64) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(",;:") + "…"


def llm_evidence(entry: dict) -> list:
    """Evidence rows for a cached GraphRAG decision: the records the model named, most important first."""
    from foodchain.analysis import Evidence

    rows = []
    meta, texts = entry.get("fact_meta", {}), entry.get("facts", {})
    for ref in entry.get("evidence", []):
        info = meta.get(ref)
        if not info or info.get("kind") == "verdict":
            continue
        kind = info.get("kind", "")
        status = {"line": "warn", "cleaning": "warn", "supplier": "warn", "absence": "missing"}.get(kind, "info")
        if kind == "label" and entry.get("level") == "contains":
            status = "alert"
        title = info.get("title") or texts.get(ref, ref)
        rows.append(Evidence(_short(title), status, LLM_KIND_TITLES.get(kind, "Kayıt"), info.get("source_id"),
                             tuple(info.get("node_ids") or ())))
    return rows
