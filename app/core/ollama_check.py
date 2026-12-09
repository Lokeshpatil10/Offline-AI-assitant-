from __future__ import annotations

import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)

_REQ_TIMEOUT = 5  # seconds

# Practical models for a modest local machine (no GPU / limited RAM).
# SiT: smaller = lighter; the config keeps the active model configurable.
PREFERRED_MODELS = [
    "qwen2.5:1.5b",
    "qwen2.5:3b",
    "llama3.2:1b",
    "llama3.2:3b",
    "mistral:7b-instruct-q4_0",
    "llama3.1:8b-instruct-q4_0",
]


def ollama_is_running(base_url: str) -> bool:
    """Return True if the Ollama server responds on the given base URL."""
    try:
        resp = requests.get(f"{base_url}/api/version", timeout=_REQ_TIMEOUT)
        return resp.ok
    except requests.RequestException:
        return False


def list_available_models(base_url: str) -> list[str]:
    """Return names of models installed locally on the Ollama server.

    Returns an empty list if Ollama is unreachable.
    """
    try:
        resp = requests.get(f"{base_url}/api/tags", timeout=_REQ_TIMEOUT)
        resp.raise_for_status()
        payload: dict[str, Any] = resp.json()
        models = payload.get("models", [])
        return [str(model.get("name", "")) for model in models if model.get("name")]
    except (requests.RequestException, ValueError):
        logger.warning("Could not list Ollama models on %s", base_url)
        return []


def pick_recommended_model(available: list[str]) -> tuple[str, bool]:
    """Choose the first preferred-and-available model.

    Returns (model_name_or_empty, found_any).
    """
    if not available:
        return "", False
    for candidate in PREFERRED_MODELS:
        if candidate in available:
            return candidate, True
    # Fall back to real model names Ollama returns, e.g. "<name>:<tag>".
    return available[0], True


def resolve_model(base_url: str, configured: str, available: list[str]) -> str:
    """Resolve which model to use for generation.

    Priority: configured (from settings) > auto-recommended > first available.
    Returns "" if Ollama has no usable model installed.
    """
    if configured and configured in available:
        return configured
    recommended, _ = pick_recommended_model(available)
    return recommended


def detect_ollama(base_url: str) -> dict[str, Any]:
    """One-shot environment check used by UI + scripts.

    Returns:
        {
          "running": bool,
          "models": [str, ...],
          "recommended_model": str | "",
          "resolve_reason": str,
        }
    """
    running = ollama_is_running(base_url)
    models = list_available_models(base_url) if running else []
    recommended, found = pick_recommended_model(models)
    if running and not found:
        reason = "Ollama is running but no models are installed."
    elif not running:
        reason = "Ollama server is not running."
    else:
        reason = f"Recommended from installed models: {recommended}"
    return {
        "running": running,
        "models": models,
        "recommended_model": recommended,
        "resolve_reason": reason,
    }