"""The RAG pipeline: retrieve -> filter by relevance -> format context ->
ground the model answer.

Grounding rules enforced here (see AGENTS.md):
- The answer is generated strictly from retrieved context.
- Sources attached to the answer are ALWAYS the actual retrieved chunks,
  never fabricated page numbers or document names.
- If nothing relevant is retrieved (below a similarity gate), the result is a
  definitive "not found" and the LLM is never called with weak context.
- If the model reports the info isn't present, it surfaces as "not found".
- Retrieval inspection keeps the full ranked list (with scores) so callers
  can show users what was actually retrieved, even when nothing was used.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Sequence

from app.llm.ollama_service import OllamaService
from app.llm.prompts import SYSTEM_PROMPT, build_user_prompt
from app.retrieval.retriever import RetrievedChunk, Retriever

NOT_FOUND_ANSWER = "I couldn't find this information in the uploaded documents."

_SOURCE_MARKER = re.compile(r"\[(\d+)\]")


@dataclass(frozen=True)
class Source:
    """A real retrieved chunk cited as the basis for part of an answer."""

    document_name: str
    page_number: int
    document_id: str
    chunk_id: str
    text: str
    similarity: float


@dataclass(frozen=True)
class RAGResult:
    """Outcome of asking a question through the pipeline."""

    question: str
    answer: str
    sources: list[Source] = field(default_factory=list)
    found: bool = True
    # Full ranked retrieval for inspection (even when found=False).
    inspected: list[RetrievedChunk] = field(default_factory=list)


def similarity_of(chunk: RetrievedChunk) -> float:
    """Cosine distance (ChromaDB) to a similarity score.

    ChromaDB's hnsw cosine distance is 1 - cosine_similarity for normalized
    vectors, so similarity = 1 - distance. Guarded for NaN/missing data.
    """
    distance = chunk.distance
    if distance != distance:  # NaN
        return 0.0
    return max(0.0, min(1.0, 1.0 - distance))


class RAGPipeline:
    """Compose retrieval + relevance gate + prompt building + local LLM."""

    def __init__(
        self,
        retriever: Retriever,
        llm: OllamaService,
        *,
        temperature: float = 0.1,
        max_tokens: int = 512,
        min_similarity: float = 0.35,
    ) -> None:
        self._retriever = retriever
        self._llm = llm
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._min_similarity = min_similarity

    def answer(
        self,
        question: str,
        *,
        top_k: int = 4,
        document_ids: Sequence[str] | None = None,
    ) -> RAGResult:
        """Answer a question using retrieved context, or say it isn't found."""
        chunks = self._retriever.retrieve(
            question, top_k=top_k, document_ids=document_ids
        )
        if not chunks:
            return RAGResult(
                question=question, answer=NOT_FOUND_ANSWER, found=False
            )

        relevant = [
            chunk for chunk in chunks
            if similarity_of(chunk) >= self._min_similarity
        ]
        if not relevant:
            return RAGResult(
                question=question,
                answer=NOT_FOUND_ANSWER,
                found=False,
                inspected=chunks,
            )

        user_prompt = build_user_prompt(question, relevant)
        raw_reply = self._llm.chat(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=self._temperature,
            max_tokens=self._max_tokens,
        )
        return self._assemble_result(question, raw_reply, relevant)

    @staticmethod
    def _assemble_result(
        question: str,
        raw_reply: str,
        chunks: list[RetrievedChunk],
    ) -> RAGResult:
        answer = raw_reply.strip() or NOT_FOUND_ANSWER
        found = not _hints_not_found(answer)
        sources = [] if not found else (_cited_sources(answer, chunks) or _all_sources(chunks))
        return RAGResult(
            question=question,
            answer=answer,
            sources=sources,
            found=found,
            inspected=chunks,
        )


def _hints_not_found(answer: str) -> bool:
    """Detect whether the model stated the info isn't in the documents.

    Conservative: only flags explicit "not found / couldn't" phrasings, so a
    normal negative sentence (e.g. "no policy exists") passes through.
    """
    lowered = answer.lower()
    return "couldn't find" in lowered or "could not find" in lowered


def _cited_sources(answer: str, chunks: list[RetrievedChunk]) -> list[Source]:
    """Map [n] markers appearing in the answer to the real chunks they cite."""
    indices = {int(match) for match in _SOURCE_MARKER.findall(answer)}
    if not indices:
        return []
    return [
        _to_source(chunk)
        for index, chunk in enumerate(chunks, start=1)
        if index in indices
    ]


def _all_sources(chunks: list[RetrievedChunk]) -> list[Source]:
    return [_to_source(chunk) for chunk in chunks]


def _to_source(chunk: RetrievedChunk) -> Source:
    return Source(
        document_name=chunk.document_name,
        page_number=chunk.page_number,
        document_id=chunk.document_id,
        chunk_id=chunk.chunk_id,
        text=chunk.text,
        similarity=similarity_of(chunk),
    )