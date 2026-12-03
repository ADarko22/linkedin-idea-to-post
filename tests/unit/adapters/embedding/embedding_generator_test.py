from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from linkedin_idea_to_post.adapters.embedding import embedding_generator
from linkedin_idea_to_post.config import EmbeddingSettings


def _make_fake_torch(
    *, cuda_available: bool, mps_available: bool | None
) -> SimpleNamespace:
    cuda = SimpleNamespace(is_available=lambda: cuda_available)
    backends = (
        SimpleNamespace()
        if mps_available is None
        else SimpleNamespace(mps=SimpleNamespace(is_available=lambda: mps_available))
    )
    return SimpleNamespace(cuda=cuda, backends=backends)


def _patch_torch(monkeypatch: pytest.MonkeyPatch, fake_torch: SimpleNamespace) -> None:
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    if hasattr(embedding_generator, "torch"):
        monkeypatch.setattr(embedding_generator, "torch", fake_torch)


class _RecordingSentenceTransformer:
    def __init__(
        self,
        init_calls: list[tuple[tuple[Any, ...], dict[str, Any]]],
        saved_paths: list[str],
        *args: Any,
        **kwargs: Any,
    ) -> None:
        self._saved_paths = saved_paths
        init_calls.append((args, kwargs))

    def save(self, path: str) -> None:
        self._saved_paths.append(path)


@pytest.mark.parametrize(
    ("cuda_available", "mps_available", "expected_device"),
    [
        (True, True, "cuda"),
        (False, True, "mps"),
        (False, False, "cpu"),
        (False, None, "cpu"),
    ],
)
def test_resolve_torch_device_auto_fallback(
    monkeypatch: pytest.MonkeyPatch,
    cuda_available: bool,
    mps_available: bool | None,
    expected_device: str,
) -> None:
    _patch_torch(
        monkeypatch,
        _make_fake_torch(cuda_available=cuda_available, mps_available=mps_available),
    )
    assert embedding_generator.resolve_torch_device("auto") == expected_device


@pytest.mark.parametrize("explicit_device", ["cpu", "mps", "cuda"])
def test_resolve_torch_device_explicit_passthrough(explicit_device: str) -> None:
    assert embedding_generator.resolve_torch_device(explicit_device) == explicit_device


def test_embedding_generator_cache_miss_loads_once_and_saves_weights(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _patch_torch(
        monkeypatch, _make_fake_torch(cuda_available=False, mps_available=True)
    )
    init_calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    saved_paths: list[str] = []

    monkeypatch.setattr(
        embedding_generator,
        "SentenceTransformer",
        lambda *args, **kwargs: _RecordingSentenceTransformer(
            init_calls, saved_paths, *args, **kwargs
        ),
    )

    local_model_path = tmp_path / "nested" / "models" / "all-MiniLM-L6-v2"
    settings = EmbeddingSettings(
        model_name="all-MiniLM-L6-v2",
        local_model_path=local_model_path,
        device="auto",
    )

    generator = embedding_generator.PyTorchEmbeddingGenerator(settings)

    assert isinstance(generator._sentence_transformer, _RecordingSentenceTransformer)
    assert init_calls == [(("all-MiniLM-L6-v2",), {"device": "mps"})]
    assert local_model_path.is_dir()
    assert saved_paths == [str(local_model_path)]


def test_embedding_generator_cache_hit_loads_from_local_dir(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    init_calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    saved_paths: list[str] = []

    monkeypatch.setattr(
        embedding_generator,
        "SentenceTransformer",
        lambda *args, **kwargs: _RecordingSentenceTransformer(
            init_calls, saved_paths, *args, **kwargs
        ),
    )

    local_model_path = tmp_path / "models" / "all-MiniLM-L6-v2"
    local_model_path.mkdir(parents=True)
    (local_model_path / "config.json").write_text("{}", encoding="utf-8")

    settings = EmbeddingSettings(
        model_name="all-MiniLM-L6-v2",
        local_model_path=local_model_path,
        device="cpu",
    )

    generator = embedding_generator.PyTorchEmbeddingGenerator(settings)

    assert isinstance(generator._sentence_transformer, _RecordingSentenceTransformer)
    assert init_calls == [
        ((), {"model_name_or_path": str(local_model_path), "device": "cpu"})
    ]
    assert saved_paths == []
