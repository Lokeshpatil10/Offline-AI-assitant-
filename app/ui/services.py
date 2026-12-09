from __future__ import annotations

import streamlit as st

from app.auth.access import AccessControl
from app.auth.service import AuthService
from app.core.config import Settings, load_settings
from app.documents.document_service import DocumentService
from app.embeddings.embedding_service import EmbeddingService
from app.llm.ollama_service import OllamaService
from app.rag.pipeline import RAGPipeline
from app.retrieval.retriever import Retriever
from app.vectorstore.chroma_service import ChromaService


@st.cache_resource(show_spinner=False)
def _settings() -> Settings:
    settings = load_settings()
    settings.ensure_data_dirs()
    return settings


@st.cache_resource(show_spinner=False)
def _embeddings(model_name: str) -> EmbeddingService:
    return EmbeddingService(model_name)


@st.cache_resource(show_spinner=False)
def _vector_store(chroma_dir: str) -> ChromaService:
    return ChromaService(chroma_dir)


@st.cache_resource(show_spinner=False)
def _document_service(settings: Settings) -> DocumentService:
    embeddings = _embeddings(settings.embedding_model_name)
    vector_store = _vector_store(str(settings.chroma_dir))
    return DocumentService(
        settings,
        embedding_service=embeddings,
        vector_store=vector_store,
    )


@st.cache_resource(show_spinner=False)
def _auth_service(settings: Settings) -> AuthService:
    return AuthService(settings.auth_db_path)


@st.cache_resource(show_spinner=False)
def _access_control(settings: Settings) -> AccessControl:
    return AccessControl(_auth_service(settings), _document_service(settings))


class Services:
    """Aggregates the cached service instances used across UI pages."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.embeddings: EmbeddingService = _embeddings(settings.embedding_model_name)
        self.vector_store: ChromaService = _vector_store(str(settings.chroma_dir))
        self.documents: DocumentService = _document_service(settings)
        self.auth: AuthService = _auth_service(settings)
        self.access: AccessControl = _access_control(settings)

    def retriever(self) -> Retriever:
        return Retriever(self.embeddings, self.vector_store)

    def llm(self, model: str | None = None) -> OllamaService:
        return OllamaService(
            self.settings.ollama_base_url,
            model=model or self.settings.ollama_model,
            timeout_seconds=self.settings.llm_timeout_seconds,
        )

    def rag_pipeline(self, model: str | None = None) -> RAGPipeline:
        return RAGPipeline(
            self.retriever(),
            self.llm(model),
            temperature=self.settings.llm_temperature,
            max_tokens=self.settings.llm_max_tokens,
            min_similarity=self.settings.min_chunk_similarity,
        )


@st.cache_resource(show_spinner=False)
def get_services() -> Services:
    return Services(_settings())