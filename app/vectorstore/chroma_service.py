from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb

from app.ingestion.chunking import Chunk

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RetrievedChunk:
    """A chunk returned from a vector-search query, with its source metadata."""

    text: str
    chunk_id: str
    document_id: str
    document_name: str
    page_number: int
    distance: float  # ChromaDB cosine distance; lower = more relevant


class ChromaService:
    """Persistence + semantic search over document chunks using ChromaDB.

    Chunk text is stored alongside real metadata so that citations can later
    be reconstructed exactly from what was retrieved (never fabricated).
    """

    def __init__(self, persist_dir: Path, collection_name: str = "documents"):
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name
        self._client = chromadb.PersistentClient(path=str(self.persist_dir))
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    @property
    def collection(self):
        return self._collection

    def count(self) -> int:
        return self._collection.count()

    def add_chunks(self, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        """Add chunks with pre-computed embeddings into the collection."""
        if not chunks:
            return
        self._collection.add(
            ids=[chunk.chunk_id for chunk in chunks],
            documents=[chunk.text for chunk in chunks],
            metadatas=[dict(chunk.metadata) for chunk in chunks],
            embeddings=embeddings,
        )

    def query(
        self,
        query_embedding: list[float],
        top_k: int,
        document_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        """Semantic top-k search, optionally restricted to certain documents."""
        n_results = max(1, int(top_k))
        where: dict[str, Any] | None = None
        if document_ids:
            where = {"document_id": {"$in": document_ids}}

        result = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        documents = (result.get("documents") or [[]])[0]
        metadatas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        ids = (result.get("ids") or [[]])[0]

        matched: list[RetrievedChunk] = []
        for idx, text in enumerate(documents):
            meta = metadatas[idx] or {}
            matched.append(
                RetrievedChunk(
                    text=text or "",
                    chunk_id=ids[idx] if idx < len(ids) else meta.get("chunk_id", ""),
                    document_id=meta.get("document_id", ""),
                    document_name=meta.get("document_name", ""),
                    page_number=int(meta.get("page_number", 0)),
                    distance=float(distances[idx]) if idx < len(distances) else float("nan"),
                )
            )
        return matched

    def delete_document(self, document_id: str) -> None:
        """Remove all chunks belonging to a document from the collection."""
        self._collection.delete(where={"document_id": document_id})

    def list_document_ids(self) -> list[str]:
        """Distinct document_ids present in the collection."""
        result = self._collection.get(include=["metadatas"])
        ids = {meta.get("document_id") for meta in (result.get("metadatas") or []) if meta}
        return [doc_id for doc_id in sorted(ids) if doc_id]