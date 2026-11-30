"""Graph-and-document retrieval; intentionally does not generate an LLM answer."""

import hashlib
import json
import networkx as nx

from foodchain.documents import ConnectionFactory, search_chunks
from foodchain.domain import DocumentChunkRecord, RetrievalRequest, RetrievalResponse, RiskCaseRecord
from foodchain.risk import calculate_impact


MAX_PATHS = 24
MAX_PATH_DEPTH = 8


def _paths(graph: nx.MultiDiGraph, starts: list[str], target: str) -> list[list[str]]:
    found: list[list[str]] = []
    for start in sorted(set(starts)):
        if start == target or not nx.has_path(graph, start, target):
            continue
        for path in nx.all_simple_paths(graph, start, target, cutoff=MAX_PATH_DEPTH):
            found.append(path)
            if len(found) >= MAX_PATHS:
                return found
    return found


def _edge_sources(graph: nx.MultiDiGraph, paths: list[list[str]]) -> set[str]:
    pairs = {(source, target) for path in paths for source, target in zip(path, path[1:])}
    return {data["source_id"] for source, target, _, data in graph.edges(keys=True, data=True)
            if (source, target) in pairs and data.get("source_id")}


def _snapshot(graph: nx.MultiDiGraph, lot_id: str) -> str:
    relevant = nx.ancestors(graph, lot_id) | nx.descendants(graph, lot_id) | {lot_id}
    nodes = sorted((node_id, graph.nodes[node_id].get("type"), graph.nodes[node_id].get("label"))
                   for node_id in relevant)
    edges = sorted((source, target, data.get("kind"), data.get("source_id"))
                   for source, target, _, data in graph.edges(keys=True, data=True)
                   if source in relevant and target in relevant)
    encoded = json.dumps({"nodes": nodes, "edges": edges}, ensure_ascii=False,
                         sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def retrieve(request: RetrievalRequest, graph: nx.MultiDiGraph, products: list[dict],
             evidence_items: list[dict], risk_cases: list[dict],
             connect: ConnectionFactory) -> RetrievalResponse:
    lot_id = request.lot_id
    if lot_id not in graph or graph.nodes[lot_id].get("type") != "finished_lot":
        raise ValueError("Sorgu lot_id olarak mevcut bir bitmiş ürün partisi bekliyor")
    product_id = lot_id.rsplit("-", 1)[0]
    product = next((item for item in products if item["id"] == product_id), None)
    if product is None:
        raise ValueError("Partinin ürün sürümü bulunamadı")

    ancestors = nx.ancestors(graph, lot_id)
    paths: list[list[str]] = []
    evidence_ids: set[str] = set()
    facts: dict = {"product_id": product_id, "product_name": product["name"]}
    missing: list[str] = []
    if request.question_type == "ingredient_origin":
        roots = [node_id for node_id in ancestors
                 if graph.nodes[node_id].get("type") in {"farm", "ingredient_lot"}
                 and not any(predecessor in ancestors for predecessor in graph.predecessors(node_id))]
        paths = _paths(graph, roots, lot_id)
        facts["origin_labels"] = sorted({graph.nodes[path[0]].get("label", path[0]) for path in paths})
        if not paths:
            missing.append("Bu lot için kaynağa kadar uzanan graf yolu bulunamadı.")
    elif request.question_type == "why_warning":
        facts["declared_ingredients"] = product.get("ingredients", [])
        facts["declared_warnings"] = product.get("warnings", [])
        ingredient_lots = [node_id for node_id in ancestors
                           if graph.nodes[node_id].get("type") == "ingredient_lot"]
        paths = _paths(graph, ingredient_lots, lot_id)
        if not paths:
            missing.append("Uyarıyı destekleyen üretim girdisi yolu bulunamadı.")
        missing.append("Uyarı, kayıtlı ürün beyanıdır; klinik risk sonucu değildir.")
    elif request.question_type == "shared_facility":
        facilities = [node_id for node_id in ancestors
                      if graph.nodes[node_id].get("type") == "facility"]
        paths = _paths(graph, facilities, lot_id)
        other_lots: set[str] = set()
        for facility_id in facilities:
            other_lots.update(node_id for node_id in nx.descendants(graph, facility_id)
                              if graph.nodes[node_id].get("type") == "finished_lot" and node_id != lot_id)
        facts["shared_facilities"] = [graph.nodes[node_id].get("label", node_id)
                                      for node_id in sorted(facilities)]
        facts["other_lots_in_shared_facility"] = [
            {"lot_id": item, "label": graph.nodes[item].get("label", item)}
            for item in sorted(other_lots)
        ]
        missing.append("Graf tesisi gösteriyor; üretim hattı kimliği ve çapraz temas kanıtı henüz yok.")
    else:  # risk_impact
        raw_case = next((item for item in risk_cases if item["id"] == request.case_id), None)
        if raw_case is None:
            missing.append("Risk etkisi için geçerli case_id sağlanmalıdır.")
        else:
            case = RiskCaseRecord.model_validate(raw_case)
            impact = calculate_impact(case, graph, products)
            target_impact = next((item for item in impact.impacts if item.affected_lot_id == lot_id), None)
            if target_impact is None:
                missing.append("Seçilen risk vakası bu ürün partisini etkilemiyor.")
            else:
                paths = [target_impact.path_node_ids]
                evidence_ids.update(target_impact.evidence_ids)
                facts.update({
                    "risk_case_id": case.id,
                    "risk_title": case.title,
                    "risk_status": case.status,
                    "hazard_code": case.hazard_code,
                    "reason": case.reason,
                    "affected_lot_count": impact.affected_lot_count,
                    "destinations": target_impact.destination_labels,
                    "synthetic": case.synthetic,
                })

    evidence_ids.update(_edge_sources(graph, paths))
    chunks, integrity_mismatches = search_chunks(connect, evidence_ids, request.question)
    if integrity_mismatches:
        missing.append("Belge/parça bütünlüğü uyuşmuyor: " + ", ".join(integrity_mismatches))
    latest_chunk_sources = {chunk.document_id for chunk in chunks}
    if evidence_ids and not latest_chunk_sources:
        missing.append("Graf ilişkilerinin kaynak kimlikleri var ancak indekslenmiş belge parçaları bulunamadı.")
    for evidence_id in sorted(evidence_ids):
        if not any(item["id"] == evidence_id for item in evidence_items):
            missing.append(f"Kaynak kanıt kaydı bulunamadı: {evidence_id}")

    return RetrievalResponse(
        lot_id=lot_id,
        question_type=request.question_type,
        status="retrieved_only" if paths and chunks and not integrity_mismatches else "insufficient_evidence",
        graph_snapshot_id=_snapshot(graph, lot_id),
        facts=facts,
        graph_paths=paths,
        evidence_ids=sorted(evidence_ids),
        chunks=[DocumentChunkRecord(**chunk.model_dump()) for chunk in chunks],
        missing=missing,
        demo=True,
    )
