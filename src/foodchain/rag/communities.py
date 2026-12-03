"""Community detection and community reports (the "global" half of GraphRAG).

Microsoft GraphRAG clusters an extracted entity graph (Leiden) and has an LLM summarise each
cluster; global questions are answered map-reduce style over those summaries. Our graph is
already structured, so we cluster it directly with Louvain (seeded, deterministic) and build
each report from the cluster's own records. An LLM may later rewrite a report's wording; its
numbers come from this code.
"""

from __future__ import annotations

from functools import lru_cache

import networkx as nx

from foodchain import app as store

SEED = 2204
RESOLUTION = 1.0


@lru_cache(maxsize=1)
def communities() -> tuple[frozenset[str], ...]:
    """Louvain communities of the whole lineage graph (undirected, unweighted), largest first."""
    full = store.graph()
    graph = nx.Graph(full.to_undirected())
    # Shops receive every product; left in, they glue unrelated factories into one cluster.
    graph.remove_nodes_from([n for n, d in full.nodes(data=True) if d.get("type") == "market"])
    found = nx.community.louvain_communities(graph, seed=SEED, resolution=RESOLUTION)
    return tuple(sorted((frozenset(c) for c in found if len(c) > 1), key=lambda c: (-len(c), sorted(c)[0])))


def _title(graph: nx.MultiDiGraph, members: frozenset[str]) -> str:
    """Name a community after its manufacturing site, else its largest supplier or line."""
    by_type: dict[str, list[str]] = {}
    for node in sorted(members):
        by_type.setdefault(graph.nodes[node].get("type", ""), []).append(node)
    for kind, role in (("facility", "manufacturing"), ("production_line", None), ("facility", None), ("farm", None)):
        for node in by_type.get(kind, []):
            if role is None or graph.nodes[node].get("facility_role") == role:
                return graph.nodes[node].get("label", node)
    return f"Topluluk ({len(members)} kayıt)"


@lru_cache(maxsize=1)
def reports() -> tuple[dict, ...]:
    graph = store.graph()
    products = {p["id"]: p for p in store.all_records("products")}
    cleanings = store.all_records("cleanings")
    certs = {c["id"]: c for c in store.all_records("certificates")}
    out = []
    for index, members in enumerate(communities(), start=1):
        lots = sorted(n for n in members if graph.nodes[n].get("type") == "finished_lot")
        product_ids = sorted({graph.nodes[n].get("product_id") for n in lots if graph.nodes[n].get("product_id")})
        names = [products[p]["name"] for p in product_ids if p in products]
        allergens = sorted({w for p in product_ids if p in products for w in products[p].get("warnings", [])
                            if w != "bilgi_yetersiz"})
        lines = sorted(n for n in members if graph.nodes[n].get("type") == "production_line")
        line_cleanings = [c for c in cleanings if c["line_id"] in lines]
        validated = sum(c["allergen_validated"] for c in line_cleanings)
        runs_per_line = {line: sorted(n for n in lots if graph.nodes[n].get("production_line_id") == line) for line in lines}
        gaps = sum(max(0, len(r) - 1) for r in runs_per_line.values()) - len(line_cleanings)
        materials = sorted({graph.nodes[n].get("material") or graph.nodes[n].get("label", n)
                            for n in members if graph.nodes[n].get("type") == "ingredient_lot"})
        undocumented = sorted(n for n in members if graph.nodes[n].get("type") == "ingredient_lot"
                              and not any(graph.nodes[a].get("type") == "farm" for a in nx.ancestors(graph, n)))
        cert_notes = []
        for pid in product_ids:
            cert = certs.get(products.get(pid, {}).get("halal_certificate_id") or "")
            if pid in products and products[pid].get("shelf_demo") and not cert:
                cert_notes.append(f"{products[pid]['name']}: helal belgesi yok")
            elif cert and pid not in cert.get("product_ids", []):
                cert_notes.append(f"{products[pid]['name']}: belge yalnız tesisi kapsıyor")
        parts = []
        if names:
            parts.append(f"{len(names)} ürün: {', '.join(names[:6])}" + (" ve diğerleri" if len(names) > 6 else "") + ".")
        if allergens:
            parts.append(f"Bu toplulukta işlenen alerjenler: {', '.join(allergens)}.")
        if lines:
            parts.append(f"{len(lines)} üretim hattı; {len(line_cleanings)} hat geçiş temizliği kaydı, "
                         f"bunların {validated} tanesi alerjen testiyle doğrulanmış"
                         + (f"; {gaps} geçişte temizlik kaydı yok." if gaps > 0 else "."))
        if materials:
            parts.append(f"İzlenen hammaddeler: {', '.join(materials[:8])}.")
        if undocumented:
            parts.append(f"{len(undocumented)} hammadde partisinin tarla/üretici kaynağı kayıtlı değil.")
        if cert_notes:
            parts.append("Sertifika notları: " + "; ".join(cert_notes) + ".")
        out.append({"id": f"COM-{index:02d}", "title": _title(graph, members), "members": sorted(members),
                    "product_ids": product_ids, "allergens": allergens, "summary": " ".join(parts) or "Kayıt az.",
                    "size": len(members)})
    return tuple(out)


def reports_for(nodes: set[str], limit: int = 3) -> list[dict]:
    """Reports of the communities that contain any of ``nodes``, most overlapping first."""
    scored = [(len(nodes & set(r["members"])), r) for r in reports()]
    return [r for score, r in sorted(scored, key=lambda x: (-x[0], x[1]["id"])) if score][:limit]


def clear_cache() -> None:
    communities.cache_clear()
    reports.cache_clear()
