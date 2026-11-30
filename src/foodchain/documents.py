"""Immutable evidence versions, manifests, chunks, and integrity checks."""

import hashlib
import re
import sqlite3
from collections.abc import Callable, Iterable
from contextlib import AbstractContextManager

from pydantic import BaseModel, ConfigDict


ConnectionFactory = Callable[[], AbstractContextManager[sqlite3.Connection]]


class DocumentManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: str
    version: int
    sha256: str
    schema_version: str
    media_type: str
    byte_length: int
    access_class: str
    source_evidence_id: str
    created_at: str
    synthetic: bool


class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str
    version: int
    sha256: str
    ordinal: int
    text: str
    synthetic: bool


def _chunks(text: str, max_chars: int = 720, overlap: int = 96) -> list[str]:
    """Split deterministically on sentence/paragraph boundaries with bounded size."""
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    sentences = [sentence.strip() for part in paragraphs
                 for sentence in re.split(r"(?<=[.!?])\s+", part) if sentence.strip()]
    result: list[str] = []
    current = ""
    for sentence in sentences or ([text.strip()] if text.strip() else []):
        while len(sentence) > max_chars:
            if current:
                result.append(current)
                current = current[-overlap:]
            result.append(sentence[:max_chars])
            sentence = sentence[max_chars - overlap:]
        candidate = f"{current} {sentence}".strip()
        if current and len(candidate) > max_chars:
            result.append(current)
            current = f"{current[-overlap:]} {sentence}".strip()
        else:
            current = candidate
    if current:
        result.append(current)
    return result


