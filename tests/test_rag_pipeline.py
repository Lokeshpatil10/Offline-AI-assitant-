from __future__ import annotations

from unittest.mock import Mock

from app.llm.ollama_service import OllamaError, OllamaService, OllamaUnavailableError
from app.rag.pipeline import NOT_FOUND_ANSWER, RAGPipeline, Source, similarity_of
from app.retrieval.retriever import RetrievedChunk


def _chunk(text, page, doc_id="hr", name="hr.pdf", distance=0.2) -> RetrievedChunk:
    return RetrievedChunk(
        text=text,
        chunk_id=f"{doc_id}:p{page}:0",
        document_id=doc_id,
        document_name=name,
        page_number=page,
        distance=distance,
    )


class _FakeLLM(OllamaService):
    """OllamaService stand-in returning canned replies; no network."""

    def __init__(self, reply: str, *, model="qwen2.5:1.5b"):
        super().__init__("http://unused", model=model)
        self.reply = reply
        self.calls: list[list[dict]] = []

    def chat(self, messages, *, temperature=0.1, max_tokens=512):
        self.calls.append(messages)
        return self.reply


def _make_pipeline(llm: _FakeLLM, chunks: list[RetrievedChunk], **kwargs) -> RAGPipeline:
    retriever = Mock()
    retriever.retrieve.return_value = chunks
    return RAGPipeline(retriever, llm, **kwargs)


class TestRAGPipeline:
    def test_answer_uses_retrieved_context_and_calls_llm(self) -> None:
        chunks = [
            _chunk("Employees may work remotely two days per week.", 1),
            _chunk("Expenses must be reimbursed within 30 days.", 3),
        ]
        llm = _FakeLLM("Two days per week [1].")
        pipeline = _make_pipeline(llm, chunks)
        result = pipeline.answer("How many remote days?", top_k=4)

        assert result.found is True
        assert result.answer == "Two days per week [1]."
        # Only the actually-cited chunk is attached as a source.
        assert [s.document_name for s in result.sources] == ["hr.pdf"]
        assert result.sources[0].page_number == 1

        # The LLM must have received system + user messages with the context.
        sent = llm.calls[0]
        assert any("document-grounded" in m["content"] for m in sent)
        user_msg = next(m["content"] for m in sent if m["role"] == "user")
        assert "Employees may work remotely two days per week." in user_msg
        assert "[2] (hr.pdf - page 3)" in user_msg

    def test_sources_map_only_to_cited_markers(self) -> None:
        chunks = [
            _chunk("A.", 1),
            _chunk("B.", 2),
            _chunk("C.", 3),
        ]
        llm = _FakeLLM("Uses B and C [2] [3], not A [9].")
        result = _make_pipeline(llm, chunks).answer("q")

        pages = sorted(s.page_number for s in result.sources)
        assert pages == [2, 3]  # [9] (out of range) is ignored, never fabricated

    def test_answer_without_citations_falls_back_to_all_chunks(self) -> None:
        chunks = [_chunk("A.", 1), _chunk("B.", 2)]
        llm = _FakeLLM("Plain answer with no markers.")
        result = _make_pipeline(llm, chunks).answer("q")
        assert [s.page_number for s in result.sources] == [1, 2]

    def test_llm_says_not_found_is_surfaced(self) -> None:
        chunks = [_chunk("Unrelated content.", 1)]
        llm = _FakeLLM(NOT_FOUND_ANSWER)
        result = _make_pipeline(llm, chunks).answer("q")
        assert result.found is False
        assert result.answer == NOT_FOUND_ANSWER
        assert result.sources == []  # no fabrication of sources when nothing found

    def test_no_chunks_found_returns_not_found_without_llm_call(self) -> None:
        llm = _FakeLLM("should never be called")
        retriever = Mock()
        retriever.retrieve.return_value = []
        pipeline = RAGPipeline(retriever, llm)
        result = pipeline.answer("q")

        assert result.found is False
        assert result.answer == NOT_FOUND_ANSWER
        assert result.sources == []
        assert llm.calls == []  # LLM was not touched

    def test_ollama_error_propagates_for_caller_to_handle(self) -> None:
        chunks = [_chunk("A.", 1)]
        llm = _FakeLLM("x")
        llm.chat = Mock(side_effect=OllamaUnavailableError("down"))
        pipeline = _make_pipeline(llm, chunks)
        try:
            pipeline.answer("q")
        except OllamaUnavailableError:
            return
        raise AssertionError("expected OllamaUnavailableError")

    def test_sources_have_real_metadata(self) -> None:
        chunks = [_chunk("Neutron stars are collapsed cores.", 5, doc_id="astro", name="astronomy.pdf")]
        llm = _FakeLLM("Neutron stars are collapsed cores [1].")
        result = _make_pipeline(llm, chunks).answer("Neutron stars?")
        src = result.sources[0]
        assert isinstance(src, Source)
        assert src.document_name == "astronomy.pdf"
        assert src.page_number == 5
        assert src.document_id == "astro"
        assert "collapsed cores" in src.text


