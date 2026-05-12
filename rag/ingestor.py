"""
rag/ingestor.py - Parses documents, chunks them, embeds, and stores in pgvector.
"""
from __future__ import annotations
import os
import uuid
import base64
import io
import structlog
import asyncpg
from rag.chunker import SemanticChunker
from rag.embedder import embed_texts

logger = structlog.get_logger(__name__)


async def _get_conn():
    return await asyncpg.connect(os.environ.get("POSTGRES_DSN", ""))


async def ensure_schema():
    """Create pgvector table if not exists."""
    conn = await _get_conn()
    await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS document_chunks (
            chunk_id        TEXT PRIMARY KEY,
            document_id     TEXT NOT NULL,
            source_name     TEXT NOT NULL,
            source_type     TEXT NOT NULL,
            chunk_text      TEXT NOT NULL,
            chunk_index     INT,
            page_number     INT,
            vendor_name     TEXT,
            date            TEXT,
            confidence      FLOAT DEFAULT 1.0,
            embedding       vector(3072)
        )
    """)
    await conn.execute("""
        CREATE INDEX IF NOT EXISTS chunks_embedding_idx
        ON document_chunks USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100)
    """)
    await conn.close()
    logger.info("ingestor.schema_ready")


def _extract_text(file_base64: str | None, file_url: str | None, document_type: str) -> str:
    """Extract plain text from uploaded file (PDF or text)."""
    if file_base64:
        raw = base64.b64decode(file_base64)
        # Try PDF
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(raw))
            return "\n\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            pass
        # Fallback: treat as UTF-8 text
        return raw.decode("utf-8", errors="replace")
    if file_url:
        import httpx
        resp = httpx.get(file_url, timeout=30)
        resp.raise_for_status()
        return resp.text
    return ""


async def ingest_document(
    document_type: str,
    source_name: str,
    file_base64: str | None = None,
    file_url: str | None = None,
    metadata: dict | None = None,
) -> tuple[str, int]:
    """
    Main ingestion entry point.
    Returns (document_id, chunks_created).
    """
    metadata = metadata or {}
    document_id = str(uuid.uuid4())

    text = _extract_text(file_base64, file_url, document_type)
    if not text.strip():
        raise ValueError("Could not extract text from document")

    chunker = SemanticChunker()
    chunks = chunker.chunk(
        text=text,
        document_id=document_id,
        source_name=source_name,
        source_type=document_type,
        metadata=metadata,
    )

    if not chunks:
        return document_id, 0

    texts = [c.text for c in chunks]
    embeddings = await embed_texts(texts)

    conn = await _get_conn()
    records = [
        (
            c.chunk_id, document_id, source_name, document_type,
            c.text, c.chunk_index, c.page_number,
            c.vendor_name, c.date, 1.0, emb,
        )
        for c, emb in zip(chunks, embeddings)
    ]

    await conn.executemany(
        """
        INSERT INTO document_chunks
            (chunk_id, document_id, source_name, source_type, chunk_text,
             chunk_index, page_number, vendor_name, date, confidence, embedding)
        VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11::vector)
        ON CONFLICT (chunk_id) DO NOTHING
        """,
        records,
    )
    await conn.close()

    logger.info("ingestor.complete", document_id=document_id, chunks=len(chunks))
    return document_id, len(chunks)
