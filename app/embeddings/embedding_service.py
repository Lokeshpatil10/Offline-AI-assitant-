from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Generates embeddings locally using Sentence Transformers.

    The model is loaded lazily (only on first use) and can be swapped via
    configuration. Everything runs on this machine — no external API calls.
    """

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self._dimension: int | None = None

    def _load_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading embedding model '%s' (first use)...", self.model_name)
            self._model = SentenceTransformer(self.model_name)
            if self._dimension is None:
                getter = getattr(
                    self._model, "get_embedding_dimension", None
                ) or self._model.get_sentence_embedding_dimension
                self._dimension = int(getter() or 384)
            logger.info("Embedding model loaded (dimension=%d).", self._dimension)
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts. Returns a list of vectors."""
        if not texts:
            return []
        model = self._load_model()
        embeddings = model.encode(texts, convert_to_numpy=True)
        return [list(map(float, vector)) for vector in embeddings]

    def embed_query(self, text: str) -> list[float]:
        """Embed a single query string."""
        return self.embed_texts([text])[0]

    @property
    def dimension(self) -> int:
        if self._dimension is None:
            self._load_model()
        return self._dimension or 384

    def unload(self) -> None:
        self._model = None
        self._dimension = None