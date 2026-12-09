from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from app.ingestion.exceptions import IngestionError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ExtractedPage:
    """One page of extracted text with 1-based page number."""

    page_number: int
    text: str


class PDFLoadError(IngestionError):
    """Raised when a PDF cannot be opened or read."""


def load_pdf_pages(file_path: Path) -> list[ExtractedPage]:
    """Extract text from every page of a PDF.

    Returns a list of ExtractedPage (1-based page numbers). Raises
    PDFLoadError for corrupted/encrypted/unreadable files. Scanned PDFs with
    no selectable text are NOT an error here — they surface as empty pages,
    which the caller can report to the user.
    """
    try:
        reader = PdfReader(str(file_path))
    except Exception as exc:  # pypdf raises various errors for corrupt files
        logger.warning("Failed to open PDF %s: %s", file_path.name, exc)
        raise PDFLoadError(f"Could not read the PDF: {exc}") from exc

    if reader.is_encrypted:
        # Some encrypted PDFs can still be read without a password.
        try:
            reader.decrypt("")
        except Exception:
            raise PDFLoadError("The PDF is password-protected.") from None

    pages: list[ExtractedPage] = []
    for index, page in enumerate(reader.pages, start=1):
        text = ""
        try:
            text = page.extract_text() or ""
        except Exception as exc:  # per-page failures shouldn't kill the whole doc
            logger.warning("Failed to extract page %d of %s: %s", index, file_path.name, exc)
        pages.append(ExtractedPage(page_number=index, text=text))

    return pages