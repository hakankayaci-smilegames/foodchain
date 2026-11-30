"""Scenario check and timing run against whichever dataset FOODCHAIN_DATASET selects.

Usage:
    FOODCHAIN_DATASET=data/catalog-large.json FOODCHAIN_DB=/tmp/fc-bench.sqlite3 \\
        uv run python -m foodchain.benchmark

Prints one JSON object. Timings describe the machine it ran on; a desktop result is not a
Raspberry Pi result.
"""

import json
import platform
import resource
import statistics
import sys
import time


def _ms(seconds: float) -> float:
    return round(seconds * 1000, 1)


def run(sample_size: int = 20) -> dict:
    started = time.perf_counter()
    from foodchain import app as store  # import seeds SQLite and syncs document versions
    seed_s = time.perf_counter() - started

    from foodchain.domain import RetrievalRequest, RiskCaseRecord
    from foodchain.graphrag import retrieve
    from foodchain.kiosk_core import load_passport
    from foodchain.risk import calculate_impact

    t = time.perf_counter()
    graph = store.graph()
    graph_s = time.perf_counter() - t

    lots = sorted(n for n, d in graph.nodes(data=True) if d.get("type") == "finished_lot")
    step = max(1, len(lots) // sample_size)
    sample = lots[::step][:sample_size]

    passport_ms = []
    for lot_id in sample:
        t = time.perf_counter()
        load_passport("FC-" + lot_id)
        passport_ms.append(_ms(time.perf_counter() - t))

    products = store.all_records("products")
    evidence = store.all_records("evidence")
    risk_cases = store.all_records("risk_cases")
    retrieval: dict[str, dict] = {}
    for question_type in ("ingredient_origin", "why_warning", "shared_facility"):
        times, truncated, insufficient = [], 0, 0
        for lot_id in sample:
            t = time.perf_counter()
            result = retrieve(RetrievalRequest(lot_id=lot_id, question_type=question_type,
                                               question="Bu ürünün kaynağı ve kanıtı nedir?"),
                              graph, products, evidence, risk_cases, store.connect)
            times.append(_ms(time.perf_counter() - t))
            truncated += any("sınırında kesildi" in m for m in result.missing)
            insufficient += result.status == "insufficient_evidence"
        retrieval[question_type] = {"p50_ms": statistics.median(times), "max_ms": max(times),
                                    "truncated": truncated, "insufficient": insufficient}

    scenario_results = []
    for scenario in store.SEED.get("scenarios", []):
        if scenario["kind"] != "risk_impact":
            continue
        case = RiskCaseRecord.model_validate(store.one_record("risk_cases", scenario["case_id"]))
        t = time.perf_counter()
        impact = calculate_impact(case, graph, products)
        elapsed = _ms(time.perf_counter() - t)
        got = {item.affected_lot_id for item in impact.impacts}
        expected = set(scenario["expected_affected_lot_ids"])
        scenario_results.append({
            "id": scenario["id"], "ms": elapsed, "expected": len(expected), "got": len(got),
            "missing": sorted(expected - got), "unexpected": sorted(got - expected),
            "negatives_leaked": sorted(got & set(scenario["negative_lot_ids"])),
            "passed": got == expected and not (got & set(scenario["negative_lot_ids"])),
        })

    rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "dataset": store.SEED["dataset"]["id"],
        "machine": {"platform": platform.platform(), "machine": platform.machine(),
                    "python": platform.python_version()},
        "counts": {"nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(), "finished_lots": len(lots)},
        "seed_and_document_sync_ms": _ms(seed_s),
        "graph_build_ms": _ms(graph_s),
        "passport": {"samples": len(sample), "p50_ms": statistics.median(passport_ms), "max_ms": max(passport_ms)},
        "retrieval": retrieval,
        "risk_scenarios": scenario_results,
        "max_rss_mb": round(rss_kb / 1024, 1),
    }


if __name__ == "__main__":
    report = run()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if all(item["passed"] for item in report["risk_scenarios"]) else 1)
