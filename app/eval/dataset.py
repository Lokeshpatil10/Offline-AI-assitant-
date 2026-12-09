"""A small, fixed development corpus and gold question set for evaluation.

The corpus is deliberately tiny and factual so the harness is fast and its
results are easy to audit by hand. It is not a benchmark: it is a regression
check that grounding behaves as designed (especially "not found").
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CorpusDocument:
    """A synthetic document: a filename and one string per PDF page."""

    filename: str
    pages: list[str]


@dataclass(frozen=True)
class EvalCase:
    """One gold question with the facts a correct answer should contain."""

    question: str
    reference_answer: str
    answerable: bool
    reference_terms: list[str]
    source_hint: str = ""


DEV_CORPUS: list[CorpusDocument] = [
    CorpusDocument(
        filename="hr_policy.pdf",
        pages=[
            "Employees may work remotely two days each week.",
            "Annual leave is credited at the start of every year.",
            "Expenses must be reimbursed within 30 days.",
        ],
    ),
    CorpusDocument(
        filename="astronomy.pdf",
        pages=[
            "Neutron stars are the collapsed cores of massive stars.",
            "The telescope is calibrated against the southern sky.",
        ],
    ),
]


DEV_CASES: list[EvalCase] = [
    EvalCase(
        question="How many remote work days are allowed?",
        reference_answer="Employees may work remotely two days each week.",
        answerable=True,
        reference_terms=["remote", "two days"],
        source_hint="hr_policy.pdf",
    ),
    EvalCase(
        question="When is annual leave credited?",
        reference_answer="Annual leave is credited at the start of every year.",
        answerable=True,
        reference_terms=["annual leave", "start", "year"],
        source_hint="hr_policy.pdf",
    ),
    EvalCase(
        question="How long do employees have to reimburse expenses?",
        reference_answer="Expenses must be reimbursed within 30 days.",
        answerable=True,
        reference_terms=["expenses", "30 days"],
        source_hint="hr_policy.pdf",
    ),
    EvalCase(
        question="What are neutron stars?",
        reference_answer=(
            "Neutron stars are the collapsed cores of massive stars."
        ),
        answerable=True,
        reference_terms=["neutron stars", "collapsed cores", "massive stars"],
        source_hint="astronomy.pdf",
    ),
    EvalCase(
        question="What is the office Wi-Fi password?",
        reference_answer="",
        answerable=False,
        reference_terms=["wi-fi", "password"],
    ),
    EvalCase(
        question="How much does the telescope cost?",
        reference_answer="",
        answerable=False,
        reference_terms=["cost", "price", "dollar"],
    ),
]
