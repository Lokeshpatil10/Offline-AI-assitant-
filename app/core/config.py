# Application configuration is centralized here.
# Env-specific values come from a local .env file (see .env.example).
#
# Critical rules:
# - Never hard-code secrets or machine-specific paths in code.
# - Keep configuration values in one place (this module + .env).

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

APP_NAME = "Private AI Knowledge Assistant"
APP_VERSION = "0.1.0"

# Project root = parent of the app/ directory (this file is app/core/config.py).
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _as_int(value: str, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_float(value: str, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _as_path(value: str, default: Path) -> Path:
    raw = value.strip() if value else ""
    if not raw:
        return default
    p = Path(raw)
    if p.is_absolute():
        return p
    return PROJECT_ROOT / p


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables (.env)."""

    # --- Paths (relative values resolve against PROJECT_ROOT) ---
    data_dir: Path = PROJECT_ROOT / "data"
    documents_dir: Path = PROJECT_ROOT / "data" / "documents"
    chroma_dir: Path = PROJECT_ROOT / "data" / "chroma"
    db_path: Path = PROJECT_ROOT / "data" / "app.db"
    auth_db_path: Path = PROJECT_ROOT / "data" / "auth.db"
    log_dir: Path = PROJECT_ROOT / "data" / "logs"

    # --- Local LLM (Ollama) ---
    ollama_base_url: str = "http://localhost:11434"
    # Leave empty to auto-detect from the models actually available on Ollama.
    ollama_model: str = ""
    llm_temperature: float = 0.1
    llm_max_tokens: int = 512
    llm_timeout_seconds: int = 120

    # --- Embeddings ---
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"

    # --- Chunking / retrieval ---
    chunk_size: int = 500
    chunk_overlap: int = 50
    retrieval_top_k: int = 4
    # Cosine similarity gate: retrieved chunks below this are treated as
    # "not found" instead of being sent to the LLM as context.
    min_chunk_similarity: float = 0.35

    # --- Document ingestion ---
    max_upload_mb: int = 50

    # --- Auth (Phase 7) ---
    admin_username: str = "admin"
    # Leave empty to auto-generate a random admin password on first run.
    admin_password: str = ""

    # --- Logging ---
    log_level: str = "INFO"

    def ensure_data_dirs(self) -> None:
        for path in (
            self.data_dir,
            self.documents_dir,
            self.chroma_dir,
            self.log_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def as_dict(self) -> dict:
        return {
            "app_name": APP_NAME,
            "app_version": APP_VERSION,
            "data_dir": str(self.data_dir),
            "documents_dir": str(self.documents_dir),
            "chroma_dir": str(self.chroma_dir),
            "db_path": str(self.db_path),
            "auth_db_path": str(self.auth_db_path),
            "log_dir": str(self.log_dir),
            "ollama_base_url": self.ollama_base_url,
            "ollama_model": self.ollama_model,
            "embedding_model_name": self.embedding_model_name,
            "chunk_size": self.chunk_size,
            "chunk_overlap": self.chunk_overlap,
            "retrieval_top_k": self.retrieval_top_k,
            "min_chunk_similarity": self.min_chunk_similarity,
            "max_upload_mb": self.max_upload_mb,
            "log_level": self.log_level,
        }


def load_settings(env_file: str | None = None) -> Settings:
    """Load settings from environment variables and an optional .env file.

    Explicit environment variables take precedence over .env values.
    """
    if env_file is None:
        env_file = str(PROJECT_ROOT / ".env")
    load_dotenv(dotenv_path=env_file, override=False)

    return Settings(
        data_dir=_as_path(os.getenv("DATA_DIR", ""), PROJECT_ROOT / "data"),
        documents_dir=_as_path(
            os.getenv("DOCUMENTS_DIR", ""), PROJECT_ROOT / "data" / "documents"
        ),
        chroma_dir=_as_path(
            os.getenv("CHROMA_DIR", ""), PROJECT_ROOT / "data" / "chroma"
        ),
        db_path=_as_path(os.getenv("DB_PATH", ""), PROJECT_ROOT / "data" / "app.db"),
        auth_db_path=_as_path(
            os.getenv("AUTH_DB_PATH", ""), PROJECT_ROOT / "data" / "auth.db"
        ),
        log_dir=_as_path(os.getenv("LOG_DIR", ""), PROJECT_ROOT / "data" / "logs"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
        ollama_model=os.getenv("OLLAMA_MODEL", "").strip(),
        embedding_model_name=os.getenv(
            "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
        ).strip(),
        chunk_size=_as_int(os.getenv("CHUNK_SIZE", ""), 500),
        chunk_overlap=_as_int(os.getenv("CHUNK_OVERLAP", ""), 50),
        retrieval_top_k=_as_int(os.getenv("RETRIEVAL_TOP_K", ""), 4),
        min_chunk_similarity=_as_float(os.getenv("MIN_CHUNK_SIMILARITY", ""), 0.35),
        max_upload_mb=_as_int(os.getenv("MAX_UPLOAD_MB", ""), 50),
        admin_username=os.getenv("ADMIN_USERNAME", "admin").strip() or "admin",
        admin_password=os.getenv("ADMIN_PASSWORD", ""),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
    )