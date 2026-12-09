"""Scoring orchestration: run cases through the grounded and baseline
answerers and aggregate the metrics.

This module depends only on the small duck-typed shapes below, not on Ollama
or ChromaDB, so it can be tested with fakes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Protocol

from app.eval.dataset import EvalCase
from app.eval.metrics import (
    citation_validity,
    not_found_correct,
    retrieval_keyword_recall,
    sentence_citation_coverage,
    term_coverage,
    token_f1,
    tokenize,
)


class _GroundedResult(Protocol):
    answer: str
    found: bool
    sources: list
    inspected: list


RagFn = Callable[[str], _GroundedResult]
BaselineFn = Callable[[str], str]


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


@dataclass(frozen=True)
class CaseResult:
    case: EvalCase
    rag_answer: str
    rag_found: bool
    rag_sources: int
    retrieval_terms: float
    rag_term_coverage: float
    rag_citation_coverage: float
    rag_citation_validity: float
    rag_f1: float
    baseline_answer: str
    baseline_term_coverage: float
    baseline_f1: float

    @property
    def not_found_ok(self) -> bool:
        return not_found_correct(self.case.answerable, self.rag_found)


@dataclass(frozen=True)
class EvalReport:
    results: list[CaseResult] = field(default_factory=list)

    @property
    def _answerable(self) -> list[CaseResult]:
        return [r for r in self.results if r.case.answerable]

    @property
    def _unanswerable(self) -> list[CaseResult]:
        return [r for r in self.results if not r.case.answerable]

    @property
    def _grounded(self) -> list[CaseResult]:
        return [r for r in self._answerable if r.rag_found]

    @property
    def n_cases(self) -> int:
        return len(self.results)

    @property
    def n_answerable(self) -> int:
        return len(self._answerable)

    @property
    def n_unanswerable(self) -> int:
        return len(self._unanswerable)

    @property
    def found_rate(self) -> float:
        """Share of answerable questions the system answered (higher better)."""
        return _mean([1.0 if r.rag_found else 0.0 for r in self._answerable])

    @property
    def refusal_rate(self) -> float:
        """Share of unanswerable questions correctly refused (higher better)."""
        return _mean([1.0 if not r.rag_found else 0.0 for r in self._unanswerable])

    @property
    def retrieval_recall(self) -> float:
        """Mean share of reference terms present in retrieved chunks."""
        return _mean([r.retrieval_terms for r in self._answerable])

    @property
    def rag_term_coverage(self) -> float:
        return _mean([r.rag_term_coverage for r in self._answerable])

    @property
    def baseline_term_coverage(self) -> float:
        return _mean([r.baseline_term_coverage for r in self._answerable])

    @property
    def rag_f1(self) -> float:
        return _mean([r.rag_f1 for r in self._answerable])

    @property
    def baseline_f1(self) -> float:
        return _mean([r.baseline_f1 for r in self._answerable])

    @property
    def citation_coverage(self) -> float:
        return _mean([r.rag_citation_coverage for r in self._grounded])

    @property
    def citation_validity(self) -> float:
        return _mean([r.rag_citation_validity for r in self._grounded])

    @property
    def baseline_answered_unanswerable(self) -> float:
        """Share of unanswerable questions the baseline still answered.

        The baseline has no documents and no refusal instruction, so this
        approximates how often an ungrounded model produces a confident
        answer for a question the documents cannot support.
        """
        return _mean(
            [1.0 if tokenize(r.baseline_answer) else 0.0 for r in self._unanswerable]
        )


def evaluate_case(case: EvalCase, rag_fn: RagFn, baseline_fn: BaselineFn) -> CaseResult:
    """Score a single case through the grounded and baseline answerers."""
    result = rag_fn(case.question)
    chunk_texts = [chunk.text for chunk in result.inspected]
    baseline_answer = baseline_fn(case.question)

    return CaseResult(
        case=case,
        rag_answer=result.answer,
        rag_found=result.found,
        rag_sources=len(result.sources),
        retrieval_terms=retrieval_keyword_recall(chunk_texts, case.reference_terms),
        rag_term_coverage=term_coverage(result.answer, case.reference_terms),
        rag_citation_coverage=sentence_citation_coverage(result.answer),
        rag_citation_validity=citation_validity(result.answer, len(result.sources)),
        rag_f1=token_f1(result.answer, case.reference_answer),
        baseline_answer=baseline_answer,
        baseline_term_coverage=term_coverage(baseline_answer, case.reference_terms),
        baseline_f1=token_f1(baseline_answer, case.reference_answer),
    )


def evaluate(
    cases: list[EvalCase],
    rag_fn: RagFn,
    baseline_fn: BaselineFn,
) -> EvalReport:
    """Score every case and return the aggregated report."""
    return EvalReport([evaluate_case(case, rag_fn, baseline_fn) for case in cases])
