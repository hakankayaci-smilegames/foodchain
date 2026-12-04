"""Compare three ways of answering the same consumer questions (report results section).

    A  llm_only   the model sees only the product label (name, ingredients, allergen statements)
    B  classic    + the k document chunks most similar to the question, from the whole corpus
    C  graphrag   + graph-scoped facts (upstream, lateral line/cleaning/supplier, certificate),
                    community reports and graph-scoped chunks

The rule-engine verdict is *removed* from every context here: the model must infer the level
itself, so the score measures what each context lets a model work out.

Metrics per system: level accuracy, key-evidence recall (must_mention), grounded answers
(validator pass rate), forbidden-claim count. Run:

    FOODCHAIN_DATASET=data/shelf.json FOODCHAIN_LLM=anthropic uv run python -m foodchain.rag.evaluate
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import replace
from pathlib import Path

from foodchain import app as store
from foodchain import clock
from foodchain.documents import search_chunks
from foodchain.rag.context import Packet, TextUnit, build_packet, render
from foodchain.rag.providers import SYSTEM_PROMPT, ProviderError, _extract_json, get_provider
from foodchain.rag.validate import FORBIDDEN, check

ROOT = Path(__file__).resolve().parents[3]
QUESTIONS = ROOT / "data" / "eval" / "questions.json"
SYSTEMS = ("llm_only", "classic", "graphrag")

EVAL_PROMPT = SYSTEM_PROMPT.replace(
    "2. KURAL MOTORU KARARI değiştirilemez. Onu açıkla; daha iyimser ya da daha kötümser bir sonuç çıkarma.",
    "2. Kararı sen ver: 'level' alanına contains (içerir), possible (bulaşma ihtimali), unverified (beyan/kanıt "
    "eksik, doğrulanamadı) veya no_finding (kayıtlarda bulgu yok) yaz.").replace(
    'Çıktı yalnız şu JSON olsun: {"sentences": [{"text": "...", "cites": ["F3", "C1"]}]}',
    'Çıktı yalnız şu JSON olsun: {"level": "...", "sentences": [{"text": "...", "cites": ["F3", "C1"]}]}')


def _strip_verdict(packet: Packet) -> Packet:
    facts = [f for f in packet.facts if f.kind != "verdict"]
    return replace(packet, facts=facts, verdict={"level": "?", "headline": "(değerlendirmede gizli)",
                                                 "profile": packet.verdict["profile"], "text": ""})


def context_for(system: str, lot: str, profile: str, question: str) -> Packet:
    full = _strip_verdict(build_packet(lot, profile, question, clock.today()))
    label = [f for f in full.facts if f.kind == "label"]
    if system == "llm_only":
        return replace(full, facts=label, units=[], reports=[])
    if system == "classic":
        everything = {e["id"] for e in store.all_records("evidence")}
        chunks, _ = search_chunks(store.connect, everything, question, limit=6)
        titles = {e["id"]: e.get("title", e["id"]) for e in store.all_records("evidence")}
        units = [TextUnit(f"C{i}", c.document_id, titles.get(c.document_id, c.document_id), c.text)
                 for i, c in enumerate(chunks, start=1)]
        return replace(full, facts=label, units=units, reports=[])
    return full


def _render_eval(packet: Packet) -> str:
    return render(packet).replace("KURAL MOTORU KARARI (değiştirilemez): seviye=?; (değerlendirmede gizli)\n", "")


def _ask(provider, packet: Packet) -> dict:
    if provider.name == "offline":
        raise ProviderError("değerlendirme gerçek bir LLM gerektirir (FOODCHAIN_LLM=anthropic|openai|gemini)")
    return _extract_json(provider.complete(EVAL_PROMPT, _render_eval(packet), timeout=90))


def _mentions(text: str, groups: list[list[str]]) -> bool:
    low = text.lower()
    return all(any(word in low for word in group) for group in groups)


def score_row(q: dict, system: str, packet: Packet, raw: dict) -> dict:
    text = " ".join(s.get("text", "") for s in raw.get("sentences", []) if isinstance(s, dict))
    grounded = check(replace(packet, verdict=dict(packet.verdict, level=q["gold"])), raw)
    return {"id": q["id"], "system": system, "level": raw.get("level"), "gold": q["gold"],
            "correct": raw.get("level") == q["gold"], "evidence_recall": _mentions(text, q["must_mention"]),
            "grounded": grounded.ok, "violations": sorted(grounded.rules),
            "forbidden": sum(word in text.lower() for word in FORBIDDEN), "answer": text,
            "facts_in_context": len(packet.facts), "units_in_context": len(packet.units)}


def summarize(rows: list[dict], systems=SYSTEMS) -> dict:
    summary = {}
    for system in systems:
        mine = [r for r in rows if r["system"] == system and "error" not in r]
        n = len(mine) or 1
        summary[system] = {"answered": len(mine), "level_accuracy": round(sum(r["correct"] for r in mine) / n, 3),
                           "evidence_recall": round(sum(r["evidence_recall"] for r in mine) / n, 3),
                           "grounded_rate": round(sum(r["grounded"] for r in mine) / n, 3),
                           "forbidden_claims": sum(r["forbidden"] for r in mine),
                           "errors": sum(1 for r in rows if r["system"] == system and "error" in r)}
    return summary


def eval_dir() -> Path:
    return Path(os.environ.get("FOODCHAIN_EVAL_DIR", ROOT / "data" / "eval"))


def _write(name: str, result: dict) -> None:
    out = eval_dir() / f"results-{name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def run(provider_name: str | None = None, systems=SYSTEMS, limit: int | None = None) -> dict:
    provider = get_provider(provider_name)
    spec = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    questions = spec["questions"][:limit] if limit else spec["questions"]
    rows = []
    for q in questions:
        for system in systems:
            packet = context_for(system, q["lot"], q["profile"], q["question"])
            try:
                raw = _ask(provider, packet)
            except Exception as exc:  # network / parse failure is a scored failure, not a crash
                rows.append({"id": q["id"], "system": system, "error": str(exc)[:200]})
                continue
            rows.append(score_row(q, system, packet, raw))
            print(f"{q['id']} {system:9} level={raw.get('level')!s:11} gold={q['gold']:11} "
                  f"recall={rows[-1]['evidence_recall']} grounded={rows[-1]['grounded']}", flush=True)
    result = {"provider": provider.name, "model": provider.model, "dataset": store.SEED["dataset"]["id"],
              "questions": len(questions), "summary": summarize(rows, systems), "rows": rows}
    _write(provider.name, result)
    return result


# batch jobs (kind "eval"): the same contexts, answered by subagents or an API --------------------

def eval_jobs(_lots=None) -> list:
    from foodchain.rag.batch import Job

    jobs = []
    for q in json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]:
        for system in SYSTEMS:
            packet = context_for(system, q["lot"], q["profile"], q["question"])
            jobs.append(Job(f"{q['id']}|{system}", "eval", EVAL_PROMPT, _render_eval(packet), packet.digest(),
                            {"id": q["id"], "system": system}))
    return jobs


def import_eval(run_name: str) -> dict:
    from foodchain.rag.batch import _as_object, answers, load_jobs

    questions = {q["id"]: q for q in json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]}
    got = answers(run_name)
    rows, producers = [], set()
    for job in load_jobs(run_name):
        if job.job_id not in got:
            continue
        answer, producer = got[job.job_id]
        producers.add(producer)
        q, system = questions[job.meta["id"]], job.meta["system"]
        packet = context_for(system, q["lot"], q["profile"], q["question"])
        try:
            raw = _as_object(answer)
        except Exception as exc:
            rows.append({"id": q["id"], "system": system, "error": str(exc)[:200]})
            continue
        rows.append(score_row(q, system, packet, raw))
    result = {"provider": sorted(producers), "run": run_name, "dataset": store.SEED["dataset"]["id"],
              "questions": len({r["id"] for r in rows}), "summary": summarize(rows), "rows": rows}
    _write(run_name, result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="LLM / klasik RAG / GraphRAG karşılaştırması")
    parser.add_argument("--provider", default=None)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    result = run(args.provider, limit=args.limit)
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
