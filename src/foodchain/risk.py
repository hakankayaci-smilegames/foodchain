"""Deterministic downstream impact calculation for declared risk cases."""

import hashlib
import json

import networkx as nx

from foodchain.domain import RiskCaseRecord, RiskImpactPath, RiskImpactResponse


def graph_snapshot_id(graph: nx.MultiDiGraph, case: RiskCaseRecord) -> str:
    material = {
        "case": case.model_dump(mode="json"),
        "nodes": sorted((node_id, data.get("type"), data.get("label")) for node_id, data in graph.nodes(data=True)),
        "edges": sorted((source, target, data.get("kind"), data.get("source_id"))
                        for source, target, data in graph.edges(data=True)),
    }
    encoded = json.dumps(material, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def calculate_impact(case: RiskCaseRecord, graph: nx.MultiDiGraph, products: list[dict]) -> RiskImpactResponse:
    if case.subject_lot_id not in graph:
        raise ValueError("RiskCase özne lotu graf içinde bulunamadı")

    product_names = {product["id"]: product["name"] for product in products}
    reachable = nx.descendants(graph, case.subject_lot_id)
    affected_lots = sorted(
        node_id for node_id in reachable
        if graph.nodes[node_id].get("type") == "finished_lot"
    )

    impacts = []
    for lot_id in affected_lots:
        path = nx.shortest_path(graph, case.subject_lot_id, lot_id)
        downstream = nx.descendants(graph, lot_id) | {lot_id}
        destinations = sorted(
            graph.nodes[node_id]["label"]
            for node_id in downstream
            if graph.nodes[node_id].get("type") == "market"
        )
        path_edges = set(zip(path, path[1:]))
        delivery_edges = {
            (source, target)
            for source, target in graph.edges()
            if source in downstream and target in downstream
        }
        edge_pairs = path_edges | delivery_edges
        evidence_ids = sorted({
            data["source_id"]
            for source, target, _, data in graph.edges(keys=True, data=True)
            if (source, target) in edge_pairs and data.get("source_id")
        } | set(case.source_evidence_ids))
        impacts.append(RiskImpactPath(
            affected_lot_id=lot_id,
            product_name=product_names.get(lot_id.rsplit("-", 1)[0], "Bilinmeyen ürün"),
            path_node_ids=path,
            path_labels=[graph.nodes[node_id].get("label", node_id) for node_id in path],
            destination_labels=destinations,
            evidence_ids=evidence_ids,
        ))

    return RiskImpactResponse(
        case=case,
        graph_snapshot_id=graph_snapshot_id(graph, case),
        affected_lot_count=len(impacts),
        impacts=impacts,
        demo=case.synthetic,
    )