class TestRelevanceGate:
    def test_all_chunks_below_threshold_return_not_found(self) -> None:
        chunks = [_chunk("Irrelevant.", 1, distance=0.9)]
        llm = _FakeLLM("should never be called")
        pipeline = _make_pipeline(llm, chunks, min_similarity=0.5)
        result = pipeline.answer("q")
        assert result.found is False
        assert result.answer == NOT_FOUND_ANSWER
        assert llm.calls == []  # weak context never reaches the model

    def test_above_threshold_chunk_still_grounded(self) -> None:
        chunks = [
            _chunk("Remote work is two days per week.", 1, distance=0.2),
            _chunk("Off-topic filler.", 2, distance=0.9),
        ]
        llm = _FakeLLM("Two days [1].")
        pipeline = _make_pipeline(llm, chunks, min_similarity=0.5)
        result = pipeline.answer("remote work days?")
        assert result.found is True
        # Only the above-threshold chunk is passed as context.
        user_msg = next(m["content"] for m in llm.calls[0] if m["role"] == "user")
        assert "Remote work is two days per week." in user_msg
        assert "Off-topic filler." not in user_msg

    def test_source_similarity_is_recorded(self) -> None:
        chunk = _chunk("A.", 1, distance=0.25)
        llm = _FakeLLM("A [1].")
        result = _make_pipeline(llm, [chunk]).answer("q")
        assert result.sources[0].similarity == similarity_of(chunk)


class TestRetrievalInspection:
    def test_result_exposes_full_retrieval_even_when_not_found(self) -> None:
        chunks = [_chunk("Irrelevant.", 1, distance=0.95)]
        llm = _FakeLLM("never called")
        result = _make_pipeline(llm, chunks, min_similarity=0.7).answer("q")
        assert result.found is False
        assert len(result.inspected) == 1
        assert result.inspected[0].text == "Irrelevant."

    def test_inspection_attached_to_real_answer(self) -> None:
        chunks = [_chunk("A.", 1)]
        llm = _FakeLLM("A [1].")
        result = _make_pipeline(llm, chunks).answer("q")
        assert result.inspected == chunks

    def test_no_chunks_inspection_is_empty(self) -> None:
        llm = _FakeLLM("never")
        retriever = Mock()
        retriever.retrieve.return_value = []
        result = RAGPipeline(retriever, llm).answer("q")
        assert result.inspected == []


class TestDocumentScoping:
    def test_document_ids_are_forwarded_to_retriever(self) -> None:
        llm = _FakeLLM("A [1].")
        retriever = Mock()
        retriever.retrieve.return_value = [_chunk("A.", 1)]
        pipeline = RAGPipeline(retriever, llm)
        pipeline.answer("q", document_ids=["doc-1"])
        retriever.retrieve.assert_called_once_with("q", top_k=4, document_ids=["doc-1"])


class TestSimilarityConversion:
    def test_cosine_distance_to_similarity(self) -> None:
        assert similarity_of(_chunk("x", 1, distance=0.0)) == 1.0
        assert similarity_of(_chunk("x", 1, distance=0.5)) == 0.5
        assert similarity_of(_chunk("x", 1, distance=1.7)) == 0.0

    def test_nan_distance_is_zero(self) -> None:
        chunk = _chunk("x", 1, distance=float("nan"))
        assert similarity_of(chunk) == 0.0