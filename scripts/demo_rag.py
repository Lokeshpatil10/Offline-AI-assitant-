#!/usr/bin/env python3
"""End-to-end RAG demo: ingest sample PDFs, then answer questions.

First run downloads the embedding model and (if missing) the configured
Ollama model; afterwards everything runs locally.

    python scripts/demo_rag.py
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
from app.llm.ollama_service import OllamaService  # noqa: E402
from app.rag.pipeline import RAGPipeline  # noqa: E402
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
    settings = load_settings()
    if DEMO_DIR.exists():
        shutil.rmtree(DEMO_DIR)
    DEMO_DIR.mkdir(parents=True, exist_ok=True)

    unit = replace(
        settings,
        data_dir=DEMO_DIR,
        documents_dir=DEMO_DIR / "documents",
        chroma_dir=DEMO_DIR / "chroma",
        log_dir=DEMO_DIR / "logs",
        db_path=DEMO_DIR / "app.db",
        ollama_model=settings.ollama_model or "qwen2.5:1.5b",
    )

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

    embeddings = EmbeddingService(unit.embedding_model_name)
    vector_store = ChromaService(unit.chroma_dir)
    service = DocumentService(unit, embedding_service=embeddings, vector_store=vector_store)

    print("Indexing:")
    _ingest_or_reuse(service, hr_pdf)
    _ingest_or_reuse(service, astro_pdf)

    retriever = Retriever(embeddings, vector_store)
    llm = OllamaService(unit.ollama_base_url, model=unit.ollama_model, timeout_seconds=unit.llm_timeout_seconds)
    if not llm.is_running():
        print("\nERROR: Ollama is not running. Start it, then retry.")
        return
    pipeline = RAGPipeline(
        retriever,
        llm,
        temperature=unit.llm_temperature,
        max_tokens=unit.llm_max_tokens,
        min_similarity=unit.min_chunk_similarity,
    )

    questions = [
        "How many remote work days are allowed?",
        "How much annual leave is credited?",
        "What does the telescope cover, and why?",
        "What is the password to the office Wi-Fi?",
    ]
    print(f"\nAnswering with model '{unit.ollama_model}'...\n")
    for question in questions:
        print(f"Q: {question}")
        result = pipeline.answer(question, top_k=unit.retrieval_top_k)
        print(f"A: {result.answer}")
        if result.sources:
            print("Sources:")
            for source in result.sources:
                print(f"  - {source.document_name} p.{source.page_number}")
        print()


if __name__ == "__main__":
    main()