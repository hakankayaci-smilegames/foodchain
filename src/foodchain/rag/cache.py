"""Pre-generated GraphRAG answers (D23): built on a networked computer, read offline by the kiosk.

    uv run python -m foodchain.rag.cache build [--provider anthropic|openai|gemini|offline] [--lots X Y]
    uv run python -m foodchain.rag.cache stats

Each entry is keyed by (lot, profile) and stores the packet digest. The kiosk shows an entry only
if the packet it builds now has the same digest, so a changed record never shows a stale answer.
Answers that fail validation are not shown; the rejection is kept for the evaluation report.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from foodchain import app as store
from foodchain.analysis import PROFILES
from foodchain.rag.context import build_packet
from foodchain.rag.providers import ProviderError, get_provider
from foodchain.rag.validate import check

ROOT = Path(__file__).resolve().parents[3]


def cache_path() -> Path:
    base = Path(os.environ.get("FOODCHAIN_ANSWERS_DIR", ROOT / "data" / "answers"))
    return base / f"{store.SEED['dataset']['id']}.json"


def load() -> dict:
    path = cache_path()
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"entries": {}}


def shelf_lots() -> list[str]:
    """The lots a shelf visitor can scan: the first lot ("-A") of every shelf product."""
    return sorted(n["id"] for n in store.all_records("nodes") if n["type"] == "finished_lot"
                  and (store.one_record("products", n["product_id"]) or {}).get("shelf_demo", True)
                  and n["id"].endswith("-A"))


def save(cache: dict) -> None:
    path = cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def lookup(lot_id: str, profile: str, cache: dict | None = None) -> dict | None:
    """A validated LLM answer for this lot/profile whose context is unchanged, else None."""
    entry = (cache or load())["entries"].get(f"{lot_id}|{profile}")
    if not entry or not entry.get("valid"):
        return None
    packet = build_packet(lot_id, profile)
    if packet.digest() != entry["digest"]:
        return None
    # decision entries (D27): shown only while they still agree with the rule engine
    if "level" in entry and (entry["level"] != packet.verdict["level"] or not (entry.get("audit") or {}).get("agree")):
        return None
    return entry


def build(provider_name: str | None = None, lots: list[str] | None = None, retries: int = 1) -> dict:
    provider = get_provider(provider_name)
    cache = load()
    cache.update({"dataset": store.SEED["dataset"]["id"], "provider": provider.name, "model": provider.model})
    lots = lots or shelf_lots()
    for lot in lots:
        for profile in PROFILES:
            packet = build_packet(lot, profile)
            attempts = []
            result = None
            for _ in range(retries + 1):
                try:
                    raw = provider.answer(packet)
                except ProviderError as exc:
                    attempts.append({"error": str(exc)})
                    continue
                result = check(packet, raw)
                attempts.append({"errors": result.errors})
                if result.ok:
                    break
            entry = {"digest": packet.digest(), "provider": provider.name, "model": provider.model,
                     "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "valid": bool(result and result.ok), "attempts": attempts,
                     "sentences": [{"text": s.text, "cites": s.cites} for s in (result.sentences if result else [])],
                     "facts": {f.id: f.text for f in packet.facts},
                     "hops": packet.graph_hops}
            cache["entries"][f"{lot}|{profile}"] = entry
            print(f"{lot:10} {profile:9} {'ok' if entry['valid'] else 'RED'}", flush=True)
    path = cache_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return cache


def stats(cache: dict | None = None) -> dict:
    entries = (cache or load())["entries"].values()
    rules: dict[str, int] = {}
    for entry in entries:
        for attempt in entry["attempts"]:
            for rule, _detail in attempt.get("errors", []):
                rules[rule] = rules.get(rule, 0) + 1
    total = len(entries)
    valid = sum(e["valid"] for e in entries)
    first_try = sum(1 for e in entries if e["attempts"] and not e["attempts"][0].get("errors") and "error" not in e["attempts"][0])
    return {"answers": total, "valid": valid, "valid_first_try": first_try, "rejections_by_rule": rules}


def main() -> None:
    parser = argparse.ArgumentParser(description="GraphRAG cevap önbelleği")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build")
    b.add_argument("--provider", default=None)
    b.add_argument("--lots", nargs="*")
    sub.add_parser("stats")
    args = parser.parse_args()
    if args.command == "build":
        build(args.provider, args.lots)
    print(json.dumps(stats(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
