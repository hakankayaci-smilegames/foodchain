"""Plain-text form of a generated document (no store import: app.py uses this while loading)."""

from __future__ import annotations

import os
from pathlib import Path


def documents_path(seed_path: Path) -> Path:
    """Generated document content lives next to the dataset: data/shelf.json -> data/shelf-documents.json."""
    override = os.environ.get("FOODCHAIN_DOCUMENTS")
    return Path(override) if override else seed_path.with_name(f"{seed_path.stem}-documents.json")


def content_text(content: dict) -> str:
    blocks = [content.get("title", "").strip()]
    for section in content.get("sections", []):
        blocks.append("\n".join([section.get("heading", "").strip(), *[p.strip() for p in section.get("paragraphs", [])]]).strip())
    table = content.get("table") or {}
    if table.get("rows"):
        lines = [" | ".join(table.get("columns", []))] + [" | ".join(str(c) for c in row) for row in table["rows"]]
        blocks.append("\n".join(line for line in lines if line))
    if content.get("notes"):
        blocks.append("\n".join(n.strip() for n in content["notes"]))
    if content.get("signatory_role"):
        blocks.append(f"Onaylayan: {content['signatory_role'].strip()}")
    return "\n\n".join(b for b in blocks if b)
