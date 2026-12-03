"""Pure NiceGUI-free view/edit state machine for application configuration.

Responsibilities:
- Edit buffer isolation: snapshots active settings into ``form_values`` so in-progress
  edits can be validated or discarded without mutating the live ``AppConfig``.
- 12-factor env-lock enforcement: ignores UI mutations for fields overridden by
  environment variables so runtime env precedence is never silently clobbered.
- 3-state secret editing: tracks API key changes as ``keep``, ``set``, or ``clear``
  without ever populating secret material into form inputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import SecretStr, ValidationError

from linkedin_idea_to_post.app_context import AppContext, ContextBusyError
from linkedin_idea_to_post.config import (
    EMBEDDING_MODEL_PRESETS,
    AppConfig,
    detect_env_overrides,
    ensure_app_dirs,
    resolve_secrets_path,
)
from linkedin_idea_to_post.config_store import ApiKeyAction, save_config

_SECRET_HINTS = ("key", "secret", "token", "password")
_API_KEY_FIELD = "writer_llm.api_key"
_EMBEDDING_MODEL_FIELD = "embedding.model_name"
_EMBEDDING_LOCAL_PATH_FIELD = "embedding.local_model_path"
# Excluded from the generic form buffer: api_key uses 3-state secret controls and
# local_model_path is read-only in the GUI (derived automatically on model switch).
_NON_FORM_FIELDS = frozenset({_API_KEY_FIELD, _EMBEDDING_LOCAL_PATH_FIELD})

LLM_MODEL_PRESETS: tuple[tuple[str, str], ...] = (
    ("gemini/gemini-3.5-flash-lite", "Gemini 3.5 Flash Lite (Default)"),
    ("gemini/gemini-2.5-flash", "Gemini 2.5 Flash"),
    ("gemini/gemini-2.5-flash-lite", "Gemini 2.5 Flash Lite"),
    ("gemini/gemini-2.5-pro", "Gemini 2.5 Pro"),
)

DEVICE_OPTIONS: dict[str, str] = {
    "auto": "Auto (CUDA -> MPS -> CPU)",
    "mps": "Apple Silicon (MPS)",
    "cuda": "NVIDIA GPU (CUDA)",
    "cpu": "CPU",
}


def llm_model_options(current_model: str | None = None) -> dict[str, str]:
    """Return preset LLM model options, preserving an unlisted active model."""
    options = dict(LLM_MODEL_PRESETS)
    cleaned = (current_model or "").strip()
    if cleaned and cleaned not in options:
        options[cleaned] = f"{cleaned} (Custom)"
    return options


def embedding_model_options(current_model: str | None = None) -> dict[str, str]:
    """Return preset embedding model options, preserving an unlisted active model."""
    options = {
        preset.model_name: f"{preset.label} ({preset.size_hint})"
        for preset in EMBEDDING_MODEL_PRESETS
    }
    cleaned = (current_model or "").strip()
    if cleaned and cleaned not in options:
        options[cleaned] = f"{cleaned} (Custom)"
    return options


def format_config_value(key: str, value: Any, *, reveal_secrets: bool) -> str:
    # config.model_dump() keeps SecretStr instances intact; unwrap before formatting.
    has_secret_getter = hasattr(value, "get_secret_value")
    raw = value.get_secret_value() if has_secret_getter else value
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return "—"
    is_secret = has_secret_getter or any(hint in key.lower() for hint in _SECRET_HINTS)
    if is_secret and not reveal_secrets:
        return "••••••••"
    if isinstance(raw, (list, tuple, set)):
        return ", ".join(str(x) for x in raw)
    return str(raw)


def _flatten_config(config: AppConfig) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for section_name, section_data in config.model_dump().items():
        if not isinstance(section_data, dict):
            continue
        for field_name, raw_value in section_data.items():
            field_key = f"{section_name}.{field_name}"
            if field_key in _NON_FORM_FIELDS:
                continue
            values[field_key] = (
                str(raw_value) if isinstance(raw_value, Path) else raw_value
            )
    return values


def _map_validation_errors(exc: ValidationError) -> dict[str, str]:
    errors: dict[str, str] = {}
    for err in exc.errors():
        loc = err.get("loc", ())
        key = ".".join(str(part) for part in loc) if loc else "__all__"
        if key in errors:
            continue
        msg = str(err.get("msg", "Invalid value"))
        errors[key] = msg.removeprefix("Value error, ")
    return errors


@dataclass
class ConfigState:
    """Pure view/edit state machine and validation for application configuration."""

    resolved_path: Path
    secrets_path: Path = field(default_factory=resolve_secrets_path)
    reveal_secrets: bool = False
    mode: Literal["view", "edit"] = "view"
    env_overrides: dict[str, str] = field(default_factory=dict)
    form_values: dict[str, Any] = field(default_factory=dict)
    api_key_input: str = ""
    clear_api_key: bool = False
    field_errors: dict[str, str] = field(default_factory=dict)

    def toggle_secrets(self) -> bool:
        self.reveal_secrets = not self.reveal_secrets
        return self.reveal_secrets

    @staticmethod
    def config_sections(config: AppConfig) -> dict[str, Any]:
        return config.model_dump()

    @staticmethod
    def status_pill(config: AppConfig) -> tuple[str, Literal["ready", "warning"]]:
        if config.has_api_key:
            return ("Ready", "ready")
        return ("API Key Required", "warning")

    def is_env_locked(self, field_key: str) -> bool:
        return field_key in self.env_overrides

    def env_badge_text(self, field_key: str) -> str | None:
        env_var = self.env_overrides.get(field_key)
        return f"Set via {env_var}" if env_var else None

    def sync_env_overrides(self, env_overrides: dict[str, str]) -> None:
        self.env_overrides = dict(env_overrides)

    def enter_edit(self, config: AppConfig) -> None:
        """Snapshot ``config`` into an isolated edit buffer (idempotent while editing)."""
        # Idempotent guard: re-renders or repeated clicks must not wipe unsaved edits.
        if self.mode == "edit":
            return
        self.form_values = _flatten_config(config)
        # Never pre-fill secrets into password inputs; blank means "keep existing".
        self.api_key_input = ""
        self.clear_api_key = False
        self.field_errors = {}
        self.mode = "edit"

    def cancel_edit(self) -> None:
        self.mode = "view"
        self.form_values = {}
        self.api_key_input = ""
        self.clear_api_key = False
        self.field_errors = {}

    def set_field(self, field_key: str, value: Any) -> None:
        # Ignore edits to env-locked fields so runtime env overrides stay authoritative.
        if self.is_env_locked(field_key):
            return
        self.form_values[field_key] = value
        self.field_errors.pop(field_key, None)

    def set_api_key_input(self, value: str | None) -> None:
        if self.is_env_locked(_API_KEY_FIELD):
            return
        self.api_key_input = "" if value is None else value
        if self.api_key_input.strip():
            self.clear_api_key = False

    def set_clear_api_key(self, clear: bool) -> None:
        if self.is_env_locked(_API_KEY_FIELD):
            return
        self.clear_api_key = bool(clear)
        if self.clear_api_key:
            self.api_key_input = ""

    def embedding_model_changed(self, active_config: AppConfig) -> bool:
        if self.is_env_locked(_EMBEDDING_MODEL_FIELD):
            return False
        current = self.form_values.get(_EMBEDDING_MODEL_FIELD)
        if current is None:
            return False
        cleaned = str(current).strip()
        if not cleaned:
            return False
        return cleaned != active_config.embedding.model_name.strip()

    def resolve_api_key_action(self) -> tuple[ApiKeyAction, str | None]:
        """Resolve the 3-state secret action: ``keep``, ``set``, or ``clear``."""
        if self.is_env_locked(_API_KEY_FIELD):
            return ("keep", None)
        if self.clear_api_key:
            return ("clear", None)
        cleaned = (self.api_key_input or "").strip()
        if cleaned:
            return ("set", cleaned)
        # Empty input intentionally means "keep" because existing secrets are never pre-filled.
        return ("keep", None)

    def validate_and_build(
        self, active_config: AppConfig
    ) -> tuple[AppConfig | None, dict[str, str]]:
        """Merge editable form fields onto ``active_config`` and validate via Pydantic."""
        payload: dict[str, Any] = active_config.model_dump()
        for section_name, section_data in payload.items():
            if not isinstance(section_data, dict):
                continue
            for field_name in list(section_data):
                field_key = f"{section_name}.{field_name}"
                # Skip non-form and env-locked fields so active/env values pass through intact.
                if field_key in _NON_FORM_FIELDS or self.is_env_locked(field_key):
                    continue
                if field_key in self.form_values:
                    section_data[field_name] = self.form_values[field_key]

        if self.embedding_model_changed(active_config) and not self.is_env_locked(
            _EMBEDDING_LOCAL_PATH_FIELD
        ):
            # Drop the stale cache path so EmbeddingSettings derives the folder for the new model,
            # while leaving custom paths untouched when model_name is unchanged or env-locked.
            payload["embedding"].pop("local_model_path", None)

        action, new_key = self.resolve_api_key_action()
        if action == "set" and new_key is not None:
            payload["writer_llm"]["api_key"] = SecretStr(new_key)
        elif action == "clear":
            payload["writer_llm"]["api_key"] = SecretStr("")

        try:
            # Use model_validate instead of AppConfig() to validate the merged in-memory
            # payload directly without triggering pydantic-settings disk/env source reads.
            built = AppConfig.model_validate(payload)
        except ValidationError as exc:
            errors = _map_validation_errors(exc)
            self.field_errors = errors
            return (None, dict(errors))

        self.field_errors = {}
        return (built, {})


NotificationTone = Literal["positive", "warning", "negative"]

_BUSY_WARNING = (
    "A background task is running. Wait for it to finish before applying "
    "configuration changes."
)
_SAVED_BUT_BUSY_WARNING = (
    "Settings were saved to disk, but a background task started before "
    "they could be applied. Retry Save once the task completes."
)


@dataclass(frozen=True)
class SaveResult:
    """Outcome of validating, persisting, and applying a configuration edit."""

    ok: bool
    message: str
    tone: NotificationTone


def apply_config_save(ctx: AppContext, state: ConfigState) -> SaveResult:
    """Validate, persist, and hot-reload edited configuration without NiceGUI coupling."""
    if ctx.is_busy:
        return SaveResult(ok=False, message=_BUSY_WARNING, tone="warning")

    # Re-scan env overrides right before validation so vars set mid-edit remain locked.
    state.sync_env_overrides(detect_env_overrides())
    built, _errors = state.validate_and_build(ctx.config)
    if built is None:
        return SaveResult(
            ok=False,
            message="Please fix the highlighted configuration errors.",
            tone="negative",
        )

    # Verify/create target directories before writing config or secrets on disk so an
    # unwritable path fails cleanly without leaving broken settings persisted.
    try:
        ensure_app_dirs(built)
    except OSError as exc:
        return SaveResult(
            ok=False,
            message=f"Failed to prepare configuration directories: {exc}",
            tone="negative",
        )

    action, new_key = state.resolve_api_key_action()
    try:
        save_config(
            built,
            state.resolved_path,
            state.secrets_path,
            api_key_action=action,
            new_api_key=new_key,
        )
    except (OSError, ValueError) as exc:
        return SaveResult(
            ok=False,
            message=f"Failed to save configuration: {exc}",
            tone="negative",
        )

    try:
        ctx.reload_config(built)
    except ContextBusyError:
        return SaveResult(ok=False, message=_SAVED_BUT_BUSY_WARNING, tone="warning")
    except Exception as exc:
        return SaveResult(
            ok=False,
            message=f"Failed to apply configuration: {exc}",
            tone="negative",
        )

    state.cancel_edit()
    return SaveResult(
        ok=True,
        message="Configuration saved and applied.",
        tone="positive",
    )
