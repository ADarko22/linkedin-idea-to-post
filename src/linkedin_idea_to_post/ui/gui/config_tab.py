"""NiceGUI Configuration tab with single-column View <-> Edit flow.

View mode renders active settings across AI Writer, Drafting, and a collapsed
Advanced Settings drawer; Edit mode binds controls to an isolated ``ConfigState``
buffer. Env-overridden fields show lock badges and stay read-only, while ``AppContext``
config-change events keep View mode reactively synchronized across tabs.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Literal

from nicegui import ui

from linkedin_idea_to_post.app_context import AppContext
from linkedin_idea_to_post.config import (
    EMBEDDING_MODEL_PRESETS,
    AppConfig,
    detect_env_overrides,
    resolve_config_path,
    resolve_secrets_path,
)
from linkedin_idea_to_post.ui.gui import layout, primitives
from linkedin_idea_to_post.ui.gui.config_state import (
    DEVICE_OPTIONS,
    ConfigState,
    apply_config_save,
    embedding_model_options,
    format_config_value,
    llm_model_options,
)
from linkedin_idea_to_post.ui.gui.styles import LayoutClass, Props, ThemeColor

_EMBEDDING_PRESETS = {p.model_name: p for p in EMBEDDING_MODEL_PRESETS}
_ADVANCED_PREFIXES = ("embedding.", "storage.")
_MONO_FIELDS = frozenset(
    {"writer_llm.api_key", "embedding.local_model_path", "storage.db_path"}
)
_EMBEDDING_CHANGE_WARNING = (
    "Changing the embedding model can change vector dimensions. Existing post "
    "embeddings will need to be regenerated or re-imported for semantic search."
)
_EMBEDDING_CACHE_NOTE = (
    "Local model cache folder updates automatically when you switch models."
)
_CUSTOM_EMBEDDING_DESC = (
    "Custom embedding model ID configured outside built-in presets."
)
_LLM_MODEL_HINT = "Pick a preset or type a model ID and press Enter."

_PRIMARY_VIEW_SECTIONS: dict[str, tuple[tuple[str, str], ...]] = {
    "AI Writer": (
        ("Model", "writer_llm.model"),
        ("API Key", "writer_llm.api_key"),
        ("Temperature", "writer_llm.temperature"),
        ("Max Tokens", "writer_llm.max_tokens"),
    ),
    "Drafting": (
        ("Voice Examples", "drafting.voice_examples_count"),
        ("Knowledge Examples", "drafting.knowledge_examples_count"),
        ("Draft History Limit", "drafting.draft_history_limit"),
    ),
}
_ADVANCED_VIEW_SECTIONS: dict[str, tuple[tuple[str, str], ...]] = {
    "Embedding": (
        ("Model", "embedding.model_name"),
        ("Local Cache Path", "embedding.local_model_path"),
        ("Device", "embedding.device"),
    ),
    "Storage": (
        ("Database Path", "storage.db_path"),
        ("Posts Page Size", "storage.post_get_all_page_size"),
    ),
}
# Numeric field specs: (field_key, label, min, max, step); bounds mirror config.py.
_WRITER_NUM_FIELDS = (
    ("writer_llm.temperature", "Temperature", 0.0, 2.0, 0.1),
    ("writer_llm.max_tokens", "Max Tokens", 128, 65536, 256),
)
_DRAFTING_NUM_FIELDS = (
    ("drafting.voice_examples_count", "Voice Examples", 0, 10, 1),
    ("drafting.knowledge_examples_count", "Knowledge Examples", 0, 20, 1),
    ("drafting.draft_history_limit", "Draft History Limit", 1, 10, 1),
)


def _embedding_description(model_name: str) -> str:
    preset = _EMBEDDING_PRESETS.get(model_name.strip())
    return (
        f"{preset.description} ({preset.size_hint})"
        if preset
        else _CUSTOM_EMBEDDING_DESC
    )


def _display_value(cfg: AppConfig, state: ConfigState, field_key: str) -> str:
    section_name, field_name = field_key.split(".", 1)
    raw = getattr(getattr(cfg, section_name), field_name)
    if field_key == "writer_llm.api_key":
        return format_config_value("api_key", raw, reveal_secrets=state.reveal_secrets)
    if field_key == "embedding.model_name":
        preset = _EMBEDDING_PRESETS.get(str(raw).strip())
        return f"{preset.label} — {preset.model_name}" if preset else (str(raw) or "—")
    if field_key == "embedding.device":
        return DEVICE_OPTIONS.get(str(raw), str(raw))
    return str(raw)


def _render_env_badge(state: ConfigState, field_key: str) -> None:
    if badge_text := state.env_badge_text(field_key):
        ui.label(badge_text).classes(LayoutClass.ENV_LOCK_BADGE)


def _render_kv_rows(
    cfg: AppConfig, state: ConfigState, rows: tuple[tuple[str, str], ...]
) -> None:
    for label, field_key in rows:
        with ui.row().classes(LayoutClass.KV_ROW):
            with primitives.row(full_width=False, gap="xs", wrap=True):
                ui.label(label).classes(LayoutClass.KV_KEY)
                _render_env_badge(state, field_key)
            val_cls = (
                LayoutClass.KV_VAL_MONO
                if field_key in _MONO_FIELDS
                else LayoutClass.KV_VAL
            )
            ui.label(_display_value(cfg, state, field_key)).classes(val_cls)


@contextmanager
def _field_block(state: ConfigState, field_key: str) -> Iterator[bool]:
    """Wrap an edit control with its env-lock badge above and validation error below."""
    with primitives.column(gap="xs"):
        _render_env_badge(state, field_key)
        yield state.is_env_locked(field_key)
        if error_text := state.field_errors.get(field_key):
            ui.label(error_text).classes(LayoutClass.FIELD_ERROR)


def _render_number_field(
    state: ConfigState,
    field_key: str,
    label: str,
    min_val: float | int,
    max_val: float | int,
    step: float | int,
) -> None:
    raw = state.form_values.get(field_key)
    val = raw if isinstance(raw, (int, float)) else None
    with _field_block(state, field_key) as locked:
        inp = primitives.number_input(
            label,
            value=val,
            min_val=min_val,
            max_val=max_val,
            step=step,
            width="full",
            disabled=locked,
        )
        inp.on_value_change(lambda e, k=field_key: state.set_field(k, e.value))


def _render_text_field(
    state: ConfigState, field_key: str, label: str, *, fallback: str = ""
) -> None:
    val = str(state.form_values.get(field_key, fallback))
    with _field_block(state, field_key) as locked:
        inp = primitives.text_input(label, value=val, clearable=False, disabled=locked)
        inp.on_value_change(lambda e, k=field_key: state.set_field(k, e.value or ""))


def _render_select_field(
    state: ConfigState,
    field_key: str,
    label: str,
    options: list[str] | dict[str, str],
    *,
    fallback: Any = None,
    with_input: bool = False,
    new_value_mode: Literal["add", "add-unique", "toggle"] | None = None,
    hint: str | None = None,
) -> None:
    current = state.form_values.get(field_key, fallback)
    with _field_block(state, field_key) as locked:
        sel = primitives.select_input(
            options,
            label=label,
            value=current if current in options else None,
            with_input=with_input,
            new_value_mode=new_value_mode,
            width="full",
            disabled=locked,
        )
        sel.on_value_change(lambda e, k=field_key: state.set_field(k, e.value))
        if hint:
            primitives.text(hint, tone="muted")


def _render_view_mode(ctx: AppContext, state: ConfigState) -> None:
    for title, rows in _PRIMARY_VIEW_SECTIONS.items():
        with layout.panel_card(size="md"):
            ui.label(title).classes(LayoutClass.KV_TITLE)
            _render_kv_rows(ctx.config, state, rows)

    with (
        ui.expansion("Advanced Settings", icon="tune", value=False)
        .classes(LayoutClass.CONFIG_EXPANSION)
        .props(Props.DENSE),
        primitives.column(gap="md"),
    ):
        for idx, (title, rows) in enumerate(_ADVANCED_VIEW_SECTIONS.items()):
            if idx:
                primitives.separator()
            with primitives.column(gap="xs"):
                ui.label(title).classes(LayoutClass.KV_TITLE)
                _render_kv_rows(ctx.config, state, rows)


def _render_edit_api_key(ctx: AppContext, state: ConfigState) -> None:
    # Never pre-fill existing secret material into password inputs; empty input means
    # "keep", while typing a key and toggling "Clear saved API key" stay mutually exclusive.
    placeholder = (
        "Leave blank to keep existing key"
        if ctx.config.has_api_key
        else "Enter API key..."
    )
    with _field_block(state, "writer_llm.api_key") as locked:
        api_input = primitives.text_input(
            "API Key",
            value=state.api_key_input,
            placeholder=placeholder,
            clearable=not locked,
            password=True,
            password_toggle_button=True,
            disabled=locked,
        )
        clear_cb = (
            primitives.checkbox("Clear saved API key", value=state.clear_api_key)
            if ctx.config.has_api_key and not locked
            else None
        )

        def _on_key_change(ev: Any) -> None:
            state.set_api_key_input(ev.value)
            if clear_cb is not None and clear_cb.value != state.clear_api_key:
                clear_cb.value = state.clear_api_key

        def _on_clear_toggle(ev: Any) -> None:
            state.set_clear_api_key(bool(ev.value))
            if api_input.value != state.api_key_input:
                api_input.value = state.api_key_input

        api_input.on_value_change(_on_key_change)
        if clear_cb is not None:
            clear_cb.on_value_change(_on_clear_toggle)


def _render_edit_mode(ctx: AppContext, state: ConfigState) -> None:
    if general_error := state.field_errors.get("__all__"):
        with ui.row().classes(LayoutClass.BANNER_WARNING):
            primitives.icon("error_outline", size="xs", color=ThemeColor.NEGATIVE)
            ui.label(general_error).classes(LayoutClass.BANNER_TEXT)

    with layout.panel_card(size="md"):
        ui.label("AI Writer").classes(LayoutClass.KV_TITLE)
        model_str = str(state.form_values.get("writer_llm.model") or "")
        # Pass list[str] instead of dict: NiceGUI/Quasar's new_value_mode="add-unique"
        # breaks on dict options when users type custom values absent from the mapping.
        model_opts = list(llm_model_options(model_str or None).keys())
        _render_select_field(
            state,
            "writer_llm.model",
            "Model",
            model_opts,
            with_input=True,
            new_value_mode="add-unique",
            hint=_LLM_MODEL_HINT,
        )
        _render_edit_api_key(ctx, state)
        with ui.element("div").classes(LayoutClass.CONFIG_GRID_2):
            for spec in _WRITER_NUM_FIELDS:
                _render_number_field(state, *spec)

    with layout.panel_card(size="md"):
        ui.label("Drafting").classes(LayoutClass.KV_TITLE)
        with ui.element("div").classes(LayoutClass.CONFIG_GRID_3):
            for spec in _DRAFTING_NUM_FIELDS:
                _render_number_field(state, *spec)

    should_open = any(
        k.startswith(_ADVANCED_PREFIXES) for k in state.field_errors
    ) or state.embedding_model_changed(ctx.config)
    with (
        ui.expansion("Advanced Settings", icon="tune", value=should_open)
        .classes(LayoutClass.CONFIG_EXPANSION)
        .props(Props.DENSE),
        primitives.column(gap="md"),
    ):
        with primitives.column(gap="sm"):
            ui.label("Embedding").classes(LayoutClass.KV_TITLE)
            emb_key = "embedding.model_name"
            emb_str = str(
                state.form_values.get(emb_key, ctx.config.embedding.model_name) or ""
            )
            emb_opts = embedding_model_options(emb_str or None)
            with _field_block(state, emb_key) as emb_locked:
                emb_sel = primitives.select_input(
                    emb_opts,
                    label="Embedding Model",
                    value=emb_str if emb_str in emb_opts else None,
                    width="full",
                    disabled=emb_locked,
                )
                desc_label = primitives.text(
                    _embedding_description(emb_str), tone="muted"
                )
                primitives.text(_EMBEDDING_CACHE_NOTE, tone="muted")

            warn_banner = ui.row().classes(LayoutClass.BANNER_WARNING)
            with warn_banner:
                primitives.icon("warning_amber", size="xs")
                ui.label(_EMBEDDING_CHANGE_WARNING).classes(LayoutClass.BANNER_TEXT)
            warn_banner.set_visibility(state.embedding_model_changed(ctx.config))

            def _on_emb_change(ev: Any) -> None:
                selected = str(ev.value) if ev.value is not None else ""
                state.set_field(emb_key, ev.value)
                desc_label.set_text(_embedding_description(selected))
                warn_banner.set_visibility(state.embedding_model_changed(ctx.config))

            emb_sel.on_value_change(_on_emb_change)
            _render_select_field(
                state,
                "embedding.device",
                "Device",
                DEVICE_OPTIONS,
                fallback=ctx.config.embedding.device,
            )

        primitives.separator()
        with primitives.column(gap="sm"):
            ui.label("Storage").classes(LayoutClass.KV_TITLE)
            _render_text_field(
                state,
                "storage.db_path",
                "Database Path",
                fallback=str(ctx.config.storage.db_path),
            )
            _render_number_field(
                state, "storage.post_get_all_page_size", "Posts Page Size", 1, 200, 1
            )


def build_config_tab(
    ctx: AppContext, toml_path: Path | None = None
) -> Callable[[], None]:
    state = ConfigState(
        resolved_path=resolve_config_path(toml_path),
        secrets_path=resolve_secrets_path(),
        env_overrides=detect_env_overrides(),
    )

    with ui.column().classes(LayoutClass.CONFIG_CONTAINER):
        header_card = layout.panel_card(size="sm")
        body_box = primitives.column(scroll=True)

    def render() -> None:
        if header_card.is_deleted or body_box.is_deleted:
            return
        status_text, status_tone = state.status_pill(ctx.config)

        header_card.clear()
        with header_card, primitives.row(justify="between", wrap=True):
            with primitives.column(gap="xs", full_width=False):
                with primitives.row(full_width=False, gap="sm", wrap=True):
                    primitives.heading("Configuration", level=1)
                    primitives.pill(status_text, tone=status_tone)
                with primitives.row(full_width=False, gap="xs", wrap=True):
                    primitives.text(
                        str(state.resolved_path), tone="mono", break_all=True
                    )
                    _render_env_badge(state, "config_path")

            with primitives.row(full_width=False, gap="xs", shrink=True):
                if state.mode == "view":
                    primitives.button(
                        "Hide Secrets" if state.reveal_secrets else "Show Secrets",
                        icon="visibility_off" if state.reveal_secrets else "visibility",
                        variant="flat",
                        hover_label=True,
                        tooltip="Toggle secrets visibility",
                        on_click=on_toggle_secrets,
                    )
                    primitives.button(
                        "Edit",
                        icon="edit",
                        variant="primary",
                        tooltip="Edit configuration",
                        on_click=open_edit_mode,
                    )
                else:
                    primitives.button(
                        "Cancel",
                        icon="close",
                        variant="outline",
                        tooltip="Discard changes",
                        on_click=on_cancel,
                    )
                    primitives.button(
                        "Save",
                        icon="check",
                        variant="primary",
                        tooltip="Save & Apply",
                        on_click=on_save,
                    )

        body_box.clear()
        with body_box:
            if state.mode == "edit":
                _render_edit_mode(ctx, state)
            else:
                _render_view_mode(ctx, state)

    def on_toggle_secrets() -> None:
        state.toggle_secrets()
        render()

    def open_edit_mode() -> None:
        if state.mode == "edit":
            return
        state.sync_env_overrides(detect_env_overrides())
        state.enter_edit(ctx.config)
        render()

    def on_cancel() -> None:
        state.cancel_edit()
        render()

    def on_save() -> None:
        result = apply_config_save(ctx, state)
        # Notify before render(): header_card.clear() deletes the Save button's
        # parent row, which invalidates ui.context.slot for subsequent ui.notify().
        ui.notify(result.message, type=result.tone)
        render()

    def on_config_changed(_cfg: AppConfig, _changed: frozenset[str]) -> None:
        state.sync_env_overrides(detect_env_overrides())
        # Never re-render while editing so external reloads cannot wipe unsaved inputs.
        if state.mode == "view":
            render()

    unsubscribe = ctx.subscribe_config_changed(on_config_changed)
    try:
        # Use on_delete rather than on_disconnect: brief WebSocket reconnects fire
        # on_disconnect and would drop the listener for a still-alive browser tab.
        ui.context.client.on_delete(unsubscribe)
    except RuntimeError:
        # Allow direct construction outside an active NiceGUI client context.
        pass

    render()
    return open_edit_mode
