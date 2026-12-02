from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from linkedin_idea_to_post.config import AppConfig

_SECRET_HINTS = ("key", "secret", "token", "password")


def format_config_value(key: str, value: Any, *, reveal_secrets: bool) -> str:
    # config.model_dump() keeps SecretStr instances intact; unwrap before formatting.
    has_secret_getter = hasattr(value, "get_secret_value")
    raw = value.get_secret_value() if has_secret_getter else value
    if raw is None or raw == "":
        return "—"
    is_secret = has_secret_getter or any(hint in key.lower() for hint in _SECRET_HINTS)
    if is_secret and not reveal_secrets:
        return "••••••••"
    if isinstance(raw, (list, tuple, set)):
        return ", ".join(str(x) for x in raw)
    return str(raw)


@dataclass
class ConfigState:
    """Pure view state for configuration display and secret visibility."""

    resolved_path: Path
    reveal_secrets: bool = False

    def toggle_secrets(self) -> bool:
        self.reveal_secrets = not self.reveal_secrets
        return self.reveal_secrets

    @staticmethod
    def config_sections(config: AppConfig) -> dict[str, Any]:
        return config.model_dump()
