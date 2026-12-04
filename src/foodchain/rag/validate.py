"""Grounding checks for LLM answers. An answer is shown only if every sentence passes.

Rules (each failure is reported by name so the evaluation can count them):
  uncited          a sentence cites nothing
  unknown_citation a cited id is not in the packet
  ungrounded_number a number in the sentence does not occur in the text it cites
  forbidden_claim  safety / medical-advice wording ("güvenli", "yiyebilirsiniz", ...)
  level_conflict   wording contradicts the rule-engine level (e.g. "içermez" when level=contains)
  unknown_allergen an allergen named in the answer appears nowhere in the packet
  too_long         more than MAX_SENTENCES sentences or MAX_CHARS characters
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from foodchain.rag.context import Packet, render

MAX_SENTENCES = 4
MAX_CHARS = 520

FORBIDDEN = ("güvenli", "güvenle", "risk yok", "risksiz", "yiyebilirsiniz", "tüketebilirsiniz", "kesinlikle",
             "sorun yok", "zararsız", "endişe etmeyin", "doktor", "tedavi")
NEGATIONS = ("içermez", "içermiyor", "bulunmaz", "bulunmuyor", "yoktur", "yer almıyor", "yer almaz")
POSSIBLE_WORDS = ("ihtimal", "olasılı", "bulaş", "içerebil", "temas")
# A negative sentence that names its source (a label list, a record) reports that source; it is not a denial.
SOURCE_WORDS = ("analiz", "rapor", "kayıt", "belge", "beyan", "içindekiler", "liste", "etiket")
ALLERGENS = ("gluten", "süt", "fındık", "badem", "ceviz", "yer fıstığı", "yumurta", "susam", "soya", "hardal",
             "kereviz", "balık")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")


@dataclass
class Sentence:
    text: str
    cites: list[str]


@dataclass
class Check:
    ok: bool
    sentences: list[Sentence]
    errors: list[tuple[str, str]] = field(default_factory=list)   # (rule, detail)

    @property
    def rules(self) -> set[str]:
        return {rule for rule, _ in self.errors}


def _numbers(text: str) -> set[str]:
    return {n.replace(",", ".") for n in _NUMBER.findall(text)}


def parse(raw: dict) -> list[Sentence]:
    items = raw.get("sentences") if isinstance(raw, dict) else None
    if not isinstance(items, list):
        return []
    out = []
    for item in items:
        if isinstance(item, dict) and isinstance(item.get("text"), str):
            raw_cites = item.get("cites", [])
            raw_cites = raw_cites if isinstance(raw_cites, list) else []   # malformed cites -> uncited
            cites = [str(c).strip("[] ") for c in raw_cites if str(c).strip()]
            out.append(Sentence(item["text"].strip(), cites))
    return out


def check(packet: Packet, raw: dict) -> Check:
    sentences = parse(raw)
    errors: list[tuple[str, str]] = []
    if not sentences:
        return Check(False, [], [("empty", "cevap cümlesi yok")])
    sources = {f.id: f.text for f in packet.facts}
    sources |= {u.id: u.text for u in packet.units}
    sources |= {r["id"]: r["summary"] for r in packet.reports}
    whole = render(packet).lower()
    level = packet.verdict["level"]
    if len(sentences) > MAX_SENTENCES or sum(len(s.text) for s in sentences) > MAX_CHARS:
        errors.append(("too_long", f"{len(sentences)} cümle"))
    said_possible = False
    for s in sentences:
        low = s.text.lower()
        if not s.cites:
            errors.append(("uncited", s.text))
        unknown = [c for c in s.cites if c not in sources]
        if unknown:
            errors.append(("unknown_citation", ", ".join(unknown)))
        cited_text = " ".join(sources.get(c, "") for c in s.cites)
        missing_numbers = _numbers(s.text) - _numbers(cited_text)
        if missing_numbers:
            errors.append(("ungrounded_number", f"{sorted(missing_numbers)} :: {s.text}"))
        for word in FORBIDDEN:
            if word in low:
                errors.append(("forbidden_claim", word))
        if level in ("contains", "possible") and any(n in low for n in NEGATIONS) and not any(
                w in low for w in SOURCE_WORDS + POSSIBLE_WORDS):
            errors.append(("level_conflict", s.text))
        for allergen in ALLERGENS:
            if allergen in low and allergen not in whole:
                errors.append(("unknown_allergen", allergen))
        said_possible = said_possible or any(w in low for w in POSSIBLE_WORDS)
    if level == "possible" and not said_possible:
        errors.append(("level_conflict", "bulaşma ihtimali söylenmemiş"))
    return Check(not errors, sentences, errors)
