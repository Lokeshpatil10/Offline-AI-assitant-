#!/usr/bin/env python3
"""Demo: generate a sample PDF, ingest it, and show the resulting chunks.

Run with:
    python scripts/demo_ingest.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import load_settings
from app.documents.document_service import DocumentService
from tests.helpers import make_sample_pdf

SAMPLE_PDF = PROJECT_ROOT / "data" / "documents" / "sample_demo.pdf"


def main() -> None:
    settings = load_settings()
    settings.ensure_data_dirs()

    sample = make_sample_pdf(
        SAMPLE_PDF,
        pages=[
            "The research wing supports quantum algorithms development.",
            "Employees may work remotely two days each week per the HR policy.",
            "Expense reimbursements must be submitted within 30 days.",
        ],
    )
    print(f"Generated sample PDF: {sample}")

    service = DocumentService(settings)
    result = service.ingest_file(sample)

    print()
    print(f"Ingested '{result.record.filename}'")
    print(f"  document_id : {result.record.document_id}")
    print(f"  pages       : {result.record.num_pages}")
    print(f"  chunks      : {result.record.num_chunks}")
    print(f"  status      : {result.record.status}")
    print()
    for chunk in result.chunks:
        print(f"  [page {chunk.page_number}] {chunk.text[:80]!r}")


if __name__ == "__main__":
    main()