from __future__ import annotations

from app.documents.document_repository import DocumentRecord, DocumentRepository


def _make_record(doc_id: str, filename: str, file_hash: str) -> DocumentRecord:
    return DocumentRecord(
        document_id=doc_id,
        filename=filename,
        file_path=None,
        file_hash=file_hash,
        num_pages=2,
        num_chunks=4,
        status="indexed",
        created_at="",
        updated_at="",
    )


class TestRepositoryBasics:
    def test_insert_and_find_by_hash(self, tmp_path) -> None:
        repo = DocumentRepository(tmp_path / "repo.db")
        record = _make_record("id-1", "a.pdf", "hash-a")
        saved = repo.insert(record)
        found = repo.find_by_hash("hash-a")
        assert found is not None
        assert found.document_id == "id-1"
        assert found.created_at  # populated by insert

    def test_find_by_id(self, tmp_path) -> None:
        repo = DocumentRepository(tmp_path / "repo.db")
        repo.insert(_make_record("id-2", "b.pdf", "hash-b"))
        found = repo.find_by_id("id-2")
        assert found is not None
        assert found.filename == "b.pdf"

    def test_list_all_returns_empty_for_fresh_db(self, tmp_path) -> None:
        repo = DocumentRepository(tmp_path / "repo.db")
        assert repo.list_all() == []

    def test_list_all_returns_inserted(self, tmp_path) -> None:
        repo = DocumentRepository(tmp_path / "repo.db")
        repo.insert(_make_record("id-1", "a.pdf", "h1"))
        repo.insert(_make_record("id-2", "b.pdf", "h2"))
        docs = repo.list_all()
        assert len(docs) == 2

    def test_delete_removes_record(self, tmp_path) -> None:
        repo = DocumentRepository(tmp_path / "repo.db")
        repo.insert(_make_record("id-1", "a.pdf", "h1"))
        assert repo.delete("id-1") is True
        assert repo.find_by_id("id-1") is None
        assert repo.delete("id-1") is False


class TestDuplicateHashConstraint:
    def test_unique_hash_prevents_second_insert(self, tmp_path) -> None:
        import pytest

        from sqlite3 import IntegrityError

        repo = DocumentRepository(tmp_path / "repo.db")
        repo.insert(_make_record("id-1", "a.pdf", "same-hash"))
        with pytest.raises(IntegrityError):
            repo.insert(_make_record("id-2", "b.pdf", "same-hash"))