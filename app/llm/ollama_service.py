"""Thin client for a locally running Ollama server.

No external APIs are used; everything talks to the user's own Ollama instance.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import requests

logger = logging.getLogger(__name__)

_HEALTH_TIMEOUT = 5  # seconds


class OllamaError(RuntimeError):
    """Base error for interactions with the Ollama server."""


class OllamaUnavailableError(OllamaError):
    """The Ollama server could not be reached."""


class OllamaModelNotFoundError(OllamaError):
    """Ollama is reachable but does not have the requested model."""


def _json_or_raise(resp: requests.Response, model: str, endpoint: str) -> dict[str, Any]:
    try:
        payload: dict[str, Any] = resp.json()
    except ValueError as exc:
        raise OllamaError(f"Ollama returned non-JSON from {endpoint}") from exc
    if isinstance(payload, dict) and payload.get("error"):
        raise OllamaModelNotFoundError(
            f"Ollama rejected '{model}': {payload['error']}"
        )
    return payload


class OllamaService:
    """Chat through a local Ollama server.

    Construction is cheap; no network I/O happens until a method is called.
    """

    def __init__(self, base_url: str, model: str = "", timeout_seconds: int = 120) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds

    def is_running(self) -> bool:
        try:
            resp = requests.get(
                f"{self.base_url}/api/version", timeout=_HEALTH_TIMEOUT
            )
            return resp.ok
        except requests.RequestException:
            return False

    def list_models(self) -> list[str]:
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=_HEALTH_TIMEOUT)
            resp.raise_for_status()
            payload = resp.json()
            return [str(item.get("name", "")) for item in payload.get("models", []) if item.get("name")]
        except requests.RequestException:
            return []

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.1,
        max_tokens: int = 512,
    ) -> str:
        """Send a chat-style request and return the assistant's reply text.

        Raises:
            OllamaUnavailableError: server is down/unreachable.
            OllamaModelNotFoundError: the model is not installed locally.
        """
        if not self.model:
            raise OllamaError("No Ollama model configured.")
        if not self.is_running():
            raise OllamaUnavailableError("Ollama server is not running.")
        try:
            resp = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens,
                    },
                },
                timeout=self.timeout_seconds,
            )
        except requests.RequestException as exc:
            raise OllamaUnavailableError(
                f"Could not reach Ollama at {self.base_url}"
            ) from exc
        payload = _json_or_raise(resp, self.model, "/api/chat")
        message = payload.get("message", {})
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise OllamaError("Ollama returned an empty reply.")
        return content.strip()


@dataclass(frozen=True)
class OllamaStatus:
    """Snapshot of the local Ollama environment for UI checks."""

    running: bool
    models: list[str]
    configured_model: str
    effective_model: str