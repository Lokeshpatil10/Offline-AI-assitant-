from __future__ import annotations

import pytest
import requests

from app.llm.ollama_service import (
    OllamaError,
    OllamaModelNotFoundError,
    OllamaService,
    OllamaUnavailableError,
)


class _FakeResponse:
    def __init__(self, json_payload=None, status_code=200, error=None):
        self._json_payload = json_payload
        self.status_code = status_code
        self.error = error
        self.ok = 200 <= status_code < 400

    def raise_for_status(self):
        if not self.ok:
            raise requests.HTTPError(f"status {self.status_code}")

    def json(self):
        if self.error:
            raise ValueError("bad json")
        return self._json_payload


def test_construction_is_cheap_and_offline(monkeypatch) -> None:
    monkeypatch.setattr(
        requests, "get", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no I/O expected"))
    )
    svc = OllamaService("http://localhost:11434", model="qwen2.5:1.5b")
    assert svc.model == "qwen2.5:1.5b"


def test_is_running_true_when_server_answers(monkeypatch) -> None:
    monkeypatch.setattr(requests, "get", lambda *a, **k: _FakeResponse(json_payload={"version": "0.6"}))
    assert OllamaService("http://localhost:11434").is_running() is True


def test_is_running_false_on_network_error(monkeypatch) -> None:
    def boom(*a, **k):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(requests, "get", boom)
    assert OllamaService("http://localhost:11434").is_running() is False


def test_list_models_parses_tags(monkeypatch) -> None:
    payload = {"models": [{"name": "qwen2.5:1.5b"}, {"name": "llama3.2:1b"}]}
    monkeypatch.setattr(requests, "get", lambda *a, **k: _FakeResponse(json_payload=payload))
    assert OllamaService("http://localhost:11434").list_models() == ["qwen2.5:1.5b", "llama3.2:1b"]


def test_list_models_empty_on_error(monkeypatch) -> None:
    def boom(*a, **k):
        raise requests.ConnectionError("refused")

    monkeypatch.setattr(requests, "get", boom)
    assert OllamaService("http://localhost:11434").list_models() == []


def test_chat_sends_markdown_messages_and_returns_content(monkeypatch) -> None:
    sent: dict = {}

    def fake_post(url, json=None, timeout=None):
        sent.update(json)
        return _FakeResponse(json_payload={"message": {"role": "assistant", "content": "Two days [1]."}})

    monkeypatch.setattr(requests, "get", lambda *a, **k: _FakeResponse(json_payload={"version": "0.6"}))
    monkeypatch.setattr(requests, "post", fake_post)
    svc = OllamaService("http://localhost:11434", model="qwen2.5:1.5b")
    reply = svc.chat([{"role": "user", "content": "hi"}], temperature=0.1, max_tokens=128)
    assert reply == "Two days [1]."
    assert sent["model"] == "qwen2.5:1.5b"
    assert sent["stream"] is False
    assert sent["messages"] == [{"role": "user", "content": "hi"}]
    assert sent["options"]["temperature"] == 0.1
    assert sent["options"]["num_predict"] == 128


def test_chat_raises_when_server_down(monkeypatch) -> None:
    def boom(*a, **k):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(requests, "get", lambda *a, **k: _FakeResponse(json_payload={"version": "0.6"}))
    monkeypatch.setattr(requests, "post", boom)
    svc = OllamaService("http://localhost:11434", model="qwen2.5:1.5b")
    with pytest.raises(OllamaUnavailableError):
        svc.chat([{"role": "user", "content": "hi"}])


def test_chat_raises_model_not_found(monkeypatch) -> None:
    payload = {"error": "model 'nope:1b' not found, try pulling it first"}
    monkeypatch.setattr(requests, "get", lambda *a, **k: _FakeResponse(json_payload={"version": "0.6"}))
    monkeypatch.setattr(requests, "post", lambda *a, **k: _FakeResponse(json_payload=payload))
    svc = OllamaService("http://localhost:11434", model="nope:1b")
    with pytest.raises(OllamaModelNotFoundError):
        svc.chat([{"role": "user", "content": "hi"}])


def test_chat_raises_empty_reply(monkeypatch) -> None:
    monkeypatch.setattr(requests, "get", lambda *a, **k: _FakeResponse(json_payload={"version": "0.6"}))
    monkeypatch.setattr(requests, "post", lambda *a, **k: _FakeResponse(json_payload={"message": {"content": "  "}}))
    svc = OllamaService("http://localhost:11434", model="qwen2.5:1.5b")
    with pytest.raises(OllamaError):
        svc.chat([{"role": "user", "content": "hi"}])


def test_chat_requires_configured_model() -> None:
    svc = OllamaService("http://localhost:11434")
    with pytest.raises(OllamaError):
        svc.chat([{"role": "user", "content": "hi"}])