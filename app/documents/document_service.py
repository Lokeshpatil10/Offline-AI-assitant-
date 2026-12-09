from __future__ import annotations

import hashlib
import logging
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from app.core.config import Settings
from app.documents.document_repository import DocumentRecord, DocumentRepository
from app.ingestion.chunking import Chunk, TextChunker
from app.ingestion.exceptions import DuplicateDocumentError, ValidationError
from app.ingestion.loaders import PDFLoadError, load_pdf_pages
from app.ingestion.validation import validate_pdf_file

logger = logging.getLogger(__name__)


@dataclass
class IngestResult:
    """Outcome of a successful ingestion."""

    record: DocumentRecord
    chunks: list[Chunk] = field(default_factory=list)
    status: str = "indexed"


class DocumentService:
    """Coordinates the ingestion pipeline:

    validate -> hash -> duplicate check -> extract text -> chunk -> persist
    -> (optional) embed + index into the vector store.

    Deliberately separated from UI; the Streamlit layer only calls this
    service. Vector indexing is optional and injected so the service stays
    testable without heavy models.
    """

    def __init__(
        self,
        settings: Settings,
        repository: DocumentRepository | None = None,
        embedding_service=None,
        vector_store=None,
    ):
        self.settings = settings
        self.repository = repository or DocumentRepository(settings.db_path)
        self.chunker = TextChunker(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    @staticmethod
    def _sha256(file_path: Path) -> str:
        digest = hashlib.sha256()
        with open(file_path, "rb") as handle:
            for block in iter(lambda: handle.read(65536), b""):
                digest.update(block)
        return digest.hexdigest()

    def is_duplicate(self, file_path: Path) -> bool:
        """True if a file with the same content is already registered."""
        return self.repository.find_by_hash(self._sha256(file_path)) is not None

    def ingest_file(self, file_path: Path) -> IngestResult:
        """Full ingestion for a local PDF file.

        Raises:
            ValidationError: bad extension/header/size.
            DuplicateDocumentError: identical content already ingested.
            PDFLoadError: corrupted/unreadable PDF.
        """
        validate_pdf_file(file_path, max_size_mb=self.settings.max_upload_mb)

        file_hash = self._sha256(file_path)
        existing = self.repository.find_by_hash(file_hash)
        if existing is not None:
            raise DuplicateDocumentError(
                f"'{file_path.name}' is a duplicate of '{existing.filename}' "
                "and was not indexed again."
            )

        pages = load_pdf_pages(file_path)
        if not any(page.text.strip() for page in pages):
            raise PDFLoadError(
                "No selectable text was found — this looks like a scanned "
                "(image-only) PDF. Text extraction may require OCR (planned)."
            )

        document_id = str(uuid.uuid4())
        stored_path = self._store_copy(file_path, document_id)
        chunks = self.chunker.build_chunks(
            pages,
            document_id=document_id,
            document_name=file_path.name,
        )

        record = DocumentRecord(
            document_id=document_id,
            filename=file_path.name,
            file_path=str(stored_path) if stored_path else None,
            file_hash=file_hash,
            num_pages=len(pages),
            num_chunks=len(chunks),
            status="indexed",
            created_at="",
            updated_at="",
        )
        record = self.repository.insert(record)

        if self.embedding_service is not None and self.vector_store is not None:
            self._index_chunks(chunks)

        logger.info(
            "Ingested '%s' (%d pages, %d chunks)",
            record.filename,
            record.num_pages,
            record.num_chunks,
        )
        return IngestResult(record=record, chunks=chunks, status="indexed")

    def _index_chunks(self, chunks: list[Chunk]) -> None:
        """Embed + store chunks in the vector store."""
        texts = [chunk.text for chunk in chunks]
        embeddings = self.embedding_service.embed_texts(texts)
        self.vector_store.add_chunks(chunks, embeddings)
        logger.info("Indexed %d chunks into the vector store.", len(chunks))

    def _store_copy(self, file_path: Path, document_id: str) -> Path:
        """Copy the uploaded file into data/documents under a safe UUID name."""
        target_dir = self.settings.documents_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / f"{document_id}.pdf"
        shutil.copy2(file_path, target)
        return target

    def list_documents(self) -> list[DocumentRecord]:
        return self.repository.list_all()

    def delete_document(self, document_id: str) -> bool:
        """Remove a document record, its stored file, and its vector chunks."""
        record = self.repository.find_by_id(document_id)
        if record is None:
            return False
        if record.file_path:
            try:
                Path(record.file_path).unlink(missing_ok=True)
            except OSError:
                logger.warning("Could not delete stored file for %s", document_id)
        if self.vector_store is not None:
            self.vector_store.delete_document(document_id)
        self.repository.delete(document_id)
        logger.info("Deleted document %s (%s)", document_id, record.filename)
        return True