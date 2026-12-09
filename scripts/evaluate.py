#!/usr/bin/env python3
"""Evaluation harness: grounded RAG vs. an ungrounded baseline.

Builds a small dev corpus, asks each gold question twice — once through the
grounded pipeline and once with a bare (no-context) model call — then reports
lexical/grounding metrics for both. Output is indicative, not a benchmark:
the corpus is tiny and the metrics are lexical proxies.

Requires a running Ollama with a local model; the first run may download the
embedding model. All evaluation data stays under the isolated
``data/demo_eval/`` workspace and never touches real data.

    python scripts/evaluate.py
"""

from __future__ import annotations

import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import load_settings  # noqa: E402
from app.core.ollama_check import resolve_model  # noqa: E402
from app.documents.document_service import DocumentService  # noqa: E402
from app.embeddings.embedding_service import EmbeddingService  # noqa: E402
from app.eval.dataset import DEV_CASES, DEV_CORPUS  # noqa: E402
from app.eval.runner import EvalReport, evaluate  # noqa: E402
from app.llm.ollama_service import OllamaService  # noqa: E402
from app.rag.pipeline import RAGPipeline  # noqa: E402
from app.retrieval.retriever import Retriever  # noqa: E402
from app.vectorstore.chroma_service import ChromaService  # noqa: E402
from tests.helpers import make_sample_pdf  # noqa: E402

EVAL_DIR = PROJECT_ROOT / "data" / "demo_eval"

_BASELINE_SYSTEM = (
    "You are a helpful assistant. Answer the user's question as best you can "
    "in one or two sentences."
)


def _build_settings():
    settings = load_settings()
    return replace(
        settings,
        data_dir=EVAL_DIR,
        documents_dir=EVAL_DIR / "documents",
        chroma_dir=EVAL_DIR / "chroma",
        log_dir=EVAL_DIR / "logs",
        db_path=EVAL_DIR / "app.db",
        auth_db_path=EVAL_DIR / "auth.db",
        ollama_model=settings.ollama_model or "qwen2.5:1.5b",
    )


def _index_corpus(service: DocumentService) -> None:
    for document in DEV_CORPUS:
        path = EVAL_DIR / document.filename
        make_sample_pdf(path, pages=document.pages)
        result = service.ingest_file(path)
        print(f"  indexed {result.record.filename} ({result.record.num_chunks} chunks)")


def _print_case(result) -> None:
    case = result.case
    tag = "answerable" if case.answerable else "NOT answerable"
    print(f"\nQ: {case.question}  [{tag}]")
    print(f"  RAG:      {result.rag_answer}")
    print(f"  baseline: {result.baseline_answer}")
    print(
        "  RAG metrics: "
        f"found={result.rag_found} sources={result.rag_sources} "
        f"retrieval_terms={result.retrieval_terms:.2f} "
        f"term_cov={result.rag_term_coverage:.2f} "
        f"cit_cov={result.rag_citation_coverage:.2f} "
        f"cit_valid={result.rag_citation_validity:.2f} "
        f"f1={result.rag_f1:.2f}"
    )
    print(
        "  baseline metrics: "
        f"term_cov={result.baseline_term_coverage:.2f} f1={result.baseline_f1:.2f}"
    )
    if not result.not_found_ok:
        print("  [!] not-found decision disagreed with the gold label")


def _print_summary(report: EvalReport) -> None:
    print("\n" + "=" * 72)
    print("Summary (lexical proxies; tiny dev set - indicative, not a benchmark)")
    print("=" * 72)
    print(f"cases                    : {report.n_cases} "
          f"({report.n_answerable} answerable, {report.n_unanswerable} not)")
    print("\nGrounded (RAG):")
    print(f"  answered answerable    : {report.found_rate:.2f}")
    print(f"  refused unanswerable   : {report.refusal_rate:.2f}")
    print(f"  retrieval term recall  : {report.retrieval_recall:.2f}")
    print(f"  answer term coverage   : {report.rag_term_coverage:.2f}")
    print(f"  citation coverage      : {report.citation_coverage:.2f}")
    print(f"  citation validity      : {report.citation_validity:.2f}")
    print(f"  answer token F1        : {report.rag_f1:.2f}")
    print("\nBaseline (no context):")
    print(f"  answer term coverage   : {report.baseline_term_coverage:.2f}")
    print(f"  answer token F1        : {report.baseline_f1:.2f}")
    print(f"  answered unanswerable  : {report.baseline_answered_unanswerable:.2f}")
    print("  (baseline has no documents and is not told to refuse, so it answers "
          "questions the corpus cannot support.)")


def _serialize(report: EvalReport) -> list[dict]:
    rows = []
    for result in report.results:
        row = {
            "question": result.case.question,
            "answerable": result.case.answerable,
            "rag_answer": result.rag_answer,
            "rag_found": result.rag_found,
            "rag_sources": result.rag_sources,
            "baseline_answer": result.baseline_answer,
            "metrics": {
                "retrieval_terms": result.retrieval_terms,
                "rag_term_coverage": result.rag_term_coverage,
                "rag_citation_coverage": result.rag_citation_coverage,
                "rag_citation_validity": result.rag_citation_validity,
                "rag_f1": result.rag_f1,
                "baseline_term_coverage": result.baseline_term_coverage,
                "baseline_f1": result.baseline_f1,
            },
        }
        rows.append(row)
    return rows


def main() -> None:
    settings = _build_settings()
    if EVAL_DIR.exists():
        shutil.rmtree(EVAL_DIR)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Evaluation workspace: {EVAL_DIR}")
    print("Indexing dev corpus:")
    embeddings = EmbeddingService(settings.embedding_model_name)
    vector_store = ChromaService(settings.chroma_dir)
    service = DocumentService(settings, embedding_service=embeddings, vector_store=vector_store)
    _index_corpus(service)

    llm = OllamaService(
        settings.ollama_base_url,
        model=settings.ollama_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )
    if not llm.is_running():
        print("\nERROR: Ollama is not running. Start it, then retry.")
        return
    model = resolve_model(settings.ollama_base_url, settings.ollama_model, llm.list_models())
    if not model:
        print("\nERROR: no local Ollama model installed (try `ollama pull qwen2.5:1.5b`).")
        return
    llm.model = model
    print(f"Model: {model}")

    pipeline = RAGPipeline(
        Retriever(embeddings, vector_store),
        llm,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
        min_similarity=settings.min_chunk_similarity,
    )

    def rag_fn(question: str):
        return pipeline.answer(question, top_k=settings.retrieval_top_k)

    def baseline_fn(question: str) -> str:
        return llm.chat(
            [
                {"role": "system", "content": _BASELINE_SYSTEM},
                {"role": "user", "content": question},
            ],
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )

    print("\nEvaluating cases...")
    report = evaluate(DEV_CASES, rag_fn, baseline_fn)

    for result in report.results:
        _print_case(result)
    _print_summary(report)

    results_path = EVAL_DIR / "results.json"
    results_path.write_text(
        json.dumps({"model": model, "results": _serialize(report)}, indent=2),
        encoding="utf-8",
    )
    print(f"\nRaw results written to {results_path}")


if __name__ == "__main__":
    main()
