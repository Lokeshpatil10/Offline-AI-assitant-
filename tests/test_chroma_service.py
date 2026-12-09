from __future__ import annotations

from app.ingestion.chunking import Chunk
from app.vectorstore.chroma_service import ChromaService


def _chunk(text: str, doc_id: str, page: int, idx: int) -> Chunk:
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


def _emb(text: str) -> list[float]:
    """Deterministic toy embedding: char-based bag with a small dimension."""
    dim = 8
    vec = [0.0] * dim
    for i, char in enumerate(text.lower()):
        vec[i % dim] += (ord(char) % 5) + 1
    return vec


class TestChromaAddAndCount:
    def test_add_chunks_and_count(self, tmp_path) -> None:
        store = ChromaService(tmp_path / "chroma")
        assert store.count() == 0
        store.add_chunks(
            [_chunk("alpha beta", "doc-1", 1, 0), _chunk("gamma delta", "doc-1", 2, 1)],
            [_emb("alpha beta"), _emb("gamma delta")],
        )
        assert store.count() == 2


class TestChromaQuery:
    def test_query_returns_top_k_with_metadata(self, tmp_path) -> None:
        store = ChromaService(tmp_path / "chroma")
        chunks = [
            _chunk("remote work policy allows two days per week", "hr", 3, 0),
            _chunk("leave policy covers sick and casual leave", "hr", 5, 1),
            _chunk("server installation guide for linux", "it", 1, 0),
        ]
        store.add_chunks(chunks, [_emb(c.text) for c in chunks])

        results = store.query(_emb("remote work policy"), top_k=3)
        assert len(results) == 3
        assert results[0].distance <= results[-1].distance  # sorted ascending
        assert all(r.document_id == "hr" or r.document_id == "it" for r in results)
        assert all(r.chunk_id for r in results)
        assert all(r.page_number > 0 for r in results)

    def test_query_scoped_to_document(self, tmp_path) -> None:
        store = ChromaService(tmp_path / "chroma")
        chunks = [
            _chunk("remote work policy two days per week", "hr", 1, 0),
            _chunk("remote telescope astronomy data", "astro", 1, 0),
        ]
        store.add_chunks(chunks, [_emb(c.text) for c in chunks])
        results = store.query(_emb("remote work"), top_k=5, document_ids=["hr"])
        assert results
        assert all(r.document_id == "hr" for r in results)

    def test_query_with_missing_scope_returns_nothing(self, tmp_path) -> None:
        store = ChromaService(tmp_path / "chroma")
        store.add_chunks([_chunk("some text", "a", 1, 0)], [_emb("some text")])
        results = store.query(_emb("some text"), top_k=5, document_ids=["zzz-not-present"])
        assert results == []


class TestChromaDelete:
    def test_delete_document_removes_chunks(self, tmp_path) -> None:
        store = ChromaService(tmp_path / "chroma")
        store.add_chunks(
            [_chunk("one", "doc-a", 1, 0), _chunk("two", "doc-b", 1, 0)],
            [_emb("one"), _emb("two")],
        )
        assert store.count() == 2
        store.delete_document("doc-a")
        assert store.count() == 1
        remaining = store.query(_emb("one"), top_k=5)
        assert not any(r.document_id == "doc-a" for r in remaining)


class TestChromaMetadata:
    def test_list_document_ids(self, tmp_path) -> None:
        store = ChromaService(tmp_path / "chroma")
        store.add_chunks(
            [
                _chunk("one", "doc-a", 1, 0),
                _chunk("two", "doc-a", 1, 1),
                _chunk("three", "doc-b", 1, 0),
            ],
            [_emb("one"), _emb("two"), _emb("three")],
        )
        assert sorted(store.list_document_ids()) == ["doc-a", "doc-b"]

    def test_empty_store_has_no_document_ids(self, tmp_path) -> None:
        store = ChromaService(tmp_path / "chroma")
        assert store.list_document_ids() == []