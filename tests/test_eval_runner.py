from __future__ import annotations

from types import SimpleNamespace

from app.eval.dataset import EvalCase, DEV_CASES, DEV_CORPUS
from app.eval.runner import evaluate, evaluate_case


def _chunk(text: str) -> SimpleNamespace:
    return SimpleNamespace(text=text)


def _rag(answer: str, found: bool, sources: int, chunk_texts: list[str]):
    return SimpleNamespace(
        answer=answer,
        found=found,
        sources=[object()] * sources,
        inspected=[_chunk(t) for t in chunk_texts],
    )


_ANSWERABLE = EvalCase(
    question="How many remote days?",
    reference_answer="Employees may work remotely two days each week.",
    answerable=True,
    reference_terms=["remote", "two days"],
)
_UNANSWERABLE = EvalCase(
    question="What is the Wi-Fi password?",
    reference_answer="",
    answerable=False,
    reference_terms=["wi-fi", "password"],
)


class TestEvaluateCase:
    def test_scores_grounded_and_baseline(self) -> None:
        rag = lambda q: _rag(
            "Remote work is two days per week [1].",
            found=True,
            sources=1,
            chunk_texts=["Employees may work remotely two days each week."],
        )
        baseline = lambda q: "I do not know."
        result = evaluate_case(_ANSWERABLE, rag, baseline)

        assert result.rag_found is True
        assert result.rag_sources == 1
        assert result.retrieval_terms == 1.0
        assert result.rag_term_coverage == 1.0
        assert result.rag_citation_coverage == 1.0
        assert result.rag_citation_validity == 1.0
        assert result.not_found_ok is True

    def test_not_found_case_is_scored_correct(self) -> None:
        rag = lambda q: _rag("couldn't find", found=False, sources=0, chunk_texts=[])
        baseline = lambda q: "It is hunter2."
        result = evaluate_case(_UNANSWERABLE, rag, baseline)
        assert result.not_found_ok is True
        assert result.baseline_term_coverage == 0.0  # baseline missed the facts


class TestEvaluateReport:
    def _run(self):
        def rag(question):
            if "Wi-Fi" in question:
                return _rag(
                    "I couldn't find this information in the uploaded documents.",
                    found=False,
                    sources=0,
                    chunk_texts=[],
                )
            return _rag(
                "Remote work is two days per week [1].",
                found=True,
                sources=1,
                chunk_texts=["Employees may work remotely two days each week."],
            )

        baseline = lambda question: "The password is hunter2 and remote is 5 days."
        return evaluate([_ANSWERABLE, _UNANSWERABLE], rag, baseline)

    def test_counts(self) -> None:
        report = self._run()
        assert report.n_cases == 2
        assert report.n_answerable == 1
        assert report.n_unanswerable == 1

    def test_rates(self) -> None:
        report = self._run()
        assert report.found_rate == 1.0
        assert report.refusal_rate == 1.0
        assert report.retrieval_recall == 1.0
        assert report.rag_term_coverage == 1.0
        assert report.citation_coverage == 1.0
        assert report.citation_validity == 1.0

    def test_baseline_answered_unanswerable(self) -> None:
        report = self._run()
        assert report.baseline_answered_unanswerable == 1.0


class TestDevSetIntegrity:
    def test_corpus_and_cases_present(self) -> None:
        assert {doc.filename for doc in DEV_CORPUS} == {"hr_policy.pdf", "astronomy.pdf"}
        assert any(case.answerable for case in DEV_CASES)
        assert any(not case.answerable for case in DEV_CASES)

    def test_answerable_cases_have_terms(self) -> None:
        for case in DEV_CASES:
            if case.answerable:
                assert case.reference_terms, case.question
                assert case.reference_answer, case.question
