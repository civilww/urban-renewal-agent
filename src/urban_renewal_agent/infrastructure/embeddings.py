"""Local BGE embedding adapter; model loading is deliberately lazy and explicit."""

from __future__ import annotations

from typing import Any

from urban_renewal_agent.domain.vector_models import BGE_SMALL_ZH_DIMENSION


class EmbeddingModelUnavailableError(RuntimeError):
    """Raised when the optional local sentence-transformers model is not available."""


class BgeSmallZhEmbedder:
    """Use the local `BAAI/bge-small-zh-v1.5` model for normalized Chinese embeddings."""

    model_name = "BAAI/bge-small-zh-v1.5"

    def __init__(self, model: Any | None = None) -> None:
        self._model = model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Load the model when needed and return one 512-dimensional vector per text."""

        if not texts:
            return []
        if any(not text.strip() for text in texts):
            raise ValueError("texts to embed must not be empty")
        model = self._model or self._load_model()
        self._model = model
        encoded = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        vectors = encoded.tolist() if hasattr(encoded, "tolist") else encoded
        result = [[float(value) for value in vector] for vector in vectors]
        for vector in result:
            if len(vector) != BGE_SMALL_ZH_DIMENSION:
                raise ValueError(
                    f"{self.model_name} must return {BGE_SMALL_ZH_DIMENSION}-dimensional vectors"
                )
        return result

    def _load_model(self) -> Any:
        """Import the optional dependency only when real local embedding is requested."""

        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as error:
            raise EmbeddingModelUnavailableError(
                "sentence-transformers is not installed; install it before real semantic indexing."
            ) from error
        return SentenceTransformer(self.model_name)
