"""Local kiosk data adapter. QR contents are demo lot IDs, never URLs."""

import re

import networkx as nx
from fastapi import HTTPException

from foodchain import app as store


LOT_CODE = re.compile(r"FC-BIS-\d{3}-[A-Z]", re.ASCII)


def normalize_qr_payload(raw: str) -> str | None:
    code = raw.strip().upper()
    if not LOT_CODE.fullmatch(code):
        return None
    lot_id = code.removeprefix("FC-")
    node = store.one_record("nodes", lot_id)
    return code if node and node["type"] == "finished_lot" else None


def load_passport(code: str) -> dict:
    normalized = normalize_qr_payload(code)
    if normalized is None:
        raise ValueError("Geçerli bir demo parti QR kodu okutun.")
    try:
        match = store.resolve(store.CodeInput(code=normalized))
        lot_id = match["lot_id"]
        if lot_id is None:
            raise ValueError("Ürün kodunda parti bilgisi yok.")
        backward = store.trace(lot_id, "backward")
        forward = store.trace(lot_id, "forward")
        by_id = {node["id"]: node for node in backward["nodes"] + forward["nodes"]}
        graph = store.graph().subgraph(by_id)
        ordered_ids = nx.lexicographical_topological_sort(graph)
        evidence_ids = {edge["source_id"] for edge in backward["edges"] + forward["edges"]}
        return {
            "lot_id": lot_id,
            "product": store.lot(lot_id),
            "history": [by_id[node_id] for node_id in ordered_ids],
            "evidence": [store.evidence(eid) for eid in sorted(evidence_ids)],
        }
    except HTTPException as exc:
        raise ValueError("Bu demo parti kodu bulunamadı.") from exc
