#!/usr/bin/env python3
"""Demo: ingest sample PDFs, embed locally, index into ChromaDB, retrieve.

First run downloads the embedding model (sentence-transformers), which needs
internet. Afterwards everything runs locally.

    python scripts/demo_retrieve.py
"""

from __future__ import annotations

import shutil
import sys
from dataclasses import replace
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import load_settings  # noqa: E402
from app.documents.document_service import DocumentService  # noqa: E402
from app.embeddings.embedding_service import EmbeddingService  # noqa: E402
from app.ingestion.exceptions import DuplicateDocumentError  # noqa: E402
from app.retrieval.retriever import Retriever  # noqa: E402
from app.vectorstore.chroma_service import ChromaService  # noqa: E402
from tests.helpers import make_sample_pdf  # noqa: E402

DEMO_DIR = PROJECT_ROOT / "data" / "demo"


def _ingest_or_reuse(service: DocumentService, path: Path) -> None:
    try:
        result = service.ingest_file(path)
        print(f"  indexed '{result.record.filename}' ({result.record.num_chunks} chunks)")
    except DuplicateDocumentError as exc:
        print(f"  skipped (duplicate): {exc}")


def main() -> None:
    if DEMO_DIR.exists():
        shutil.rmtree(DEMO_DIR)
    DEMO_DIR.mkdir(parents=True, exist_ok=True)

    unit = replace(
        load_settings(),
        data_dir=DEMO_DIR,
        documents_dir=DEMO_DIR / "documents",
        chroma_dir=DEMO_DIR / "chroma",
        log_dir=DEMO_DIR / "logs",
        db_path=DEMO_DIR / "app.db",
    )
    settings = unit

    hr_pdf = DEMO_DIR / "hr_policy.pdf"
    astro_pdf = DEMO_DIR / "astronomy.pdf"
    make_sample_pdf(
        hr_pdf,
        pages=[
            "Employees may work remotely two days each week.",
            "Annual leave is credited at the start of every year.",
            "Expenses must be reimbursed within 30 days.",
        ],
    )
    make_sample_pdf(
        astro_pdf,
        pages=[
            "Neutron stars are the collapsed cores of massive stars.",
            "The telescope is calibrated against the southern sky.",
        ],
    )

    embeddings = EmbeddingService(settings.embedding_model_name)
    vector_store = ChromaService(settings.chroma_dir)
    service = DocumentService(settings, embedding_service=embeddings, vector_store=vector_store)

    print("Indexing:")
    _ingest_or_reuse(service, hr_pdf)
    _ingest_or_reuse(service, astro_pdf)

    retriever = Retriever(embeddings, vector_store)
    print(f"\nVector store size: {vector_store.count()} chunks\n")

    for question in [
        "How many remote work days are allowed?",
        "What happens with expenses?",
        "Explain neutron stars",
    ]:
        print(f"Q: {question}")
        hits = retriever.retrieve(question, top_k=settings.retrieval_top_k)
        for hit in hits:
            print(
                f"  [{hit.distance:.3f}] {hit.document_name} p.{hit.page_number}: "
                f"{hit.text.strip()[:70]}"
            )
        print()


if __name__ == "__main__":
    main()