from __future__ import annotations

import shutil

import pytest

from app.core.config import Settings, load_settings
from app.documents.document_service import DocumentService
from app.ingestion.exceptions import DuplicateDocumentError, ValidationError
from app.ingestion.loaders import PDFLoadError
from tests.helpers import make_sample_pdf


def _make_settings(tmp_path) -> Settings:
    from dataclasses import replace

    base = load_settings()
    return replace(
        base,
        data_dir=tmp_path / "data",
        documents_dir=tmp_path / "data" / "documents",
        chroma_dir=tmp_path / "data" / "chroma",
        log_dir=tmp_path / "data" / "logs",
        db_path=tmp_path / "data" / "app.db",
    )


class TestIngestion:
    def test_ingest_successful(self, tmp_path) -> None:
        pdf = make_sample_pdf(tmp_path / "sample.pdf", pages=["Content alpha.", "Content beta."])
        service = DocumentService(_make_settings(tmp_path))

        result = service.ingest_file(pdf)

        assert result.status == "indexed"
        assert result.record.filename == "sample.pdf"
        assert result.record.num_pages == 2
        assert result.record.num_chunks > 0
        assert result.chunks
        assert all(c.document_id == result.record.document_id for c in result.chunks)

    def test_stored_copy_exists(self, tmp_path) -> None:
        pdf = make_sample_pdf(tmp_path / "sample.pdf", page_count=1)
        settings = _make_settings(tmp_path)
        service = DocumentService(settings)

        result = service.ingest_file(pdf)
        stored = settings.documents_dir / f"{result.record.document_id}.pdf"
        assert stored.exists()

    def test_list_documents_after_ingest(self, tmp_path) -> None:
        pdf = make_sample_pdf(tmp_path / "a.pdf", page_count=1)
        service = DocumentService(_make_settings(tmp_path))
        service.ingest_file(pdf)
        docs = service.list_documents()
        assert len(docs) == 1
        assert docs[0].filename == "a.pdf"


class TestDuplicateDetection:
    def test_second_ingest_of_same_content_raises(self, tmp_path) -> None:
        pdf = make_sample_pdf(tmp_path / "doc.pdf", page_count=1)
        service = DocumentService(_make_settings(tmp_path))
        service.ingest_file(pdf)

        with pytest.raises(DuplicateDocumentError, match="duplicate"):
            service.ingest_file(pdf)

    def test_same_content_different_name_is_still_duplicate(self, tmp_path) -> None:
        pdf_a = make_sample_pdf(tmp_path / "first.pdf", page_count=1)
        pdf_b = tmp_path / "rename.pdf"
        shutil.copy2(pdf_a, pdf_b)  # identical bytes, different filename
        service = DocumentService(_make_settings(tmp_path))
        service.ingest_file(pdf_a)
        with pytest.raises(DuplicateDocumentError):
            service.ingest_file(pdf_b)


class TestValidationRejection:
    def test_non_pdf_rejected(self, tmp_path) -> None:
        txt = tmp_path / "note.txt"
        txt.write_text("hello", encoding="utf-8")
        service = DocumentService(_make_settings(tmp_path))
        with pytest.raises(ValidationError):
            service.ingest_file(txt)

    def test_corrupt_pdf_rejected(self, tmp_path) -> None:
        corrupt = tmp_path / "bad.pdf"
        corrupt.write_bytes(b"%PDF-1.4\nbroken headers")
        service = DocumentService(_make_settings(tmp_path))
        with pytest.raises(PDFLoadError):
            service.ingest_file(corrupt)


class TestEmptyScannedPDF:
    def test_scanned_pdf_with_no_text_raises(self, tmp_path) -> None:
        pdf = make_sample_pdf(tmp_path / "scanned.pdf", pages=[""])
        service = DocumentService(_make_settings(tmp_path))
        with pytest.raises(PDFLoadError, match="scanned"):
            service.ingest_file(pdf)


class TestDeletion:
    def test_delete_removes_record_and_file(self, tmp_path) -> None:
        pdf = make_sample_pdf(tmp_path / "sample.pdf", page_count=1)
        settings = _make_settings(tmp_path)
        service = DocumentService(settings)
        result = service.ingest_file(pdf)
        stored = settings.documents_dir / f"{result.record.document_id}.pdf"

        assert service.delete_document(result.record.document_id) is True
        assert service.list_documents() == []
        assert not stored.exists()
        assert service.delete_document(result.record.document_id) is False

    def test_is_duplicate_after_processing(self, tmp_path) -> None:
        pdf = make_sample_pdf(tmp_path / "d.pdf", page_count=1)
        service = DocumentService(_make_settings(tmp_path))
        assert service.is_duplicate(pdf) is False
        service.ingest_file(pdf)
        assert service.is_duplicate(pdf) is True


from app.ingestion.chunking import Chunk  # noqa: E402
from app.vectorstore.chroma_service import ChromaService  # noqa: E402


class _FakeEmbeddings:
    def embed_texts(self, texts) -> list[list[float]]:
        dim = 6
        out = []
        for text in texts:
            vec = [0.0] * dim
            for i, char in enumerate(text.lower()):
                vec[i % dim] += (ord(char) % 3) + 1
            out.append(vec)
        return out


class TestIndexingWiring:
    def test_ingest_indexes_into_vector_store(self, tmp_path) -> None:
        settings = _make_settings(tmp_path)
        store = ChromaService(tmp_path / "chroma")
        service = DocumentService(
            settings,
            embedding_service=_FakeEmbeddings(),
            vector_store=store,
        )
        pdf = make_sample_pdf(tmp_path / "indexed.pdf", pages=["cats chase mice in the garden."])
        result = service.ingest_file(pdf)
        assert store.count() == result.record.num_chunks
        assert result.record.document_id in store.list_document_ids()

    def test_delete_cleans_vector_store(self, tmp_path) -> None:
        settings = _make_settings(tmp_path)
        store = ChromaService(tmp_path / "chroma")
        service = DocumentService(
            settings,
            embedding_service=_FakeEmbeddings(),
            vector_store=store,
        )
        pdf = make_sample_pdf(tmp_path / "del.pdf", page_count=1)
        result = service.ingest_file(pdf)
        assert store.count() > 0
        service.delete_document(result.record.document_id)
        assert store.count() == 0

    def test_chunks_render_into_chroma_types(self, tmp_path) -> None:
        settings = _make_settings(tmp_path)
        store = ChromaService(tmp_path / "chroma")
        service = DocumentService(
            settings,
            embedding_service=_FakeEmbeddings(),
            vector_store=store,
        )
        pdf = make_sample_pdf(tmp_path / "types.pdf", pages=["page one", "page two"])
        result = service.ingest_file(pdf)
        assert isinstance(result.chunks, list)
        assert all(isinstance(c, Chunk) for c in result.chunks)