from __future__ import annotations

from pathlib import Path

from app.ingestion.exceptions import ValidationError

ALLOWED_EXTENSIONS = {".pdf"}
PDF_HEADER = b"%PDF-"


def validate_pdf_file(file_path: Path, max_size_mb: int = 50) -> None:
    """Validate that a file is a reasonable, non-empty PDF.

    Raise:  ValidationError with a user-friendly message.
    """
    if not file_path.exists():
        raise ValidationError("File does not exist.")

    suffix = file_path.suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file type '{suffix or 'none'}'. Only PDF files are supported."
        )

    if not file_path.is_file():
        raise ValidationError("Expected a file, not a directory.")

    size_bytes = file_path.stat().st_size
    if size_bytes <= 0:
        raise ValidationError("The file is empty.")

    max_bytes = max_size_mb * 1024 * 1024
    if size_bytes > max_bytes:
        raise ValidationError(
            f"File is too large ({size_bytes / 1024 / 1024:.1f} MB > {max_size_mb} MB)."
        )

    with open(file_path, "rb") as handle:
        header = handle.read(len(PDF_HEADER))
    if not header.startswith(PDF_HEADER):
        raise ValidationError("Not a valid PDF file (missing PDF header).")