"""
rag/retriever.py - Hybrid BM25 + pgvector ANN retrieval with cross-encoder reranking.
RRF (Reciprocal Rank Fusion) merges the two ranked lists.
"""
from __future__ import annotations
import os
import asyncio
import structlog
import asyncpg
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder
from rag.embedder import embed_single
from api.schemas import CitedChunk

logger = structlog.get_logger(__name__)
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
_reranker: CrossEncoder | None = None


def _get_reranker() -> CrossEncoder:
    global _reranker
    if _reranker is None:
        _reranker = CrossEncoder(RERANKER_MODEL)
    return _reranker


def _rrf(ranked_lists: list[list[str]], k: int = 60) -> dict[str, float]:
    """Reciprocal Rank Fusion over multiple ranked lists of doc IDs."""
    scores: dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, doc_id in enumerate(ranked, 1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return scores


class HybridRetriever:
    def __init__(self):
        self._dsn = os.environ.get("POSTGRES_DSN", "")

    async def _get_conn(self):
        return await asyncpg.connect(self._dsn)

    async def retrieve(self, query: str, top_k: int = 5) -> list[CitedChunk]:
        """
        1. Vector search via pgvector (ANN cosine similarity)
        2. BM25 keyword search over stored chunk texts
        3. RRF merge
        4. Cross-encoder rerank
        5. Return top_k CitedChunks
        """
        try:
            conn = await self._get_conn()
            query_vec = await embed_single(query)

            # ── Vector search ───────────────────────────────────────────────
            vec_rows = await conn.fetch(
                """
                SELECT chunk_id, document_id, source_name, source_type,
                       chunk_text, page_number, confidence,
                       1 - (embedding <=> $1::vector) AS score
                FROM document_chunks
                ORDER BY embedding <=> $1::vector
                LIMIT 20
                """,
                query_vec,
            )

            # ── BM25 keyword search ─────────────────────────────────────────
            all_rows = await conn.fetch(
                "SELECT chunk_id, chunk_text FROM document_chunks LIMIT 5000"
            )
            await conn.close()

            corpus = [r["chunk_text"].split() for r in all_rows]
            ids = [r["chunk_id"] for r in all_rows]
            bm25 = BM25Okapi(corpus)
            bm25_scores = bm25.get_scores(query.split())
            bm25_ranked = [ids[i] for i in sorted(range(len(ids)),
                                                    key=lambda x: bm25_scores[x], reverse=True)[:20]]

            vec_ranked = [r["chunk_id"] for r in vec_rows]

            # ── RRF merge ───────────────────────────────────────────────────
            fused = _rrf([vec_ranked, bm25_ranked])
            top_ids = sorted(fused, key=lambda x: fused[x], reverse=True)[:20]

            # Build lookup
            row_map = {r["chunk_id"]: r for r in vec_rows}

            # ── Rerank ──────────────────────────────────────────────────────
            candidates = [row_map[cid] for cid in top_ids if cid in row_map]
            if not candidates:
                return []

            reranker = _get_reranker()
            pairs = [(query, c["chunk_text"]) for c in candidates]
            rerank_scores = reranker.predict(pairs)
            reranked = sorted(zip(candidates, rerank_scores), key=lambda x: x[1], reverse=True)

            results: list[CitedChunk] = []
            for row, score in reranked[:top_k]:
                results.append(CitedChunk(
                    document_id=row["document_id"],
                    source_name=row["source_name"],
                    source_type=row["source_type"],
                    excerpt=row["chunk_text"][:300],
                    page_number=row.get("page_number"),
                    confidence=round(float(score), 4),
                ))

            logger.info("retriever.complete", returned=len(results))
            return results

        except Exception as exc:
            logger.error("retriever.error", error=str(exc))
            return []
