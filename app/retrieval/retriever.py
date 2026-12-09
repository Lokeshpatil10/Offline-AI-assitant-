from __future__ import annotations

from app.embeddings.embedding_service import EmbeddingService
from app.vectorstore.chroma_service import ChromaService, RetrievedChunk


class Retriever:
    """Semantic retrieval pipeline (independently testable).

    Question -> embed -> top-k search -> ranked chunks with metadata.
    Nothing here depends on the UI or the LLM.
    """

    def __init__(self, embeddings: EmbeddingService, vector_store: ChromaService):
        self.embeddings = embeddings
        self.vector_store = vector_store

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
        document_ids: list[str] | None = None,
    ) -> list[RetrievedChunk]:
        if not query.strip():
            return []
        query_vector = self.embeddings.embed_query(query.strip())
        k = top_k if top_k is not None else 4
        return self.vector_store.query(query_vector, top_k=k, document_ids=document_ids)