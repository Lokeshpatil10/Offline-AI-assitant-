"""Pure, LLM-free scoring metrics used by the evaluation harness.

Metrics are intentionally lexical and inspectable (no model-as-judge, no
external API). They are proxies for quality, not absolute truth: the harness
reports them with that caveat. See ``scripts/evaluate.py``.
"""

from __future__ import annotations

import re

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_MARKER_RE = re.compile(r"\[(\d+)\]")
_MARKER_ONLY_RE = re.compile(r"(?:\[\d+\]\s*)+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

# Common words carry little signal for overlap/coverage scoring.
_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "but", "by", "for", "from",
        "has", "have", "how", "in", "is", "it", "its", "of", "on", "or", "that",
        "the", "their", "there", "these", "this", "to", "was", "were", "what",
        "when", "where", "which", "who", "will", "with", "you", "your",
    }
)


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokens with stopwords and 1-char tokens removed."""
    return [
        token
        for token in _TOKEN_RE.findall(text.lower())
        if len(token) > 1 and token not in _STOPWORDS
    ]


def token_f1(prediction: str, reference: str) -> float:
    """Token-set F1 between a prediction and a reference answer (0..1)."""
    pred = set(tokenize(prediction))
    ref = set(tokenize(reference))
    if not pred or not ref:
        return 0.0
    overlap = len(pred & ref)
    if overlap == 0:
        return 0.0
    precision = overlap / len(pred)
    recall = overlap / len(ref)
    return 2 * precision * recall / (precision + recall)


def term_coverage(text: str, terms: list[str]) -> float:
    """Fraction of expected reference terms present in ``text`` (0..1)."""
    if not terms:
        return 0.0
    lowered = text.lower()
    hits = sum(1 for term in terms if term.lower() in lowered)
    return hits / len(terms)


def citation_markers(answer: str) -> list[int]:
    """All ``[n]`` source markers appearing in an answer, in order."""
    return [int(match) for match in _MARKER_RE.findall(answer)]


def citation_validity(answer: str, n_sources: int) -> float:
    """Fraction of citation markers that point at a real source (0..1).

    A marker outside ``1..n_sources`` is an unsupported/invented citation.
    Returns 0.0 when there are no markers.
    """
    markers = citation_markers(answer)
    if not markers:
        return 0.0
    valid = sum(1 for marker in markers if 1 <= marker <= n_sources)
    return valid / len(markers)


def _is_factual(sentence: str) -> bool:
    return len(tokenize(sentence)) >= 4


def sentence_citation_coverage(answer: str) -> float:
    """Fraction of substantive sentences carrying at least one ``[n]`` marker.

    Approximates how thoroughly the answer attributes its claims to sources.
    Markers written just *after* a sentence's terminator ("... year. [1]") are
    reattached to that sentence before scoring. Returns 0.0 when there are no
    substantive sentences.
    """
    fragments = [
        fragment.strip()
        for fragment in _SENTENCE_SPLIT_RE.split(answer.strip())
        if fragment.strip()
    ]
    merged: list[str] = []
    for fragment in fragments:
        if merged and _MARKER_ONLY_RE.fullmatch(fragment):
            merged[-1] = f"{merged[-1]} {fragment}"
        else:
            merged.append(fragment)

    sentences = [s for s in merged if _is_factual(s)]
    if not sentences:
        return 0.0
    cited = sum(1 for sentence in sentences if _MARKER_RE.search(sentence))
    return cited / len(sentences)


def retrieval_keyword_recall(chunk_texts: list[str], terms: list[str]) -> float:
    """Fraction of reference terms found anywhere in the retrieved text (0..1)."""
    return term_coverage(" ".join(chunk_texts), terms)


def not_found_correct(answerable: bool, found: bool) -> bool:
    """Whether the system's found/not-found decision matched the case."""
    return found is answerable
