from __future__ import annotations

from app.core.ollama_check import (
    detect_ollama,
    list_available_models,
    ollama_is_running,
    pick_recommended_model,
    resolve_model,
)


class TestOllamaRunning:
    """Test connection detection against various mocked states."""

    def test_returns_false_on_connection_error(self, monkeypatch) -> None:
        import requests as _req

        def _raise(*a, **kw):
            raise _req.ConnectionError("nope")

        monkeypatch.setattr(_req, "get", _raise)
        assert ollama_is_running("http://localhost:11434") is False

    def test_returns_false_on_timeout(self, monkeypatch) -> None:
        import requests as _req

        def _raise(*a, **kw):
            raise _req.Timeout("timed out")

        monkeypatch.setattr(_req, "get", _raise)
        assert ollama_is_running("http://localhost:11434") is False


class TestListAvailableModels:
    def test_empty_on_unreachable(self, monkeypatch) -> None:
        import requests as _req

        def _raise(*a, **kw):
            raise _req.ConnectionError("refused")

        monkeypatch.setattr(_req, "get", _raise)
        assert list_available_models("http://localhost:11434") == []

    def test_parses_model_names(self, monkeypatch) -> None:
        import requests as _req

        class FakeResp:
            status_code = 200
            ok = True

            def json(self):
                return {
                    "models": [
                        {"name": "qwen2.5:1.5b"},
                        {"name": "llama3.2:3b"},
                    ]
                }

            def raise_for_status(self):
                pass

        monkeypatch.setattr(_req, "get", lambda *a, **kw: FakeResp())
        models = list_available_models("http://localhost:11434")
        assert models == ["qwen2.5:1.5b", "llama3.2:3b"]


class TestPickRecommendedModel:
    def test_prefers_first_preferred(self) -> None:
        assert pick_recommended_model(["llama3.2:3b", "qwen2.5:1.5b"]) == (
            "qwen2.5:1.5b",
            True,
        )

    def test_falls_back_to_first_installed(self) -> None:
        assert pick_recommended_model(["custom-model:latest"]) == (
            "custom-model:latest",
            True,
        )

    def test_returns_empty_when_no_models(self) -> None:
        assert pick_recommended_model([]) == ("", False)


class TestResolveModel:
    def test_configured_when_available(self) -> None:
        assert resolve_model(
            "http://x", "llama3.2:3b", ["llama3.2:3b"]
        ) == "llama3.2:3b"

    def test_auto_when_configured_not_found(self) -> None:
        assert resolve_model(
            "http://x", "not-here", ["qwen2.5:1.5b"]
        ) == "qwen2.5:1.5b"

    def test_empty_when_no_models(self) -> None:
        assert resolve_model("http://x", "", []) == ""


class TestDetectOllama:
    def test_reports_not_running(self, monkeypatch) -> None:
        import requests as _req

        def _raise(*a, **kw):
            raise _req.ConnectionError("nope")

        monkeypatch.setattr(_req, "get", _raise)
        info = detect_ollama("http://localhost:11434")
        assert info["running"] is False
        assert info["models"] == []
        assert info["recommended_model"] == ""

    def test_reports_running_with_models(self, monkeypatch) -> None:
        import requests as _req

        calls: list[str] = []

        def _fake_get(url, **kw):
            calls.append(url)
            class _R:
                ok = True
                status_code = 200
                def json(self):
                    if "/tags" in url:
                        return {"models": [{"name": "qwen2.5:1.5b"}]}
                    return {"version": "0.6.0"}
                def raise_for_status(self):
                    pass
            return _R()

        monkeypatch.setattr(_req, "get", _fake_get)
        info = detect_ollama("http://localhost:11434")
        assert info["running"] is True
        assert info["models"] == ["qwen2.5:1.5b"]
        assert info["recommended_model"] == "qwen2.5:1.5b"