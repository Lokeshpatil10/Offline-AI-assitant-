from __future__ import annotations

import os

from app.core.config import APP_NAME, PROJECT_ROOT, Settings, load_settings


class TestSettingsDefaults:
    """Ensure load_settings() returns sensible defaults."""

    def test_app_name_is_defined(self) -> None:
        assert APP_NAME == "Document Search Engine"

    def test_settings_are_dataclass(self) -> None:
        from dataclasses import fields

        assert len(fields(Settings)) > 0

    def test_load_settings_returns_settings(self, tmp_path, monkeypatch) -> None:
        monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
        settings = load_settings()
        assert isinstance(settings, Settings)
        assert settings.ollama_base_url.startswith("http")


class TestSettingsPaths:
    """All paths in Settings should be absolute Path objects."""

    def test_paths_are_absolute(self) -> None:
        s = load_settings()
        assert s.data_dir.is_absolute()
        assert s.documents_dir.is_absolute()
        assert s.chroma_dir.is_absolute()
        assert s.db_path.is_absolute()
        assert s.auth_db_path.is_absolute()

    def test_defaults_under_project_data(self, tmp_path, monkeypatch) -> None:
        # Use a nonexistent env file so a developer's local `.env` cannot
        # change the defaults under test. Clear account vars that an earlier
        # load_settings() may have copied into os.environ.
        monkeypatch.delenv("ADMIN_USERNAME", raising=False)
        monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
        s = load_settings(env_file=str(tmp_path / "missing.env"))
        assert s.data_dir == PROJECT_ROOT / "data"
        assert s.chroma_dir == PROJECT_ROOT / "data" / "chroma"
        assert s.db_path == PROJECT_ROOT / "data" / "app.db"
        assert s.auth_db_path == PROJECT_ROOT / "data" / "auth.db"
        assert s.admin_username == "admin"
        assert s.admin_password == ""


class TestSettingsOverride:
    """Environment variables override defaults."""

    def test_env_override(self, monkeypatch) -> None:
        monkeypatch.setenv("OLLAMA_MODEL", "mistral:7b")
        monkeypatch.setenv("CHUNK_SIZE", "800")
        monkeypatch.setenv("CHUNK_OVERLAP", "100")
        monkeypatch.setenv("RETRIEVAL_TOP_K", "8")
        monkeypatch.setenv("ADMIN_USERNAME", "root")
        monkeypatch.setenv("ADMIN_PASSWORD", "hunter2")
        s = load_settings()
        assert s.ollama_model == "mistral:7b"
        assert s.chunk_size == 800
        assert s.chunk_overlap == 100
        assert s.retrieval_top_k == 8
        assert s.admin_username == "root"
        assert s.admin_password == "hunter2"

    def test_min_similarity_default_and_override(self, monkeypatch) -> None:
        monkeypatch.setenv("MIN_CHUNK_SIMILARITY", "")
        assert load_settings().min_chunk_similarity == 0.35
        monkeypatch.setenv("MIN_CHUNK_SIMILARITY", "0.5")
        assert load_settings().min_chunk_similarity == 0.5
        monkeypatch.setenv("MIN_CHUNK_SIMILARITY", "nope")
        assert load_settings().min_chunk_similarity == 0.35

    def test_invalid_int_falls_back_to_default(self, monkeypatch) -> None:
        monkeypatch.setenv("CHUNK_SIZE", "not-a-number")
        s = load_settings()
        assert s.chunk_size == 500  # default


class TestEnsureDataDirs:
    def test_ensure_creates_dirs(self, monkeypatch, tmp_path) -> None:
        data = tmp_path / "test_data"
        monkeypatch.setenv("DATA_DIR", str(data))
        monkeypatch.setenv("DOCUMENTS_DIR", str(data / "docs"))
        monkeypatch.setenv("CHROMA_DIR", str(data / "chroma"))
        monkeypatch.setenv("LOG_DIR", str(data / "logs"))
        s = load_settings()
        s.ensure_data_dirs()
        assert (data / "docs").is_dir()
        assert (data / "chroma").is_dir()
        assert (data / "logs").is_dir()