from __future__ import annotations

from pathlib import Path

from pydantic import SecretStr

from linkedin_idea_to_post.config import AppConfig, LlmSettings
from linkedin_idea_to_post.ui.gui.config_state import (
    ConfigState,
    format_config_value,
)


def test_format_config_value_masks_and_reveals_secret_str() -> None:
    secret = SecretStr("secret123")
    empty_secret = SecretStr("")

    assert format_config_value("api_key", secret, reveal_secrets=False) == "••••••••"
    assert format_config_value("api_key", secret, reveal_secrets=True) == "secret123"
    assert format_config_value("api_key", empty_secret, reveal_secrets=False) == "—"
    assert format_config_value("api_key", empty_secret, reveal_secrets=True) == "—"
    assert format_config_value("api_key", "plain", reveal_secrets=False) == "••••••••"
    assert format_config_value("api_key", "plain", reveal_secrets=True) == "plain"
    assert format_config_value("tags", ["a", "b"], reveal_secrets=False) == "a, b"
    assert format_config_value("optional", None, reveal_secrets=False) == "—"


def test_config_state_toggle_and_sections_unwrap_secrets(tmp_path: Path) -> None:
    toml_path = tmp_path / "config.toml"
    state = ConfigState(resolved_path=toml_path)
    assert state.resolved_path == toml_path
    assert state.reveal_secrets is False
    assert state.toggle_secrets() is True
    assert state.toggle_secrets() is False

    cfg = AppConfig(writer_llm=LlmSettings(api_key=SecretStr("top-secret")))
    sections = state.config_sections(cfg)
    assert "storage" in sections
    assert "drafting" in sections
    assert "embedding" in sections
    assert (
        format_config_value(
            "api_key", sections["writer_llm"]["api_key"], reveal_secrets=False
        )
        == "••••••••"
    )
    assert (
        format_config_value(
            "api_key", sections["writer_llm"]["api_key"], reveal_secrets=True
        )
        == "top-secret"
    )
