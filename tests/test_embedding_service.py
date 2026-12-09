from __future__ import annotations

import sys

from app.embeddings.embedding_service import EmbeddingService


def _install_fake_transformer(recorder: dict | None = None) -> None:
    import numpy as np
    from types import SimpleNamespace

    class FakeST:
        def __init__(self, name):
            if recorder is not None:
                recorder["name"] = name

        def encode(self, texts, convert_to_numpy=True):
            if isinstance(texts, str):
                texts = [texts]
            return np.array([[1.0, 0.0, 0.0] for _ in texts])

        def get_sentence_embedding_dimension(self):
            return 3

    sys.modules["sentence_transformers"] = SimpleNamespace(SentenceTransformer=FakeST)


class TestEmbeddingService:
    def test_embed_texts_returns_list_of_vectors(self) -> None:
        _install_fake_transformer()
        service = EmbeddingService()
        vectors = service.embed_texts(["a", "b"])
        assert isinstance(vectors, list)
        assert len(vectors) == 2
        assert all(len(v) == 3 for v in vectors)
        assert all(isinstance(x, float) for x in vectors[0])

    def test_embed_query_returns_single_vector(self) -> None:
        _install_fake_transformer()
        service = EmbeddingService()
        vec = service.embed_query("hello")
        assert len(vec) == 3

    def test_empty_input_returns_empty(self) -> None:
        service = EmbeddingService()
        assert service.embed_texts([]) == []

    def test_dimension_property(self) -> None:
        _install_fake_transformer()
        service = EmbeddingService()
        assert service.dimension == 3

    def test_model_loads_lazily(self) -> None:
        recorder: dict = {}
        _install_fake_transformer(recorder)
        service = EmbeddingService()
        assert service._model is None
        assert service.dimension == 3  # forces load
        assert service._model is not None
        assert recorder.get("name") == "sentence-transformers/all-MiniLM-L6-v2"