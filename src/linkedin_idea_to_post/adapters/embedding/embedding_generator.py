from collections.abc import Callable
from datetime import UTC, datetime

import numpy as np
from sentence_transformers import SentenceTransformer

from linkedin_idea_to_post.config import EmbeddingSettings
from linkedin_idea_to_post.domain.embedding import EmbeddingGenerator, TextEmbedding
from linkedin_idea_to_post.domain.post import Post, PostEmbedding
from linkedin_idea_to_post.domain.post_helpers import sanitize_body


def resolve_torch_device(device: str) -> str:
    """Resolve 'auto' to the best available PyTorch accelerator; pass explicit devices through."""
    if device != "auto":
        return device

    import torch

    if torch.cuda.is_available():
        return "cuda"
    mps_backend = getattr(torch.backends, "mps", None)
    if mps_backend is not None and mps_backend.is_available():
        return "mps"
    return "cpu"


def _load_or_download_model(
    embedding_settings: EmbeddingSettings,
    resolved_device: str,
) -> SentenceTransformer:
    local_model_path = embedding_settings.local_model_path
    if local_model_path.is_dir() and any(local_model_path.iterdir()):
        return SentenceTransformer(
            model_name_or_path=str(local_model_path),
            device=resolved_device,
        )

    print(
        f"Model not found at {local_model_path}. Downloading {embedding_settings.model_name}..."
    )
    model = SentenceTransformer(
        embedding_settings.model_name,
        device=resolved_device,
    )
    # Persist weights locally for offline runs and return the loaded instance directly.
    local_model_path.mkdir(parents=True, exist_ok=True)
    model.save(str(local_model_path))
    return model


class PyTorchEmbeddingGenerator(EmbeddingGenerator):
    def __init__(
        self,
        embedding_settings: EmbeddingSettings,
        timestamp_provider: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        resolved_device = resolve_torch_device(embedding_settings.device)
        self._sentence_transformer = _load_or_download_model(
            embedding_settings, resolved_device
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
