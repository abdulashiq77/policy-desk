"""Idempotent document ingestion: validate, hash, embed outside DB lock, and store."""

import hashlib
import json
import re

from app import repo
from app.chunking import chunk_document
from app.db import Database
from app.domain import Invalid
from app.ports import Embedder

SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")


def parse_front_matter(raw: str) -> tuple[dict[str, str], str]:
    """Parse leading '---' key: value metadata and return (metadata, markdown_body)."""
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        raise Invalid("Document must begin with '---' front matter.")
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        raise Invalid("Front matter is missing closing '---'.")
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        if ":" not in line:
            raise Invalid("Invalid front matter line.")
        key, value = line.split(":", 1)
        meta[key.strip().lower()] = value.strip()
    if not meta.get("title") or not meta.get("department"):
        raise Invalid("Front matter requires title and department.")
    return meta, "\n".join(lines[end + 1 :]).strip()


def ingest_document(
    db: Database,
    embedder: Embedder,
    tenant_id: str,
    actor_id: str,
    doc_id: str,
    title: str,
    department: str,
    body: str,
    now: float,
) -> str:
    """Save a document and its chunks. Return 'created', 'updated', or 'unchanged'."""
    if not SAFE_ID.match(doc_id) or not title.strip() or not SAFE_ID.match(department):
        raise Invalid("Check the document id, title and department.")
    pieces = chunk_document(body)
    if not pieces:
        raise Invalid("The document has no text.")
    digest = hashlib.sha256(
        json.dumps([title, department, body, embedder.name]).encode()
    ).hexdigest()
    with db.session() as conn:
        old = conn.execute(
            "SELECT content_hash, version FROM documents WHERE tenant_id = ? AND id = ?",
            (tenant_id, doc_id),
        ).fetchone()
    if old and old["content_hash"] == digest:
        return "unchanged"
    # Slow embedding call runs outside the write transaction so readers/writers do not wait.
    vectors = embedder.embed([f"{title}. {s}. {t}" for s, t in pieces], "document")
    with db.session(write=True) as conn:
        conn.execute(
            "DELETE FROM documents WHERE tenant_id = ? AND id = ?", (tenant_id, doc_id)
        )
        conn.execute(
            "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                tenant_id,
                doc_id,
                title,
                department,
                old["version"] + 1 if old else 1,
                digest,
                now,
            ),
        )
        conn.executemany(
            "INSERT INTO chunks (tenant_id, doc_id, section, text, embedding, embed_model) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [
                (tenant_id, doc_id, section, text, json.dumps(vector), embedder.name)
                for (section, text), vector in zip(pieces, vectors, strict=True)
            ],
        )
        repo.add_audit(conn, tenant_id, actor_id, "document_saved", doc_id, now)
    return "updated" if old else "created"
