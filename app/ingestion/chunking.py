from __future__ import annotations

from dataclasses import dataclass, field

from app.ingestion.loaders import ExtractedPage


@dataclass(frozen=True)
class Chunk:
    """A single chunk of text tagged with its provenance metadata.

    Every chunk carries enough metadata to map it back to its source
    document and page — used later for real source citations.
    """

    text: str
    document_id: str
    document_name: str
    page_number: int
    chunk_id: str
    metadata: dict = field(default_factory=dict)


class TextChunker:
    """Split extracted page text into overlapping chunks.

    Chunking is a parameter-studied step in RAG, so size and overlap are
    configurable here (from centralized config) rather than hard-coded.
    Every chunk stays within a single page so metadata stays accurate.
    """

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if chunk_overlap < 0:
            raise ValueError("chunk_overlap must be non-negative")
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def _split_text(self, text: str) -> list[str]:
        if not text:
            return []
        step = self.chunk_size - self.chunk_overlap
        chunks = []
        start = 0
        size = len(text)
        while start < size:
            end = start + self.chunk_size
            chunk = text[start:end]
            chunks.append(chunk)
            if end >= size:
                break
            start += step
        return chunks

    def build_chunks(
        self,
        pages: list[ExtractedPage],
        document_id: str,
        document_name: str,
    ) -> list[Chunk]:
        chunks: list[Chunk] = []
        for page in pages:
            for piece in self._split_text(page.text):
                chunk_id = f"{document_id}:p{page.page_number}:{len(chunks)}"
                chunks.append(
                    Chunk(
                        text=piece,
                        document_id=document_id,
                        document_name=document_name,
                        page_number=page.page_number,
                        chunk_id=chunk_id,
                        metadata={
                            "document_id": document_id,
                            "document_name": document_name,
                            "page_number": page.page_number,
                            "chunk_id": chunk_id,
                        },
                    )
                )
        return chunks