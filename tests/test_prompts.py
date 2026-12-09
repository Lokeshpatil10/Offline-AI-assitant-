from __future__ import annotations

from app.llm.prompts import SYSTEM_PROMPT, build_user_prompt, format_context
from app.vectorstore.chroma_service import RetrievedChunk


def _chunk(text: str, page: int, name: str = "hr.pdf") -> RetrievedChunk:
    return RetrievedChunk(
        text=text,
        chunk_id=f"{name}:p{page}:0",
        document_id="hr",
        document_name=name,
        page_number=page,
        distance=0.3,
    )


class TestFormatContext:
    def test_numbered_sources_with_document_and_page(self) -> None:
        chunks = [_chunk("Employees may work remotely.", 1), _chunk("Fuel is paid.", 3)]
        text = format_context(chunks)
        assert "[1] (hr.pdf - page 1) Employees may work remotely." in text
        assert "[2] (hr.pdf - page 3) Fuel is paid." in text

    def test_empty_context(self) -> None:
        assert format_context([]) == ""


class TestBuildUserPrompt:
    def test_contains_context_then_question(self) -> None:
        chunks = [_chunk("Remote work is two days per week.", 1)]
        prompt = build_user_prompt("How many remote days?", chunks)
        assert "Context:" in prompt
        assert "How many remote days?" in prompt
        assert "[1] (hr.pdf - page 1)" in prompt

    def test_empty_chunks_still_builds_prompt(self) -> None:
        prompt = build_user_prompt("Anything?", [])
        assert "Anything?" in prompt


class TestSystemPrompt:
    def test_grounding_rules_present(self) -> None:
        assert "ONLY using the document context" in SYSTEM_PROMPT
        assert "Do not invent" in SYSTEM_PROMPT
        assert "couldn't find this information" in SYSTEM_PROMPT