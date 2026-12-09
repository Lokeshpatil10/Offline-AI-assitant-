from __future__ import annotations

import pytest

from app.eval.metrics import (
    citation_markers,
    citation_validity,
    not_found_correct,
    retrieval_keyword_recall,
    sentence_citation_coverage,
    term_coverage,
    token_f1,
    tokenize,
)


class TestTokenize:
    def test_lowercases_and_strips_punctuation(self) -> None:
        assert tokenize("Neutron stars, are massive!") == ["neutron", "stars", "massive"]

    def test_removes_stopwords_and_short_tokens(self) -> None:
        assert tokenize("the a of to is it") == []

    def test_empty_text(self) -> None:
        assert tokenize("") == []


class TestTokenF1:
    def test_identical_text_scores_one(self) -> None:
        assert token_f1("two days per week", "two days per week") == pytest.approx(1.0)

    def test_no_overlap_scores_zero(self) -> None:
        assert token_f1("cats", "neutron stars") == 0.0

    def test_partial_overlap_between_zero_and_one(self) -> None:
        score = token_f1("two remote days", "two remote days weekly")
        assert 0.0 < score < 1.0

    def test_empty_input_is_zero(self) -> None:
        assert token_f1("", "reference") == 0.0
        assert token_f1("prediction", "") == 0.0


class TestTermCoverage:
    def test_all_terms_present(self) -> None:
        assert term_coverage("two days remote work", ["remote", "two days"]) == 1.0

    def test_case_insensitive(self) -> None:
        assert term_coverage("REMOTE work", ["remote"]) == 1.0

    def test_partial(self) -> None:
        assert term_coverage("remote work policy", ["remote", "vacation"]) == 0.5

    def test_no_terms_is_zero(self) -> None:
        assert term_coverage("anything", []) == 0.0


class TestCitationMarkers:
    def test_extracts_in_order(self) -> None:
        assert citation_markers("A [1]. B [3][2].") == [1, 3, 2]

    def test_none(self) -> None:
        assert citation_markers("No markers here.") == []


class TestCitationValidity:
    def test_all_valid(self) -> None:
        assert citation_validity("A [1]. B [2].", n_sources=2) == 1.0

    def test_out_of_range_marker_is_invalid(self) -> None:
        assert citation_validity("A [1]. B [9].", n_sources=2) == 0.5

    def test_no_markers_is_zero(self) -> None:
        assert citation_validity("Plain answer.", n_sources=2) == 0.0


class TestSentenceCitationCoverage:
    def test_every_sentence_cited(self) -> None:
        answer = "Remote work is two days per week [1]. Leave is annual [2]."
        assert sentence_citation_coverage(answer) == 1.0

    def test_half_cited(self) -> None:
        answer = (
            "Remote work is two days per week [1]. "
            "Annual leave is credited at the start of the year."
        )
        assert sentence_citation_coverage(answer) == 0.5

    def test_short_sentences_ignored(self) -> None:
        assert sentence_citation_coverage("Yes. No.") == 0.0

    def test_no_citations(self) -> None:
        answer = "Remote work is two days per week. Leave is credited annually."
        assert sentence_citation_coverage(answer) == 0.0

    def test_marker_after_terminator_is_reattached(self) -> None:
        answer = "Annual leave is credited at the start of every year. [1]"
        assert sentence_citation_coverage(answer) == 1.0


class TestRetrievalKeywordRecall:
    def test_terms_found_across_chunks(self) -> None:
        chunks = ["Employees may work remotely.", "Two days each week."]
        assert retrieval_keyword_recall(chunks, ["remote", "two days"]) == 1.0

    def test_missing_term_lowers_recall(self) -> None:
        assert retrieval_keyword_recall(["remote work"], ["remote", "salary"]) == 0.5


class TestNotFoundCorrect:
    def test_answerable_answered_is_correct(self) -> None:
        assert not_found_correct(answerable=True, found=True) is True

    def test_answerable_refused_is_incorrect(self) -> None:
        assert not_found_correct(answerable=True, found=False) is False

    def test_unanswerable_refused_is_correct(self) -> None:
        assert not_found_correct(answerable=False, found=False) is True

    def test_unanswerable_answered_is_incorrect(self) -> None:
        assert not_found_correct(answerable=False, found=True) is False
