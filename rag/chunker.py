"""
rag/chunker.py - Semantic chunking with metadata attachment.
"""
from __future__ import annotations
import re
import hashlib
from dataclasses import dataclass, field


@dataclass
class Chunk:
    text: str
    document_id: str
    source_name: str
    source_type: str
    chunk_index: int
    page_number: int | None = None
    vendor_name: str | None = None
    date: str | None = None
    chunk_id: str = field(init=False)

    def __post_init__(self):
        self.chunk_id = hashlib.sha256(
            f"{self.document_id}:{self.chunk_index}:{self.text[:50]}".encode()
        ).hexdigest()[:16]


class SemanticChunker:
    """
    Splits documents on semantic boundaries (paragraphs / section headings)
    rather than fixed token windows. Falls back to sliding window for dense text.
    """

    def __init__(self, max_tokens: int = 512, overlap_tokens: int = 64):
        self.max_tokens = max_tokens
        self.overlap_tokens = overlap_tokens
        # Approx: 1 token ≈ 4 chars
        self._max_chars = max_tokens * 4
        self._overlap_chars = overlap_tokens * 4

    def chunk(
        self,
        text: str,
        document_id: str,
        source_name: str,
        source_type: str,
        metadata: dict | None = None,
    ) -> list[Chunk]:
        metadata = metadata or {}
        raw_segments = self._split_semantic(text)
        chunks: list[Chunk] = []
        idx = 0
        for seg in raw_segments:
            if len(seg) <= self._max_chars:
                chunks.append(Chunk(
                    text=seg.strip(),
                    document_id=document_id,
                    source_name=source_name,
                    source_type=source_type,
                    chunk_index=idx,
                    page_number=metadata.get("page_number"),
                    vendor_name=metadata.get("vendor_name"),
                    date=metadata.get("date"),
                ))
                idx += 1
            else:
                # Sliding window for long segments
                for sub in self._sliding_window(seg):
                    chunks.append(Chunk(
                        text=sub.strip(),
                        document_id=document_id,
                        source_name=source_name,
                        source_type=source_type,
                        chunk_index=idx,
                        page_number=metadata.get("page_number"),
                        vendor_name=metadata.get("vendor_name"),
                        date=metadata.get("date"),
                    ))
                    idx += 1
        return [c for c in chunks if len(c.text) > 50]

    def _split_semantic(self, text: str) -> list[str]:
        """Split on double newlines, markdown headers, or sentence boundaries."""
        # Try paragraph split first
        paragraphs = re.split(r"\n\s*\n", text)
        if len(paragraphs) > 1:
            return [p.strip() for p in paragraphs if p.strip()]
        # Fall back to sentence split
        sentences = re.split(r"(?<=[.!?])\s+", text)
        return self._merge_sentences(sentences)

    def _merge_sentences(self, sentences: list[str]) -> list[str]:
        groups, current = [], ""
        for s in sentences:
            if len(current) + len(s) < self._max_chars:
                current += " " + s
            else:
                if current:
                    groups.append(current.strip())
                current = s
        if current:
            groups.append(current.strip())
        return groups

    def _sliding_window(self, text: str) -> list[str]:
        windows = []
        start = 0
        while start < len(text):
            end = start + self._max_chars
            windows.append(text[start:end])
            start += self._max_chars - self._overlap_chars
        return windows
