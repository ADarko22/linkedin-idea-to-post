from __future__ import annotations

import os
import tempfile
import tomllib
from pathlib import Path
from typing import Any, Literal

import tomli_w

from linkedin_idea_to_post.config import AppConfig

ApiKeyAction = Literal["keep", "set", "clear"]
_VALID_API_KEY_ACTIONS = frozenset({"keep", "set", "clear"})


def _atomic_write_toml(
    path: Path,
    data: dict[str, Any],
    *,
    mode: int | None = None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = tomli_w.dumps(data)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            # Apply restrictive permissions before secret content is written or exposed.
            if mode is not None:
                os.chmod(tmp_path, mode)
            tmp_file.write(rendered)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise


def _load_toml_or_empty(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    with path.open("rb") as fh:
        return tomllib.load(fh)


def _set_api_key_secret(secrets_path: Path, api_key: str) -> None:
    data = _load_toml_or_empty(secrets_path)
    writer_llm = data.get("writer_llm")
    if not isinstance(writer_llm, dict):
        writer_llm = {}
        data["writer_llm"] = writer_llm
    writer_llm["api_key"] = api_key
    _atomic_write_toml(secrets_path, data, mode=0o600)


def _clear_api_key_secret(secrets_path: Path) -> None:
    if not secrets_path.is_file():
        return
    data = _load_toml_or_empty(secrets_path)
    writer_llm = data.get("writer_llm")
    if isinstance(writer_llm, dict):
        writer_llm.pop("api_key", None)
        if not writer_llm:
            data.pop("writer_llm", None)
    if not data:
        secrets_path.unlink(missing_ok=True)
        return
    _atomic_write_toml(secrets_path, data, mode=0o600)


def save_config(
    config: AppConfig,
    config_path: Path,
    secrets_path: Path,
    *,
    api_key_action: ApiKeyAction = "keep",
    new_api_key: str | None = None,
) -> None:
    """Persist non-secret settings to ``config_path`` and manage API key in ``secrets_path``."""
    if api_key_action not in _VALID_API_KEY_ACTIONS:
        raise ValueError(f"Unsupported api_key_action: {api_key_action!r}")

    cleaned_key = (new_api_key or "").strip()
    if api_key_action == "set" and not cleaned_key:
        raise ValueError(
            "new_api_key must be non-empty when api_key_action='set'; "
            "use api_key_action='clear' to remove the stored key."
        )

    if config_path.resolve() == secrets_path.resolve():
        raise ValueError("config_path and secrets_path must be distinct files.")

    config_payload: dict[str, Any] = config.model_dump(
        mode="json",
        exclude={"writer_llm": {"api_key"}},
    )
    _atomic_write_toml(config_path, config_payload)

    if api_key_action == "keep":
        return
    if api_key_action == "set":
        _set_api_key_secret(secrets_path, cleaned_key)
        return
    _clear_api_key_secret(secrets_path)
