from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from linkedin_idea_to_post.config import EmbeddingSettings
from linkedin_idea_to_post.domain.embedding import EmbeddingGenerator, TextEmbedding
from linkedin_idea_to_post.domain.post import Post, PostEmbedding
from linkedin_idea_to_post.domain.post_helpers import sanitize_body


def _retrieve_embedding_model(embedding_settings: EmbeddingSettings) -> str | Path:
    local_model_path = embedding_settings.local_model_path

    # Check if local path already exists and has files
    if local_model_path.exists() and any(local_model_path.iterdir()):
        return local_model_path

    # If not found locally, download using the model name string
    print(
        f"Model not found at {local_model_path}. Downloading {embedding_settings.model_name}..."
    )
    temp_model = SentenceTransformer(embedding_settings.model_name)

    # Save weights locally for future offline runs
    local_model_path.mkdir(parents=True, exist_ok=True)
    temp_model.save(str(local_model_path))

    return embedding_settings.model_name


class PyTorchEmbeddingGenerator(EmbeddingGenerator):
    def __init__(
        self,
        embedding_settings: EmbeddingSettings,
        timestamp_provider: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        embedding_model = _retrieve_embedding_model(embedding_settings)
        self._sentence_transformer = SentenceTransformer(
            model_name_or_path=embedding_model,
            device=embedding_settings.device,
        )
        self._embedding_settings = embedding_settings
        self._timestamp_provider = timestamp_provider

    def generate(self, post: Post) -> PostEmbedding:
        # Embed NFKD-sanitized body so Unicode styling does not degrade semantic vectors
        embeddings = self._sentence_transformer.encode(
            sanitize_body(post.body), convert_to_numpy=True
        )
        embedding_vector = np.asarray(embeddings, dtype=np.float32).tolist()
        now = self._timestamp_provider()
        return PostEmbedding(
            post_id=post.id,
            embedding_model=self._embedding_settings.model_name,
            dimensions=len(embedding_vector),
            vector=embedding_vector,
            created_at=now,
            updated_at=now,
        )

    def embed_text(self, text: str) -> TextEmbedding:
        embeddings = self._sentence_transformer.encode(text, convert_to_numpy=True)
        embedding_vector = np.asarray(embeddings, dtype=np.float32).tolist()
        return TextEmbedding(
            vector=embedding_vector,
            embedding_model=self._embedding_settings.model_name,
            dimensions=len(embedding_vector),
        )
