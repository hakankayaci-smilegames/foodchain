"""Provider-agnostic batch generation (design 2026-12-04, §7.1).

    export  ->  data/batch/<run>/jobs.jsonl + manifest.json
    answers ->  data/batch/<run>/outputs/*.json   {"producer": "...", "answers": {job_id: object or text}}
                written by Claude Code subagents (one shard file each) or by `run --provider X` (API)
    import  ->  validated results: GraphRAG answer cache, generated documents, evaluation rows

    uv run python -m foodchain.rag.batch export --kind decision|document|eval --run NAME
    uv run python -m foodchain.rag.batch shard  --run NAME [--size 8]
    uv run python -m foodchain.rag.batch run    --run NAME --provider gemini|anthropic|openai
    uv run python -m foodchain.rag.batch import --run NAME

A job keeps the rule-engine level only in ``meta``; the text the model sees never contains it, so the
model decides on its own and the import step audits the decision against the rule engine (G2).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path

from foodchain import analysis
from foodchain import app as store
from foodchain.rag import cache as answer_cache
from foodchain.rag.context import Packet, build_packet, render
from foodchain.rag.providers import DECISION_PROMPT, ProviderError, _extract_json, get_provider
from foodchain.rag.validate import FORBIDDEN, check

ROOT = Path(__file__).resolve().parents[3]
LEVELS = {"halal": {"certified", "unverified"}, "diabetes": {"info"}, "overview": {"info"}}
ALLERGEN_LEVELS = {"contains", "possible", "unverified", "no_finding"}
PROTOCOL = ("Claude Code alt ajanları: her ajana yalnız kendi parça dosyası (sistem istemi + işlerin bağlam metni) "
            "verildi; başka dosya okumaması, kural motoru kararını, altın cevapları ve depoyu görmemesi istendi. "
            "Çıktılar içe alınırken kaynak doğrulayıcı ve kural motoru denetiminden geçirildi.")


def batch_dir() -> Path:
    return Path(os.environ.get("FOODCHAIN_BATCH_DIR", ROOT / "data" / "batch"))


@dataclass
class Job:
    job_id: str
    kind: str                 # decision | document | eval
    system: str
    user: str
    digest: str
    meta: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------------------------
# job builders (one per kind; document and eval register themselves below)

def decision_view(packet: Packet) -> Packet:
    """What the model sees: the packet without the rule-engine verdict line and verdict fact."""
    facts = [f for f in packet.facts if f.kind != "verdict"]
    return replace(packet, facts=facts, verdict={"level": "?", "headline": "", "profile": packet.verdict.get("profile")})


def render_decision(packet: Packet) -> str:
    profile = analysis.PROFILES[packet.question_type][0]
    text = render(decision_view(packet))
    lines = [line for line in text.splitlines() if not line.startswith("KURAL MOTORU KARARI")]
    lines.insert(1, f"PROFİL: {profile}")
    return "\n".join(lines)


def decision_jobs(lots: list[str] | None = None) -> list[Job]:
    jobs = []
    for lot in lots or answer_cache.shelf_lots():
        for profile in analysis.PROFILES:
            packet = build_packet(lot, profile)
            jobs.append(Job(f"{lot}|{profile}", "decision", DECISION_PROMPT, render_decision(packet), packet.digest(),
                            {"lot": lot, "profile": profile, "rule_level": packet.verdict["level"]}))
    return jobs


def _document_jobs(ids: list[str] | None = None) -> list[Job]:
    from foodchain.docgen.skeleton import document_jobs
    return document_jobs(ids)


def _import_documents(run: str) -> dict:
    from foodchain.docgen.skeleton import import_documents
    return import_documents(run)


def _eval_jobs(_lots: list[str] | None = None) -> list[Job]:
    from foodchain.rag.evaluate import eval_jobs
    return eval_jobs()


def _import_eval(run: str) -> dict:
    from foodchain.rag.evaluate import import_eval
    return import_eval(run)


BUILDERS = {"decision": decision_jobs, "document": _document_jobs, "eval": _eval_jobs}
IMPORTERS: dict = {"document": _import_documents, "eval": _import_eval}


# ---------------------------------------------------------------------------------------------
# files

def run_dir(run: str) -> Path:
    return batch_dir() / run


def export(kind: str, run: str, lots: list[str] | None = None) -> Path:
    jobs = BUILDERS[kind](lots) if lots is not None else BUILDERS[kind]()
    folder = run_dir(run)
    (folder / "outputs").mkdir(parents=True, exist_ok=True)
    with open(folder / "jobs.jsonl", "w", encoding="utf-8") as fh:
        for job in jobs:
            fh.write(json.dumps(asdict(job), ensure_ascii=False) + "\n")
    prompts = sorted({j.system for j in jobs})
    manifest = {"run": run, "kind": kind, "dataset": store.SEED["dataset"]["id"], "jobs": len(jobs),
                "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "prompt_sha256": [hashlib.sha256(p.encode("utf-8")).hexdigest() for p in prompts],
                "protocol": PROTOCOL}
    (folder / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return folder


def load_jobs(run: str) -> list[Job]:
    path = run_dir(run) / "jobs.jsonl"
    return [Job(**json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def answers(run: str) -> dict[str, tuple[object, str]]:
    """job_id -> (answer, producer); later files win."""
    out: dict[str, tuple[object, str]] = {}
    for path in sorted((run_dir(run) / "outputs").glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        for job_id, answer in (data.get("answers") or {}).items():
            out[job_id] = (answer, data.get("producer", "unknown"))
    return out


def put(run: str, new: dict[str, object], producer: str, name: str | None = None) -> Path:
    folder = run_dir(run) / "outputs"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name or 'put-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')}.json"
    path.write_text(json.dumps({"producer": producer, "answers": new}, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")
    return path


def pending(run: str) -> list[Job]:
    done = answers(run)
    return [j for j in load_jobs(run) if j.job_id not in done]


def shard(run: str, size: int = 8, producer: str = "claude-code/claude-opus-5-5") -> list[Path]:
    """Write pending jobs into self-contained shard files a subagent can answer on its own."""
    todo = pending(run)
    folder = run_dir(run) / "shards"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("shard-*.md"):
        old.unlink()
    paths = []
    for n, start in enumerate(range(0, len(todo), size), start=1):
        part = todo[start:start + size]
        out = run_dir(run) / "outputs" / f"shard-{n:02d}.json"
        lines = [f"# Parça {n:02d} · {len(part)} iş", "",
                 "Her iş için aşağıdaki SİSTEM İSTEMİ'ne uyarak yalnız o işin BAĞLAM metnine bakıp istenen JSON nesnesini üret.",
                 "Başka hiçbir dosyayı okuma; yalnız bu dosyadaki metni kullan.", "",
                 f"Sonucu tek bir JSON dosyası olarak şuraya yaz: {out}",
                 f'Biçim: {{"producer": "{producer}", "answers": {{"<iş kimliği>": <JSON nesnesi>, ...}}}}', "",
                 "## SİSTEM İSTEMİ", "", part[0].system, ""]
        for job in part:
            lines += [f"## İŞ {job.job_id}", "", job.user, ""]
        path = folder / f"shard-{n:02d}.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        paths.append(path)
    return paths


def run_provider(run: str, provider_name: str) -> int:
    provider = get_provider(provider_name)
    produced = 0
    for job in pending(run):
        try:
            text = provider.complete(job.system, job.user)
        except ProviderError as exc:
            print(f"{job.job_id}: {exc}", flush=True)
            continue
        put(run, {job.job_id: text}, f"{provider.name}/{provider.model}", name=f"api-{job.job_id.replace('|', '__')}")
        produced += 1
    return produced


# ---------------------------------------------------------------------------------------------
# import

def _as_object(answer: object) -> dict:
    if isinstance(answer, dict):
        return answer
    if isinstance(answer, str):
        return _extract_json(answer)
    raise ValueError("cevap nesne değil")


def _producer_model(producer: str) -> tuple[str, str]:
    name, _, model = producer.partition("/")
    return name, model or name


def import_decisions(run: str) -> dict:
    cache = answer_cache.load()
    got = answers(run)
    summary = {"total": 0, "valid": 0, "stale": 0, "rejected_by_rule": {}}

    def reject(rule: str) -> None:
        summary["rejected_by_rule"][rule] = summary["rejected_by_rule"].get(rule, 0) + 1

    for job in load_jobs(run):
        if job.job_id not in got:
            continue
        answer, producer = got[job.job_id]
        summary["total"] += 1
        lot, profile = job.meta["lot"], job.meta["profile"]
        packet = build_packet(lot, profile)
        if packet.digest() != job.digest:
            summary["stale"] += 1
            continue
        rules: list[str] = []
        result = None
        evidence: list[str] = []
        headline = ""
        try:
            raw = _as_object(answer)
        except (ValueError, ProviderError):
            raw, rules = {}, ["bad_json"]
        level = raw.get("level") if isinstance(raw, dict) else None
        try:
            if not rules and not (isinstance(level, str) and level in LEVELS.get(profile, ALLERGEN_LEVELS)):
                rules.append("bad_level")
            if not rules:
                headline = raw.get("headline") or ""
                if not isinstance(headline, str) or not isinstance(raw.get("evidence", []), list):
                    raise TypeError("headline/evidence")
                headline = headline.strip()
                result = check(packet, raw)
                if not result.ok:
                    rules += sorted(result.rules)
                if any(word in headline.lower() for word in FORBIDDEN):
                    rules.append("forbidden_claim")
                evidence = [str(e).strip("[] ") for e in raw.get("evidence") or []]
                if not evidence:
                    evidence = list(dict.fromkeys(c for s in result.sentences for c in s.cites))
                if evidence and not set(evidence) <= packet.ids():
                    rules.append("unknown_evidence")
        except (TypeError, AttributeError, KeyError):   # wrong shapes are a rejection, never a crash
            rules, result, evidence, headline = ["bad_shape"], None, [], ""
        rules = list(dict.fromkeys(rules))
        agree = level == job.meta["rule_level"]
        if not rules and not agree:
            rules.append("audit_disagreement")
        for rule in rules:
            reject(rule)
        valid = not rules
        summary["valid"] += valid
        name, model = _producer_model(producer)
        previous = cache["entries"].get(job.job_id, {})
        attempts = previous.get("attempts", []) + [{"run": run, "errors": [[r, ""] for r in rules]}]
        cache["entries"][job.job_id] = {
            "digest": job.digest, "provider": name, "model": model, "run": run,
            "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "valid": valid, "attempts": attempts,
            "level": level if isinstance(level, str) else None, "headline": headline,
            "sentences": [{"text": s.text, "cites": s.cites} for s in (result.sentences if result else [])],
            "evidence": evidence,
            "facts": {f.id: f.text for f in packet.facts} | {u.id: u.text for u in packet.units}
                     | {r["id"]: r["summary"] for r in packet.reports},
            "fact_meta": {f.id: {"kind": f.kind, "source_id": f.source_id, "node_ids": f.node_ids} for f in packet.facts}
                         | {u.id: {"kind": "document", "source_id": u.document_id, "node_ids": [], "title": u.title}
                            for u in packet.units}
                         | {r["id"]: {"kind": "community", "source_id": None, "node_ids": [], "title": r["title"]}
                            for r in packet.reports},
            "audit": {"rule_level": job.meta["rule_level"], "agree": agree},
            "hops": packet.graph_hops,
        }
    cache.update({"dataset": store.SEED["dataset"]["id"]})
    answer_cache.save(cache)
    return summary


IMPORTERS["decision"] = import_decisions


def import_run(run: str) -> dict:
    kind = json.loads((run_dir(run) / "manifest.json").read_text(encoding="utf-8"))["kind"]
    return IMPORTERS[kind](run)


def main() -> None:
    parser = argparse.ArgumentParser(description="Toplu üretim işleri (karar / belge / değerlendirme)")
    sub = parser.add_subparsers(dest="command", required=True)
    e = sub.add_parser("export")
    e.add_argument("--kind", required=True, choices=sorted(BUILDERS))
    e.add_argument("--run", required=True)
    e.add_argument("--lots", nargs="*")
    s = sub.add_parser("shard")
    s.add_argument("--run", required=True)
    s.add_argument("--size", type=int, default=8)
    r = sub.add_parser("run")
    r.add_argument("--run", required=True)
    r.add_argument("--provider", required=True)
    i = sub.add_parser("import")
    i.add_argument("--run", required=True)
    p = sub.add_parser("pending")
    p.add_argument("--run", required=True)
    args = parser.parse_args()
    if args.command == "export":
        folder = export(args.kind, args.run, args.lots)
        print(f"{folder}: {len(load_jobs(args.run))} iş")
    elif args.command == "shard":
        for path in shard(args.run, args.size):
            print(path)
    elif args.command == "run":
        print(f"{run_provider(args.run, args.provider)} cevap üretildi")
    elif args.command == "import":
        print(json.dumps(import_run(args.run), ensure_ascii=False, indent=2))
    elif args.command == "pending":
        print(len(pending(args.run)))


if __name__ == "__main__":
    main()
