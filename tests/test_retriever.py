from __future__ import annotations

from app.embeddings.embedding_service import EmbeddingService
from app.ingestion.chunking import Chunk
from app.retrieval.retriever import Retriever
from app.vectorstore.chroma_service import ChromaService


def _emb(text: str) -> list[float]:
    dim = 8
    vec = [0.0] * dim
    for i, char in enumerate(text.lower()):
        vec[i % dim] += (ord(char) % 5) + 1
    return vec


class _StaticEmbeddings(EmbeddingService):
    """EmbeddingService that returns deterministic vectors; no real model."""

    def embed_texts(self, texts):
        return [_emb(text) for text in texts]

    def embed_query(self, text):
        return _emb(text)


def _chunk(text, doc_id, page, idx):
    chunk_id = f"{doc_id}:p{page}:{idx}"
    return Chunk(
        text=text,
        document_id=doc_id,
        document_name=f"{doc_id}.pdf",
        page_number=page,
        chunk_id=chunk_id,
        metadata={
            "document_id": doc_id,
            "document_name": f"{doc_id}.pdf",
            "page_number": page,
            "chunk_id": chunk_id,
        },
    )


def _make_retriever(tmp_path) -> Retriever:
    store = ChromaService(tmp_path / "chroma")
    chunks = [
        _chunk("Employees may work remotely two days each week", "hr", 17, 0),
        _chunk("Annual leave is credited at the start of the year", "hr", 4, 1),
        _chunk("Telescope calibration uses the southern sky", "astro", 9, 0),
    ]
    store.add_chunks(chunks, [_emb(c.text) for c in chunks])
    return Retriever(_StaticEmbeddings(), store)


class TestRetriever:
    def test_retrieves_relevant_chunk_for_query(self, tmp_path) -> None:
        retriever = _make_retriever(tmp_path)
        results = retriever.retrieve("remote work days")
        assert results
        assert results[0].document_id == "hr"
        assert "remotely" in results[0].text
        assert results[0].page_number == 17
        assert results[0].document_name == "hr.pdf"

    def test_respects_document_scope(self, tmp_path) -> None:
        retriever = _make_retriever(tmp_path)
        results = retriever.retrieve("remote work days", document_ids=["astro"])
        assert results
        assert all(r.document_id == "astro" for r in results)

    def test_empty_query_returns_nothing(self, tmp_path) -> None:
        retriever = _make_retriever(tmp_path)
        assert retriever.retrieve("   ") == []

    def test_top_k_limits_results(self, tmp_path) -> None:
        retriever = _make_retriever(tmp_path)
        results = retriever.retrieve("work", top_k=2)
        assert len(results) <= 2

    def test_returns_real_metadata_not_fabricated(self, tmp_path) -> None:
        retriever = _make_retriever(tmp_path)
        results = retriever.retrieve("annual leave")
        assert results
        top = results[0]
        assert top.document_id == "hr"
        assert top.page_number == 4  # matches the actual chunk metadata
        assert top.chunk_id == "hr:p4:1"