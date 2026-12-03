from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from pydantic import SecretStr

from linkedin_idea_to_post.app_context import AppContext
from linkedin_idea_to_post.config import (
    AppConfig,
    DraftingSettings,
    EmbeddingSettings,
    LlmSettings,
    PersistenceSettings,
    default_local_model_path,
)
from linkedin_idea_to_post.ui.gui import config_state as config_state_mod
from linkedin_idea_to_post.ui.gui.config_state import (
    ConfigState,
    apply_config_save,
    embedding_model_options,
    format_config_value,
    llm_model_options,
)


def _make_config(
    tmp_path: Path,
    *,
    api_key: str = "existing-key",
    model: str = "gemini/gemini-3.5-flash-lite",
    embedding_model: str = "BAAI/bge-large-en-v1.5",
    local_model_path: Path | None = None,
) -> AppConfig:
    return AppConfig(
        storage=PersistenceSettings(
            db_path=tmp_path / "archive.db",
            post_get_all_page_size=10,
        ),
        drafting=DraftingSettings(
            voice_examples_count=3,
            knowledge_examples_count=5,
            draft_history_limit=5,
        ),
        embedding=EmbeddingSettings(
            model_name=embedding_model,
            local_model_path=(
                local_model_path
                if local_model_path is not None
                else default_local_model_path(embedding_model)
            ),
            device="auto",
        ),
        writer_llm=LlmSettings(
            api_key=SecretStr(api_key),
            model=model,
            temperature=0.5,
            max_tokens=4096,
        ),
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
    assert format_config_value("optional", "   ", reveal_secrets=False) == "—"
    assert format_config_value("api_key", SecretStr("   "), reveal_secrets=False) == "—"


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


def test_enter_edit_and_cancel_edit_lifecycle_and_idempotency(tmp_path: Path) -> None:
    cfg = _make_config(tmp_path)
    state = ConfigState(resolved_path=tmp_path / "config.toml")
    assert state.mode == "view"

    state.enter_edit(cfg)
    assert state.mode == "edit"
    assert state.form_values["writer_llm.model"] == cfg.writer_llm.model
    assert (
        state.form_values["storage.post_get_all_page_size"]
        == cfg.storage.post_get_all_page_size
    )
    assert state.form_values["embedding.model_name"] == cfg.embedding.model_name
    assert "embedding.local_model_path" not in state.form_values
    assert "writer_llm.api_key" not in state.form_values
    assert state.api_key_input == ""
    assert state.clear_api_key is False

    # Re-entering edit mode while already editing must preserve in-progress edits.
    state.set_field("writer_llm.temperature", 1.2)
    state.api_key_input = "draft-key"
    state.clear_api_key = True
    state.field_errors["writer_llm.model"] = "invalid"
    state.enter_edit(cfg)
    assert state.mode == "edit"
    assert state.form_values["writer_llm.temperature"] == 1.2
    assert state.api_key_input == "draft-key"
    assert state.clear_api_key is True

    state.cancel_edit()
    assert state.mode == "view"
    assert state.field_errors == {}
    assert state.api_key_input == ""
    assert state.clear_api_key is False


def test_embedding_model_switch_derives_local_path_via_validate_and_build(
    tmp_path: Path,
) -> None:
    custom_path = tmp_path / "custom-embedding-dir"
    cfg = _make_config(tmp_path, local_model_path=custom_path)
    state = ConfigState(resolved_path=tmp_path / "config.toml")
    state.enter_edit(cfg)
    assert state.embedding_model_changed(cfg) is False

    # Unchanged model_name must preserve a custom local_model_path on build.
    state.set_field("embedding.model_name", cfg.embedding.model_name)
    assert state.embedding_model_changed(cfg) is False
    built, errors = state.validate_and_build(cfg)
    assert errors == {}
    assert built is not None
    assert built.embedding.local_model_path == custom_path

    # Switching model_name lets EmbeddingSettings derive the matching cache folder.
    state.set_field("embedding.model_name", "all-MiniLM-L6-v2")
    assert state.embedding_model_changed(cfg) is True
    built, errors = state.validate_and_build(cfg)
    assert errors == {}
    assert built is not None
    assert built.embedding.model_name == "all-MiniLM-L6-v2"
    assert built.embedding.local_model_path == default_local_model_path(
        "all-MiniLM-L6-v2"
    )

    # Blank or env-locked model_name must not flag an embedding model change.
    state.set_field("embedding.model_name", "   ")
    assert state.embedding_model_changed(cfg) is False
    model_locked = ConfigState(
        resolved_path=tmp_path / "config.toml",
        env_overrides={"embedding.model_name": "EMBEDDING__MODEL_NAME"},
    )
    model_locked.enter_edit(cfg)
    model_locked.form_values["embedding.model_name"] = "all-MiniLM-L6-v2"
    assert model_locked.embedding_model_changed(cfg) is False

    # When local_model_path is env-locked, switching model_name must preserve it.
    locked_path = tmp_path / "locked-model"
    locked_cfg = _make_config(tmp_path, local_model_path=locked_path)
    locked_state = ConfigState(
        resolved_path=tmp_path / "config.toml",
        env_overrides={"embedding.local_model_path": "EMBEDDING__LOCAL_MODEL_PATH"},
    )
    locked_state.enter_edit(locked_cfg)
    locked_state.set_field("embedding.model_name", "all-MiniLM-L6-v2")
    assert locked_state.embedding_model_changed(locked_cfg) is True
    built, errors = locked_state.validate_and_build(locked_cfg)
    assert errors == {}
    assert built is not None
    assert built.embedding.model_name == "all-MiniLM-L6-v2"
    assert built.embedding.local_model_path == locked_path


def test_env_locked_field_protection(tmp_path: Path) -> None:
    cfg = _make_config(tmp_path, model="gemini/gemini-2.5-pro")
    state = ConfigState(
        resolved_path=tmp_path / "config.toml",
        env_overrides={"writer_llm.model": "WRITER_LLM__MODEL"},
    )

    assert state.is_env_locked("writer_llm.model") is True
    assert state.is_env_locked("writer_llm.temperature") is False
    badge = state.env_badge_text("writer_llm.model")
    assert badge is not None and "WRITER_LLM__MODEL" in badge
    assert state.env_badge_text("writer_llm.temperature") is None

    state.enter_edit(cfg)
    state.set_field("writer_llm.model", "other")
    state.set_field("writer_llm.temperature", 0.9)
    built, errors = state.validate_and_build(cfg)
    assert errors == {}
    assert built is not None
    assert built.writer_llm.model == "gemini/gemini-2.5-pro"
    assert built.writer_llm.temperature == 0.9


def test_api_key_edit_semantics_and_env_lock(tmp_path: Path) -> None:
    cfg = _make_config(tmp_path, api_key="existing-secret")
    state = ConfigState(resolved_path=tmp_path / "config.toml")
    state.enter_edit(cfg)

    # Blank or None input keeps existing key.
    state.set_api_key_input("   ")
    assert state.resolve_api_key_action() == ("keep", None)
    state.set_api_key_input(None)
    assert state.api_key_input == ""
    assert state.resolve_api_key_action() == ("keep", None)
    state.api_key_input = None  # type: ignore[assignment]
    assert state.resolve_api_key_action() == ("keep", None)
    built, errors = state.validate_and_build(cfg)
    assert errors == {}
    assert built is not None
    assert built.writer_llm.api_key.get_secret_value() == "existing-secret"

    # Mutators enforce mutual exclusion between new input and clear flag.
    state.set_clear_api_key(True)
    assert state.clear_api_key is True
    assert state.api_key_input == ""
    state.set_api_key_input("  new-secret-key  ")
    assert state.clear_api_key is False
    assert state.resolve_api_key_action() == ("set", "new-secret-key")
    built, errors = state.validate_and_build(cfg)
    assert errors == {}
    assert built is not None
    assert built.writer_llm.api_key.get_secret_value() == "new-secret-key"

    # set_clear_api_key(True) clears any drafted api_key_input.
    state.set_clear_api_key(True)
    assert state.api_key_input == ""
    assert state.clear_api_key is True
    assert state.resolve_api_key_action() == ("clear", None)
    built, errors = state.validate_and_build(cfg)
    assert errors == {}
    assert built is not None
    assert built.writer_llm.api_key.get_secret_value() == ""

    # Env-locked API key always resolves to keep.
    locked = ConfigState(
        resolved_path=tmp_path / "config.toml",
        env_overrides={"writer_llm.api_key": "WRITER_LLM__API_KEY"},
    )
    locked.enter_edit(cfg)
    locked.api_key_input = "attempted-override"
    locked.clear_api_key = True
    assert locked.resolve_api_key_action() == ("keep", None)
    built, errors = locked.validate_and_build(cfg)
    assert errors == {}
    assert built is not None
    assert built.writer_llm.api_key.get_secret_value() == "existing-secret"


def test_validate_and_build_valid_and_invalid_field_error_mapping(
    tmp_path: Path,
) -> None:
    cfg = _make_config(tmp_path)
    state = ConfigState(resolved_path=tmp_path / "config.toml")
    state.enter_edit(cfg)

    state.set_field("writer_llm.temperature", 0.8)
    state.set_field("storage.post_get_all_page_size", 25.0)
    state.set_field("drafting.voice_examples_count", 4)
    built, errors = state.validate_and_build(cfg)
    assert errors == {}
    assert state.field_errors == {}
    assert built is not None
    assert built.writer_llm.temperature == 0.8
    assert built.storage.post_get_all_page_size == 25
    assert isinstance(built.storage.post_get_all_page_size, int)
    assert built.drafting.voice_examples_count == 4

    # NiceGUI ui.number boundary values (non-integer float, None, empty string) map to field_errors.
    state.set_field("storage.post_get_all_page_size", 25.5)
    state.set_field("drafting.voice_examples_count", None)
    state.set_field("writer_llm.max_tokens", "")
    built, errors = state.validate_and_build(cfg)
    assert built is None
    assert "storage.post_get_all_page_size" in errors
    assert "drafting.voice_examples_count" in errors
    assert "writer_llm.max_tokens" in errors
    assert state.field_errors == errors

    state.set_field("writer_llm.temperature", 5.0)
    state.set_field("storage.post_get_all_page_size", 0)
    state.set_field("writer_llm.model", "   ")
    built, errors = state.validate_and_build(cfg)
    assert built is None
    assert "writer_llm.temperature" in errors
    assert "storage.post_get_all_page_size" in errors
    assert "writer_llm.model" in errors
    assert state.field_errors == errors


def test_model_options_custom_llm_model_and_status_pill(tmp_path: Path) -> None:
    preset_model = LlmSettings().model
    cfg_ready = _make_config(tmp_path, api_key="secret", model=preset_model)
    cfg_missing_key = _make_config(tmp_path, api_key="", model=preset_model)

    base_llm_options = llm_model_options()
    assert preset_model in base_llm_options
    assert llm_model_options("   ") == base_llm_options
    assert llm_model_options(preset_model) == base_llm_options

    custom_model = "anthropic/claude-sonnet-4-20250514"
    with_custom = llm_model_options(custom_model)
    assert with_custom[custom_model] == f"{custom_model} (Custom)"

    custom_embedding = "org/custom-embedder"
    assert (
        embedding_model_options(custom_embedding)[custom_embedding]
        == f"{custom_embedding} (Custom)"
    )

    state = ConfigState(resolved_path=tmp_path / "config.toml")
    state.enter_edit(cfg_ready)
    state.set_field("writer_llm.model", custom_model)
    built, errors = state.validate_and_build(cfg_ready)
    assert errors == {}
    assert built is not None
    assert built.writer_llm.model == custom_model

    state.set_field("writer_llm.model", None)
    built, errors = state.validate_and_build(cfg_ready)
    assert built is None
    assert "writer_llm.model" in errors

    assert state.status_pill(cfg_ready) == ("Ready", "ready")
    assert state.status_pill(cfg_missing_key) == ("API Key Required", "warning")


def test_apply_config_save_happy_path_persists_and_reloads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config_state_mod, "detect_env_overrides", lambda: {})
    cfg = _make_config(
        tmp_path,
        local_model_path=default_local_model_path(
            "BAAI/bge-large-en-v1.5", base_dir=tmp_path
        ),
    )
    ctx = AppContext(config=cfg)
    toml_path = tmp_path / "config.toml"
    secrets_path = tmp_path / "secrets.toml"
    state = ConfigState(resolved_path=toml_path, secrets_path=secrets_path)
    state.enter_edit(cfg)
    state.set_field("writer_llm.temperature", 0.9)
    state.set_api_key_input("new-secret-key")

    result = apply_config_save(ctx, state)

    assert result.ok is True
    assert result.tone == "positive"
    assert state.mode == "view"
    assert ctx.config.writer_llm.temperature == 0.9
    assert ctx.config.writer_llm.api_key.get_secret_value() == "new-secret-key"

    saved_cfg = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    saved_secrets = tomllib.loads(secrets_path.read_text(encoding="utf-8"))
    assert saved_cfg["writer_llm"]["temperature"] == 0.9
    assert "api_key" not in saved_cfg["writer_llm"]
    assert saved_secrets["writer_llm"]["api_key"] == "new-secret-key"


