from __future__ import annotations


class IngestionError(Exception):
    """Base class for all document ingestion errors."""


class ValidationError(IngestionError):
    """Raised when an uploaded file fails validation (type, header, size)."""


class DuplicateDocumentError(IngestionError):
    """Raised when a document with the same content hash already exists."""