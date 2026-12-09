from __future__ import annotations

import pytest

from app.ingestion.chunking import TextChunker
from app.ingestion.loaders import ExtractedPage


def _pages(texts: list[str]) -> list[ExtractedPage]:
    return [
        ExtractedPage(page_number=i + 1, text=text) for i, text in enumerate(texts)
    ]


class TestChunkerConfiguration:
    def test_defaults(self) -> None:
        chunker = TextChunker()
        assert chunker.chunk_size == 500
        assert chunker.chunk_overlap == 50

    def test_rejects_negative_chunk_size(self) -> None:
        with pytest.raises(ValueError):
            TextChunker(chunk_size=0)

    def test_rejects_negative_overlap(self) -> None:
        with pytest.raises(ValueError):
            TextChunker(chunk_size=100, chunk_overlap=-1)

    def test_rejects_overlap_geq_size(self) -> None:
        with pytest.raises(ValueError):
            TextChunker(chunk_size=100, chunk_overlap=100)


class TestSplitText:
    def test_empty_text_yields_no_chunks(self) -> None:
        chunker = TextChunker(chunk_size=10, chunk_overlap=2)
        assert chunker._split_text("") == []

    def test_short_text_is_single_chunk(self) -> None:
        chunker = TextChunker(chunk_size=50, chunk_overlap=5)
        chunks = chunker._split_text("hello world")
        assert chunks == ["hello world"]

    def test_long_text_is_split_into_chunks(self) -> None:
        text = "x" * 1000
        chunker = TextChunker(chunk_size=200, chunk_overlap=40)
        chunks = chunker._split_text(text)
        assert len(chunks) > 1
        assert all(len(c) <= 200 for c in chunks)

    def test_overlap_provides_continuity(self) -> None:
        # The marker sits fully inside the second chunk thanks to overlap.
        text = "A" * 6 + "|MARKER|" + "B" * 20
        chunker = TextChunker(chunk_size=10, chunk_overlap=4)
        chunks = chunker._split_text(text)
        assert any("|MARKER|" in c for c in chunks)
        assert chunks[1].startswith("|MARKER|")


class TestBuildChunksMetadata:
    def test_metadata_preserves_provenance(self) -> None:
        chunker = TextChunker(chunk_size=10, chunk_overlap=2)
        chunks = chunker.build_chunks(
            _pages(["page one content", "page two content"]),
            document_id="doc-123",
            document_name="report.pdf",
        )
        assert len(chunks) >= 2
        for chunk in chunks:
            assert chunk.document_id == "doc-123"
            assert chunk.document_name == "report.pdf"
            assert chunk.metadata["document_id"] == "doc-123"
            assert chunk.metadata["document_name"] == "report.pdf"
            assert chunk.chunk_id in chunk.metadata["chunk_id"]
            assert 1 <= chunk.page_number <= 2

    def test_page_numbers_are_preserved(self) -> None:
        chunker = TextChunker(chunk_size=5, chunk_overlap=1)
        chunks = chunker.build_chunks(
            _pages(["page-number-one", "page-number-two"]),
            document_id="d",
            document_name="multi.pdf",
        )
        page_numbers = {c.page_number for c in chunks}
        assert page_numbers == {1, 2}
        assert all(c.metadata["page_number"] == c.page_number for c in chunks)

    def test_chunk_ids_unique(self) -> None:
        chunker = TextChunker(chunk_size=5, chunk_overlap=1)
        chunks = chunker.build_chunks(
            _pages(["abcde fghij klmno", "pqrst uvwxyz"]),
            document_id="d-x",
            document_name="unique.pdf",
        )
        ids = [c.chunk_id for c in chunks]
        assert len(ids) == len(set(ids))

    def test_empty_pages_skipped(self) -> None:
        chunker = TextChunker(chunk_size=100, chunk_overlap=10)
        chunks = chunker.build_chunks(
            _pages(["", "has content"]),
            document_id="d",
            document_name="empty.pdf",
        )
        assert all(c.text.strip() for c in chunks)