def sync_evidence_documents(connect: ConnectionFactory, evidence_items: Iterable[dict]) -> None:
    """Append a new immutable version only when a source evidence body changes."""
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS document_versions (
            document_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            sha256 TEXT NOT NULL,
            media_type TEXT NOT NULL,
            schema_version TEXT NOT NULL,
            byte_length INTEGER NOT NULL,
            access_class TEXT NOT NULL,
            source_evidence_id TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            synthetic INTEGER NOT NULL,
            body TEXT NOT NULL,
            PRIMARY KEY(document_id, version),
            UNIQUE(document_id, sha256)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS document_chunks (
            chunk_id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            ordinal INTEGER NOT NULL,
            text TEXT NOT NULL,
            FOREIGN KEY(document_id, version) REFERENCES document_versions(document_id, version)
        )""")
        con.execute("""CREATE TRIGGER IF NOT EXISTS document_versions_append_only_update
            BEFORE UPDATE ON document_versions BEGIN SELECT RAISE(ABORT, 'document versions are append-only'); END""")
        con.execute("""CREATE TRIGGER IF NOT EXISTS document_versions_append_only_delete
            BEFORE DELETE ON document_versions BEGIN SELECT RAISE(ABORT, 'document versions are append-only'); END""")
        con.execute("""CREATE TRIGGER IF NOT EXISTS document_chunks_append_only_update
            BEFORE UPDATE ON document_chunks BEGIN SELECT RAISE(ABORT, 'document chunks are append-only'); END""")
        con.execute("""CREATE TRIGGER IF NOT EXISTS document_chunks_append_only_delete
            BEFORE DELETE ON document_chunks BEGIN SELECT RAISE(ABORT, 'document chunks are append-only'); END""")
        for evidence in evidence_items:
            document_id = evidence["id"]
            body = evidence["body"].strip()
            encoded = body.encode("utf-8")
            digest = hashlib.sha256(encoded).hexdigest()
            existing = con.execute(
                "SELECT version FROM document_versions WHERE document_id=? AND sha256=?",
                (document_id, digest),
            ).fetchone()
            if existing:
                continue
            row = con.execute(
                "SELECT COALESCE(MAX(version), 0) + 1 AS next_version FROM document_versions WHERE document_id=?",
                (document_id,),
            ).fetchone()
            version = row["next_version"]
            con.execute("""INSERT INTO document_versions
                (document_id, version, sha256, media_type, schema_version, byte_length, access_class,
                 source_evidence_id, synthetic, body)
                VALUES (?, ?, ?, 'text/plain; charset=utf-8', '1.0', ?, 'public_demo', ?, 1, ?)""",
                (document_id, version, digest, len(encoded), document_id, body),
            )
            for ordinal, chunk_text in enumerate(_chunks(body)):
                chunk_id = hashlib.sha256(
                    f"{document_id}:{version}:{ordinal}:{chunk_text}".encode("utf-8")
                ).hexdigest()
                con.execute("""INSERT INTO document_chunks
                    (chunk_id, document_id, version, ordinal, text) VALUES (?, ?, ?, ?, ?)""",
                    (chunk_id, document_id, version, ordinal, chunk_text),
                )


def latest_manifests(connect: ConnectionFactory, document_id: str | None = None) -> list[dict]:
    with connect() as con:
        if document_id:
            rows = con.execute("""SELECT d.document_id, d.version, d.sha256, d.schema_version, d.media_type,
                d.byte_length, d.access_class, d.source_evidence_id, d.created_at, d.synthetic
                FROM document_versions d
                WHERE d.document_id=? AND d.version=(SELECT MAX(v.version) FROM document_versions v WHERE v.document_id=d.document_id)
                ORDER BY d.document_id""", (document_id,)).fetchall()
        else:
            rows = con.execute("""SELECT d.document_id, d.version, d.sha256, d.schema_version, d.media_type,
                d.byte_length, d.access_class, d.source_evidence_id, d.created_at, d.synthetic
                FROM document_versions d
                WHERE d.version=(SELECT MAX(v.version) FROM document_versions v WHERE v.document_id=d.document_id)
                ORDER BY d.document_id""").fetchall()
    manifests = [dict(row) for row in rows]
    for manifest in manifests:
        manifest["synthetic"] = bool(manifest["synthetic"])
    return manifests


def verify_document(connect: ConnectionFactory, document_id: str, version: int | None = None) -> dict | None:
    with connect() as con:
        if version is None:
            row = con.execute("""SELECT * FROM document_versions WHERE document_id=?
                ORDER BY version DESC LIMIT 1""", (document_id,)).fetchone()
        else:
            row = con.execute("SELECT * FROM document_versions WHERE document_id=? AND version=?",
                              (document_id, version)).fetchone()
    if row is None:
        return None
    body_bytes = row["body"].encode("utf-8")
    computed = hashlib.sha256(body_bytes).hexdigest()
    return {
        "document_id": row["document_id"],
        "version": row["version"],
        "created_at": row["created_at"],
        "stored_sha256": row["sha256"],
        "schema_version": row["schema_version"],
        "computed_sha256": computed,
        "byte_length": len(body_bytes),
        "integrity_status": "matches_manifest" if computed == row["sha256"] and len(body_bytes) == row["byte_length"] else "mismatch",
        "anchor_status": "not_anchored",
        "synthetic": bool(row["synthetic"]),
    }


def search_chunks(connect: ConnectionFactory, evidence_ids: set[str], query: str,
                 limit: int = 8) -> tuple[list[DocumentChunk], list[str]]:
    """Small-corpus deterministic lexical retrieval restricted to graph evidence."""
    if not evidence_ids:
        return [], []
    query_terms = {term.casefold() for term in re.findall(r"[\wçğıöşüÇĞİÖŞÜ]+", query) if len(term) > 2}
    if not query_terms:
        query_terms = set()
    placeholders = ",".join("?" for _ in evidence_ids)
    args = tuple(sorted(evidence_ids))
    with connect() as con:
        rows = con.execute(f"""SELECT c.chunk_id, c.document_id, c.version, c.ordinal, c.text,
            d.sha256, d.synthetic, d.body, d.byte_length FROM document_chunks c JOIN document_versions d
            ON d.document_id=c.document_id AND d.version=c.version
            WHERE c.document_id IN ({placeholders})
            AND c.version=(SELECT MAX(v.version) FROM document_versions v WHERE v.document_id=c.document_id)""",
            args,
        ).fetchall()
    ranked = []
    integrity_mismatches: set[str] = set()
    for row in rows:
        body = row["body"].encode("utf-8")
        if hashlib.sha256(body).hexdigest() != row["sha256"] or len(body) != row["byte_length"]:
            integrity_mismatches.add(row["document_id"])
            continue
        expected_chunks = _chunks(row["body"])
        expected_chunk = expected_chunks[row["ordinal"]] if row["ordinal"] < len(expected_chunks) else None
        expected_id = hashlib.sha256(
            f"{row['document_id']}:{row['version']}:{row['ordinal']}:{row['text']}".encode("utf-8")
        ).hexdigest()
        if row["text"] != expected_chunk or row["chunk_id"] != expected_id:
            integrity_mismatches.add(row["document_id"])
            continue
        folded = row["text"].casefold()
        score = sum(folded.count(term) for term in query_terms)
        ranked.append((score, row["document_id"], row["ordinal"], row))
    ranked.sort(key=lambda item: (-item[0], item[1], item[2]))
    chunks = [DocumentChunk(chunk_id=row["chunk_id"], document_id=row["document_id"],
                          version=row["version"], sha256=row["sha256"], ordinal=row["ordinal"], text=row["text"],
                          synthetic=bool(row["synthetic"]))
            for _, _, _, row in ranked[:limit]]
    return chunks, sorted(integrity_mismatches)
