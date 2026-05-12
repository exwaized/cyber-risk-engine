"""
rag/embedder.py - OpenAI text-embedding-3-large embeddings with batching.
"""
from __future__ import annotations
import asyncio
import structlog
from openai import AsyncOpenAI

logger = structlog.get_logger(__name__)
_client = AsyncOpenAI()
EMBED_MODEL = "text-embedding-3-large"
EMBED_DIM = 3072
BATCH_SIZE = 100


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a list of texts in batches. Returns list of float vectors."""
    if not texts:
        return []
    all_embeddings: list[list[float]] = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        response = await _client.embeddings.create(model=EMBED_MODEL, input=batch)
        all_embeddings.extend([d.embedding for d in response.data])
        logger.debug("embedder.batch", batch_num=i // BATCH_SIZE + 1, size=len(batch))
    return all_embeddings


async def embed_single(text: str) -> list[float]:
    result = await embed_texts([text])
    return result[0]
