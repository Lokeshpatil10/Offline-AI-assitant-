from __future__ import annotations

import pytest

from app.ingestion.exceptions import DuplicateDocumentError, ValidationError
from app.llm.ollama_service import OllamaError, OllamaModelNotFoundError, OllamaUnavailableError
from app.ui.helpers import truncate, user_message_for


class TestUserMessageFor:
    def test_duplicate_keeps_friendly_phrasing(self) -> None:
        exc = DuplicateDocumentError("'a.pdf' is a duplicate of 'b.pdf'")
        assert "duplicate" in user_message_for(exc)

    def test_validation_error_is_user_friendly(self) -> None:
        msg = user_message_for(ValidationError("This file is not a valid PDF."))
        assert "PDF" in msg

    def test_ollama_unavailable_explains_action(self) -> None:
        msg = user_message_for(OllamaUnavailableError("down"))
        assert "not reachable" in msg
        assert "Start Ollama" in msg

    def test_ollama_model_not_found_explains(self) -> None:
        msg = user_message_for(OllamaModelNotFoundError("model 'x' not found"))
        assert "not found" in msg

    def test_generic_error_no_raw_traceback(self) -> None:
        msg = user_message_for(RuntimeError("boom: traceback detail"))
        assert "boom" not in msg

    def test_ollama_error_says_local_model_failed(self) -> None:
        msg = user_message_for(OllamaError("empty reply"))
        assert "Local model failed" in msg


class TestTruncate:
    def test_short_text_unchanged(self) -> None:
        assert truncate("hello world") == "hello world"

    def test_long_text_is_cut_at_word_boundary(self) -> None:
        text = " ".join(["word"] * 100)
        result = truncate(text, limit=20)
        assert len(result) <= 21
        assert result.endswith("\u2026")

    def test_whitespace_collapsed(self) -> None:
        assert truncate("a   b    c") == "a b c"

    def test_empty_string(self) -> None:
        assert truncate("") == ""


if __name__ == "__main__":
    pytest.main([__file__, "-q"])