def test_apply_config_save_busy_guard_blocks_before_disk_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config_state_mod, "detect_env_overrides", lambda: {})
    cfg = _make_config(
        tmp_path,
        local_model_path=default_local_model_path(
            "BAAI/bge-large-en-v1.5", base_dir=tmp_path
        ),
    )
    ctx = AppContext(config=cfg)
    toml_path = tmp_path / "config.toml"
    secrets_path = tmp_path / "secrets.toml"
    state = ConfigState(resolved_path=toml_path, secrets_path=secrets_path)
    state.enter_edit(cfg)
    state.set_field("writer_llm.temperature", 1.1)

    with ctx.track_task():
        result = apply_config_save(ctx, state)

    assert result.ok is False
    assert result.tone == "warning"
    assert state.mode == "edit"
    assert not toml_path.exists()
    assert not secrets_path.exists()
    assert ctx.config.writer_llm.temperature == 0.5


def test_apply_config_save_ensure_app_dirs_failure_preserves_disk_and_edit_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config_state_mod, "detect_env_overrides", lambda: {})
    cfg = _make_config(
        tmp_path,
        local_model_path=default_local_model_path(
            "BAAI/bge-large-en-v1.5", base_dir=tmp_path
        ),
    )
    ctx = AppContext(config=cfg)
    toml_path = tmp_path / "config.toml"
    secrets_path = tmp_path / "secrets.toml"
    state = ConfigState(resolved_path=toml_path, secrets_path=secrets_path)
    state.enter_edit(cfg)
    state.set_field("writer_llm.temperature", 1.1)

    def _boom(_config: AppConfig) -> None:
        raise OSError("read-only filesystem")

    monkeypatch.setattr(config_state_mod, "ensure_app_dirs", _boom)

    result = apply_config_save(ctx, state)

    assert result.ok is False
    assert result.tone == "negative"
    assert "read-only filesystem" in result.message
    assert state.mode == "edit"
    assert not toml_path.exists()
    assert not secrets_path.exists()
    assert ctx.config.writer_llm.temperature == 0.5


def test_apply_config_save_invalid_form_blocks_save(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(config_state_mod, "detect_env_overrides", lambda: {})
    cfg = _make_config(
        tmp_path,
        local_model_path=default_local_model_path(
            "BAAI/bge-large-en-v1.5", base_dir=tmp_path
        ),
    )
    ctx = AppContext(config=cfg)
    toml_path = tmp_path / "config.toml"
    secrets_path = tmp_path / "secrets.toml"
    state = ConfigState(resolved_path=toml_path, secrets_path=secrets_path)
    state.enter_edit(cfg)
    state.set_field("writer_llm.temperature", 9.0)

    result = apply_config_save(ctx, state)

    assert result.ok is False
    assert result.tone == "negative"
    assert state.mode == "edit"
    assert "writer_llm.temperature" in state.field_errors
    assert not toml_path.exists()
    assert not secrets_path.exists()
    assert ctx.config.writer_llm.temperature == 0.5
