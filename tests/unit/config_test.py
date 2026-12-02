from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from pydantic import ValidationError

from linkedin_idea_to_post.config import (
    APP_DIR,
    AppConfig,
    load_config_from_toml_text,
    resolve_config_path,
)


def test_resolve_config_path_priority(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("LI2P_CONFIG", raising=False)

    # Lowest priority fallback: APP_DIR/config.toml (and ignores a directory named config.toml)
    (tmp_path / "config.toml").mkdir()
    assert resolve_config_path() == APP_DIR / "config.toml"
    (tmp_path / "config.toml").rmdir()

    # CWD config.toml takes priority over APP_DIR
    cwd_file = tmp_path / "config.toml"
    cwd_file.write_text("", encoding="utf-8")
    assert resolve_config_path() == cwd_file.resolve()

    # LI2P_CONFIG takes priority over CWD config.toml and expands ~
    monkeypatch.setenv("LI2P_CONFIG", "~/custom-env.toml")
    assert resolve_config_path() == Path("~/custom-env.toml").expanduser()

    # Explicit path takes priority over both LI2P_CONFIG and CWD config.toml
    explicit = tmp_path / "explicit.toml"
    assert resolve_config_path(explicit) == explicit


def test_load_config_from_toml_text_preserves_env_overrides_and_ignores_disk_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config.toml").write_text(
        "[storage]\npost_get_all_page_size = 99\n", encoding="utf-8"
    )
    env_file = tmp_path / "env.toml"
    env_file.write_text("[drafting]\nvoice_examples_count = 99\n", encoding="utf-8")
    monkeypatch.setenv("LI2P_CONFIG", str(env_file))

    monkeypatch.setenv("STORAGE__POST_GET_ALL_PAGE_SIZE", "77")
    monkeypatch.setenv("WRITER_LLM__API_KEY", "env-secret-key")

    cfg = load_config_from_toml_text(
        "[storage]\npost_get_all_page_size = 12\n\n"
        '[writer_llm]\nmodel = "gemini/test-model"\napi_key = "toml-key"\n'
    )

    assert type(cfg) is AppConfig
    assert cfg.storage.post_get_all_page_size == 77
    assert cfg.drafting.voice_examples_count == 3
    assert cfg.writer_llm is not None
    assert cfg.writer_llm.model == "gemini/test-model"
    assert cfg.writer_llm.api_key.get_secret_value() == "env-secret-key"


def test_load_config_from_toml_text_rejects_invalid_toml_and_schema() -> None:
    with pytest.raises(tomllib.TOMLDecodeError):
        load_config_from_toml_text("not = [valid toml")

    with pytest.raises(ValidationError):
        load_config_from_toml_text("[drafting]\ndraft_history_limit = 0\n")
