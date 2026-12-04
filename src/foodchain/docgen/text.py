"""Plain-text form of a generated document (no store import: app.py uses this while loading)."""

from __future__ import annotations

import os
from pathlib import Path


def documents_path(seed_path: Path) -> Path:
    """Generated document content lives next to the dataset: data/shelf.json -> data/shelf-documents.json."""
    override = os.environ.get("FOODCHAIN_DOCUMENTS")
    return Path(override) if override else seed_path.with_name(f"{seed_path.stem}-documents.json")


def _t(value) -> str:
    return "" if value is None else str(value).strip()


def content_text(content: dict) -> str:
    """Defensive on purpose: app.py calls this while loading, so odd content must never stop the kiosk."""
    blocks = [_t(content.get("title"))]
    for section in content.get("sections") or []:
        if isinstance(section, dict):
            blocks.append("\n".join([_t(section.get("heading")), *[_t(p) for p in section.get("paragraphs") or []]]).strip())
    table = content.get("table") or {}
    if isinstance(table, dict) and table.get("rows"):
        lines = [" | ".join(_t(c) for c in table.get("columns") or [])]
        lines += [" | ".join(_t(c) for c in row) for row in table["rows"] if isinstance(row, list)]
        blocks.append("\n".join(line for line in lines if line))
    if isinstance(content.get("notes"), list) and content["notes"]:
        blocks.append("\n".join(_t(n) for n in content["notes"]))
    if content.get("signatory_role"):
        blocks.append(f"Onaylayan: {_t(content['signatory_role'])}")
    return "\n\n".join(b for b in blocks if b)
