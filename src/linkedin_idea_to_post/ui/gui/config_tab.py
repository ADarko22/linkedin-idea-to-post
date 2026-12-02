from __future__ import annotations

from pathlib import Path

from nicegui import ui

from linkedin_idea_to_post.app_context import AppContext
from linkedin_idea_to_post.config import (
    load_config_from_toml_text,
    resolve_config_path,
)
from linkedin_idea_to_post.ui.gui import layout, primitives
from linkedin_idea_to_post.ui.gui.config_state import (
    ConfigState,
    format_config_value,
)


def _render_sections(
    sections_box: ui.column, ctx: AppContext, state: ConfigState
) -> None:
    sections_box.clear()
    with sections_box:
        for section_name, section_val in state.config_sections(ctx.config).items():
            name = str(section_name)
            if isinstance(section_val, dict):
                entries: list[tuple[str, str]] | str = [
                    (
                        str(k),
                        format_config_value(
                            str(k), v, reveal_secrets=state.reveal_secrets
                        ),
                    )
                    for k, v in section_val.items()
                ]
            else:
                entries = format_config_value(
                    name, section_val, reveal_secrets=state.reveal_secrets
                )
            layout.key_value_card(name, entries)


def build_config_tab(ctx: AppContext, toml_path: Path | None = None) -> None:
    state = ConfigState(resolved_path=resolve_config_path(toml_path))
    initial_toml = (
        state.resolved_path.read_text(encoding="utf-8")
        if state.resolved_path.is_file()
        else ""
    )

    with layout.page_container():
        with (
            layout.panel_card(size="sm"),
            primitives.row(justify="between", wrap=True),
        ):
            with primitives.row(full_width=False, gap="md", wrap=True):
                primitives.heading("Configuration", level=1)
                primitives.text(str(state.resolved_path), tone="mono", break_all=True)
            with primitives.row(full_width=False, gap="xs", shrink=True):
                reveal_btn = primitives.button(
                    "Show Secrets",
                    icon="visibility",
                    variant="flat",
                    hover_label=True,
                    tooltip="Toggle secrets visibility",
                )
                validate_btn = primitives.button(
                    "Validate",
                    icon="fact_check",
                    variant="outline",
                    hover_label=True,
                    tooltip="Validate TOML",
                )
                save_btn = primitives.button(
                    "Save",
                    icon="check",
                    variant="primary",
                    tooltip="Save & Apply",
                )

        with layout.split_workspace(ratio="equal"):
            with layout.titled_card_panel("Active Settings"):
                sections_box = primitives.column(scroll=True)
            with layout.titled_card_panel("TOML Editor"):
                toml_editor = primitives.textarea(value=initial_toml, toml=True)

    def on_toggle_secrets() -> None:
        revealed = state.toggle_secrets()
        reveal_btn.set_text("Hide Secrets" if revealed else "Show Secrets")
        primitives.set_button_icon(
            reveal_btn, "visibility_off" if revealed else "visibility"
        )
        _render_sections(sections_box, ctx, state)

    def on_validate() -> None:
        try:
            load_config_from_toml_text(toml_editor.value or "")
            ui.notify("TOML and AppConfig schema are valid.", type="positive")
        except Exception as exc:
            ui.notify(f"Invalid configuration: {exc}", type="negative")

    def on_save() -> None:
        raw_text = toml_editor.value or ""
        try:
            new_cfg = load_config_from_toml_text(raw_text)
        except Exception as exc:
            ui.notify(f"Invalid configuration: {exc}", type="negative")
            return

        try:
            state.resolved_path.parent.mkdir(parents=True, exist_ok=True)
            state.resolved_path.write_text(raw_text, encoding="utf-8")
            ctx.reload_config(new_cfg)
        except Exception as exc:
            ui.notify(f"Failed to save or apply configuration: {exc}", type="negative")
            return

        _render_sections(sections_box, ctx, state)
        ui.notify("Saved configuration and applied to active session.", type="positive")

    reveal_btn.on_click(on_toggle_secrets)
    validate_btn.on_click(on_validate)
    save_btn.on_click(on_save)

    _render_sections(sections_box, ctx, state)
