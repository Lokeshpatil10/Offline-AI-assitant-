#!/usr/bin/env python3
"""UI-handling helpers: exception-to-message mapping, text utilities.

Kept free of Streamlit imports so the mapping logic is unit-testable.
"""

from __future__ import annotations

from app.auth.exceptions import (
    AuthError,
    InvalidCredentialsError,
    PermissionDeniedError,
)
from app.ingestion.exceptions import DuplicateDocumentError, IngestionError
from app.ingestion.loaders import PDFLoadError
from app.llm.ollama_service import (
    OllamaError,
    OllamaModelNotFoundError,
    OllamaUnavailableError,
)


def user_message_for(exc: BaseException) -> str:
    """Map an exception to a friendly, non-technical user message."""
    if isinstance(exc, (DuplicateDocumentError, PDFLoadError, IngestionError)):
        # These already carry user-friendly phrasing.
        return str(exc)
    if isinstance(exc, InvalidCredentialsError):
        return "Invalid username or password."
    if isinstance(exc, PermissionDeniedError):
        return "You do not have permission to perform this action."
    if isinstance(exc, AuthError):
        return str(exc)
    if isinstance(exc, OllamaUnavailableError):
        return (
            "The local Ollama server is not reachable. Start Ollama "
            "(or run `ollama serve`) and try again."
        )
    if isinstance(exc, OllamaModelNotFoundError):
        return str(exc)
    if isinstance(exc, OllamaError):
        return f"Local model failed: {exc}"
    return "Something went wrong. Check the logs for details."


def truncate(text: str, limit: int = 220) -> str:
    """Shorten text for compact listings, preserving whole words."""
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    cut = cleaned[: limit - 1]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return f"{cut}\u2026"