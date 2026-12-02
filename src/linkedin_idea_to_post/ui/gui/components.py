from __future__ import annotations

import inspect
from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC
from typing import Any, Literal

from nicegui import ui

from linkedin_idea_to_post.app_context import AppContext
from linkedin_idea_to_post.domain.insights import TopicCluster
from linkedin_idea_to_post.domain.post import Post, PostOrigin, PostStatus
from linkedin_idea_to_post.domain.query import (
    MatchMode,
    MultiValueFilter,
    PostSortField,
    SortDirection,
)
from linkedin_idea_to_post.domain.storage import HashtagQuery
from linkedin_idea_to_post.ui.gui import layout, primitives
from linkedin_idea_to_post.ui.gui.hashtag_picker_state import (
    HashtagFetchRequest,
    HashtagPickerState,
)
from linkedin_idea_to_post.ui.gui.helpers import (
    PostFilterValues,
    apply_post_body_edit,
    apply_unicode_style_to_selection,
    format_hashtags,
    format_word_count,
    post_short_preview,
    run_blocking,
)


def format_created_at(post: Post) -> str:
    return post.created_at.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


def format_short_date(post: Post) -> str:
    return post.created_at.astimezone(UTC).strftime("%Y-%m-%d")


def status_badge_color(status: PostStatus) -> str:
    return "positive" if status == PostStatus.PUBLISHED else "warning"


def format_post_badge(origin: PostOrigin, status: PostStatus) -> str:
    return f"{origin.value} · {status.value}"


def post_pill(post: Post) -> ui.label:
    tone: primitives.PillTone = (
        "published" if post.status == PostStatus.PUBLISHED else "draft"
    )
    origin_short = "HUMAN" if post.origin == PostOrigin.HUMAN else "AI"
    status_short = "PUB" if post.status == PostStatus.PUBLISHED else "DRAFT"
    return primitives.pill(f"{origin_short} · {status_short}", tone=tone)


def post_summary_card(post: Post, on_select: Callable[[Post], Any]) -> ui.card:
    card = layout.panel_card(size="interactive").on(
        "click", lambda _, p=post: on_select(p)
    )
    with card, primitives.row(justify="between", no_wrap=True, gap="md"):
        primitives.text(post_short_preview(post), tone="preview", grow=True)
        with primitives.row(full_width=False, shrink=True, gap="sm", no_wrap=True):
            with primitives.post_cell("words"):
                primitives.pill(format_word_count(post), tone="words")
            with primitives.post_cell("date"):
                primitives.text(format_short_date(post), tone="date", shrink=True)
            with primitives.post_cell("status"):
                post_pill(post)
    return card


def context_post_card(
    post: Post,
    *,
    selected: bool = False,
    on_toggle: Callable[[bool, ui.checkbox], Any] | None = None,
    on_preview: Callable[[Post], Any],
    badge_text: str | None = None,
    accent: Literal["manual", "suggested"] | None = None,
    trailing_controls: Callable[[], Any] | None = None,
) -> tuple[ui.card, ui.checkbox]:
    card = layout.panel_card(size="compact", accent=accent)
    with card, primitives.row(justify="between", no_wrap=True, gap="sm"):
        cb = primitives.checkbox(value=selected, compact=True)
        if on_toggle is not None:
            cb.on_value_change(lambda e, box=cb: on_toggle(bool(e.value), box))

        preview = primitives.text(
            post_short_preview(post),
            tone="preview",
            grow=True,
            clickable=True,
        )
        preview.on("click", lambda _, p=post: on_preview(p))

        with primitives.row(full_width=False, shrink=True, gap="xs", no_wrap=True):
            primitives.text(format_word_count(post), tone="mono", shrink=True)
            if badge_text:
                primitives.pill(badge_text)
            if trailing_controls is not None:
                trailing_controls()

    return card, cb


def expandable_post_card(
    post: Post,
    *,
    selected: bool = False,
    on_toggle: Callable[[bool, ui.checkbox], Any] | None = None,
    badge_text: str | None = None,
    accent: Literal["manual", "suggested"] | None = None,
    trailing_controls: Callable[[], Any] | None = None,
) -> tuple[ui.card, ui.checkbox]:
    card = layout.panel_card(size="compact", accent=accent)
    with card, primitives.row(align="start", no_wrap=True):
        cb = primitives.checkbox(value=selected, compact=True)
        if on_toggle is not None:
            cb.on_value_change(lambda e, box=cb: on_toggle(bool(e.value), box))

        exp = primitives.expansion(grow=True)
        with exp.add_slot("header"), primitives.row(justify="between"):
            preview = primitives.text(
                post_short_preview(post), tone="preview_wrap", grow=True
            )
            preview.bind_visibility_from(
                exp, "value", backward=lambda expanded: not expanded
            )
            with primitives.row(full_width=False, shrink=True, gap="xs", no_wrap=True):
                primitives.text(format_word_count(post), tone="mono", shrink=True)
                if badge_text:
                    primitives.pill(badge_text)

        if trailing_controls is not None:
            trailing_controls()

        with exp, primitives.column(gap="xs"):
            ui.separator()
            tags = format_hashtags(post)
            if tags:
                primitives.text(tags, tone="tags")
            primitives.formatted_text(post.body, tone="prose")

    return card, cb


def pagination_bar(
    initial_text: str,
    on_prev: Callable[..., Any],
    on_next: Callable[..., Any],
) -> tuple[ui.label, ui.button, ui.button]:
    with primitives.row(full_width=False, shrink=True, gap="xs", no_wrap=True):
        prev_btn = primitives.icon_button(
            "chevron_left", tooltip="Previous page", on_click=on_prev
        )
        page_label = primitives.text(initial_text, tone="mono", shrink=True)
        next_btn = primitives.icon_button(
            "chevron_right", tooltip="Next page", on_click=on_next
        )
    return page_label, prev_btn, next_btn


async def run_with_disabled[T](
    buttons: Sequence[ui.button], fn: Callable[[], Awaitable[T]]
) -> T:
    for btn in buttons:
        btn.disable()
    try:
        return await fn()
    finally:
        for btn in buttons:
            btn.enable()


_SIZE_MAP: dict[str, layout.ModalSize] = {
    "max-w-2xl": "md",
    "max-w-3xl": "lg",
    "max-w-5xl": "xl",
    "md": "md",
    "lg": "lg",
    "xl": "xl",
}
_HEIGHT_MAP: dict[str, str] = {
    "h-72": "sm",
    "h-80": "md",
    "sm": "sm",
    "md": "md",
    "lg": "lg",
    "xl": "xl",
}


def _find_textarea_js(editor_id: int) -> str:
    return (
        f"const comp = getElement({editor_id}); "
        "const el = comp?.$refs?.qRef?.$refs?.input "
        "|| comp?.$refs?.qRef?.$el?.querySelector('textarea') "
        f"|| document.getElementById('c{editor_id}')?.querySelector('textarea');"
    )


def _utf16_offset(text: str, codepoint_index: int) -> int:
    return len(text[:codepoint_index].encode("utf-16-le")) // 2


def formatting_toolbar(
    editor: ui.textarea,
    *,
    include_copy: bool = True,
) -> ui.row:
    """Compact Unicode Bold/Italic selection toolbar (+ optional Copy) for a textarea."""

    async def _apply_style(style: Literal["bold", "italic"]) -> None:
        selection = await ui.run_javascript(
            "(() => { "
            f"{_find_textarea_js(editor.id)} "
            "if (!el) return [0, 0]; "
            "const val = el.value ?? ''; "
            "const s16 = el.selectionStart ?? 0; "
            "const e16 = el.selectionEnd ?? 0; "
            "return [Array.from(val.slice(0, s16)).length, "
            "Array.from(val.slice(0, e16)).length]; })()"
        )
        if not isinstance(selection, list) or len(selection) != 2:
            return
        start, end = int(selection[0]), int(selection[1])
        current = editor.value or ""
        new_text, new_start, new_end = apply_unicode_style_to_selection(
            current, start, end, style
        )
        if new_start == new_end:
            ui.notify("Select text to format.", type="info")
            return
        editor.set_value(new_text)
        s16 = _utf16_offset(new_text, new_start)
        e16 = _utf16_offset(new_text, new_end)
        await ui.run_javascript(
            "(() => { "
            f"{_find_textarea_js(editor.id)} "
            "if (el) { requestAnimationFrame(() => { "
            f"el.focus(); el.setSelectionRange({s16}, {e16}); }}); }} }})()"
        )

    def _copy_editor() -> None:
        text = editor.value or ""
        if not text.strip():
            ui.notify("Nothing to copy.", type="warning")
            return
        ui.clipboard.write(text)
        ui.notify("Copied to clipboard.", type="positive")

    with primitives.row(full_width=False, gap="xs", shrink=True) as toolbar:
        primitives.icon_button(
            "format_bold",
            tooltip="Bold (Unicode)",
            on_click=lambda: _apply_style("bold"),
        )
        primitives.icon_button(
            "format_italic",
            tooltip="Italic (Unicode)",
            on_click=lambda: _apply_style("italic"),
        )
        if include_copy:
            primitives.icon_button(
                "content_copy",
                tooltip="Copy to clipboard",
                on_click=_copy_editor,
            )
    return toolbar


class PostReaderModal:
    """Reusable modal dialog for inspecting (and optionally editing) a Post."""

    def __init__(
        self,
        *,
        title: str | None = None,
        size: layout.ModalSize = "lg",
        width_classes: str | None = None,
        blur: str = "blur(2px)",
        body_height: str = "md",
        editable: bool = False,
        on_save: Callable[[str], Awaitable[None]] | None = None,
    ) -> None:
        resolved_size = _SIZE_MAP.get(width_classes or size, "lg")
        resolved_height = _HEIGHT_MAP.get(body_height, "md")
        self._current_post: Post | None = None

        def _copy_post() -> None:
            if self._current_post is None or not self._current_post.body.strip():
                ui.notify("Nothing to copy.", type="warning")
                return
            ui.clipboard.write(self._current_post.body)
            ui.notify("Copied to clipboard.", type="positive")

        with layout.modal_dialog(resolved_size, blur=blur) as (dialog, _):
            self.dialog = dialog
            self._has_custom_title = title is not None
            if title is not None:
                with primitives.row(justify="between"):
                    with primitives.row(full_width=False, gap="sm", align="baseline"):
                        primitives.heading(title, level=1)
                        self._meta = primitives.text("", tone="mono")
                    with primitives.row(full_width=False, gap="xs", shrink=True):
                        primitives.icon_button(
                            "content_copy",
                            tooltip="Copy to clipboard",
                            on_click=_copy_post,
                        )
                        primitives.icon_button("close", on_click=dialog.close)
                self._badge = None
            else:
                with primitives.row(justify="between", wrap=True):
                    with primitives.row(full_width=False):
                        self._meta = primitives.text("", tone="mono")
                        self._badge = primitives.badge("")
                    with primitives.row(full_width=False, gap="xs", shrink=True):
                        primitives.icon_button(
                            "content_copy",
                            tooltip="Copy to clipboard",
                            on_click=_copy_post,
                        )
                        primitives.icon_button("close", on_click=dialog.close)

            self._tags = primitives.text("", tone="tags")
            self._body_scroll = primitives.scroll_box(height=resolved_height)
            with self._body_scroll:
                self._body = primitives.formatted_text("", tone="prose")

            self._edit_box: ui.column | None = None
            self._editor: ui.textarea | None = None
            if editable:
                edit_box = primitives.column()
                edit_box.set_visibility(False)
                with edit_box:
                    editor = primitives.textarea(
                        label="Edit post body",
                        height=resolved_height,
                    )
                    with primitives.row(justify="between"):
                        formatting_toolbar(editor, include_copy=False)
                        with primitives.row(full_width=False, gap="sm", shrink=True):
                            cancel_btn = primitives.button(
                                "Cancel",
                                variant="flat",
                                on_click=lambda: self.set_edit_mode(False),
                            )

                            async def _handle_save() -> None:
                                if on_save is not None:
                                    await run_with_disabled(
                                        [save_btn, cancel_btn],
                                        lambda: on_save(editor.value or ""),
                                    )

                            save_btn = primitives.button(
                                "Save Changes",
                                icon="save",
                                variant="primary",
                                on_click=_handle_save,
                            )
                self._edit_box = edit_box
                self._editor = editor

            self.footer = primitives.row(justify="end")

    def set_edit_mode(self, editing: bool, post: Post | None = None) -> None:
        if self._edit_box is not None:
            self._edit_box.set_visibility(editing)
        self._body_scroll.set_visibility(not editing)
        self.footer.set_visibility(not editing)
        if editing and post is not None and self._editor is not None:
            self._editor.set_value(post.body)

    def open(
        self,
        post: Post,
        *,
        render_footer: Callable[[Post], None] | None = None,
    ) -> None:
        self.set_edit_mode(False)
        if self._meta is not None:
            wc = format_word_count(post, compact=False)
            meta_text = (
                wc if self._has_custom_title else f"{format_created_at(post)} · {wc}"
            )
            self._meta.set_text(meta_text)
        if self._badge is not None:
            self._badge.set_text(format_post_badge(post.origin, post.status))
            primitives.set_badge_color(self._badge, status_badge_color(post.status))

        self._current_post = post
        tags_str = format_hashtags(post)
        self._tags.set_text(tags_str)
        self._tags.set_visibility(bool(tags_str))
        primitives.set_formatted_text(self._body, post.body)

        self.footer.clear()
        if render_footer is not None:
            with self.footer:
                render_footer(post)
        self.dialog.open()

    def close(self) -> None:
        self.dialog.close()


def search_result_card(
    post: Post,
    *,
    on_preview: Callable[[Post], Any],
    on_add_voice: Callable[[Post], Any],
    on_add_knowledge: Callable[[Post], Any],
) -> ui.card:
    card = layout.panel_card(size="compact")
    with card, primitives.row(justify="between", wrap=True):
        preview = primitives.text(
            post_short_preview(post),
            tone="preview_wrap",
            grow=True,
            clickable=True,
        )
        preview.on("click", lambda _, p=post: on_preview(p))
        with primitives.row(full_width=False, gap="xs", shrink=True, no_wrap=True):
            primitives.text(format_word_count(post), tone="mono", shrink=True)
            primitives.button(
                "Voice",
                icon="add",
                variant="outline",
                size="xs",
                on_click=lambda _, p=post: on_add_voice(p),
            )
            primitives.button(
                "Knowledge",
                icon="add",
                variant="outline",
                size="xs",
                on_click=lambda _, p=post: on_add_knowledge(p),
            )
    return card


def cluster_size_tier(
    count: int, min_count: int, max_count: int
) -> Literal["sm", "md", "lg"]:
    if max_count <= min_count:
        return "md"
    ratio = (count - min_count) / (max_count - min_count)
    if ratio >= 0.66:
        return "lg"
    if ratio >= 0.33:
        return "md"
    return "sm"


def topic_cluster_card(
    cluster: TopicCluster,
    *,
    size_tier: Literal["sm", "md", "lg"] = "md",
    on_click: Callable[[TopicCluster], Any],
) -> ui.element:
    tooltip = f"{cluster.label} · {cluster.count} post(s)"
    card = primitives.cluster_card(tooltip=tooltip)
    with card:
        primitives.cluster_circle(cluster.count, size_tier=size_tier)
        primitives.cluster_label(cluster.label)
    card.on("click", lambda _, c=cluster: on_click(c))
    return card


def render_post_list(
    container: ui.column,
    posts: Sequence[Post],
    on_select: Callable[[Post], Any],
    *,
    empty_message: str = "No posts found.",
) -> None:
    container.clear()
    with container:
        if not posts:
            primitives.text(empty_message, tone="empty")
            return
        for post in posts:
            post_summary_card(post, on_select)


class ManagedPostModal:
    def __init__(
        self,
        ctx: AppContext,
        *,
        on_mutated: Callable[[], Awaitable[None]],
    ) -> None:
        self._ctx = ctx
        self._on_mutated = on_mutated
        self._active_post: Post | None = None

        async def _save_edit(raw_body: str) -> None:
            if self._active_post is None:
                return
            try:
                updated = apply_post_body_edit(self._active_post, raw_body)
            except ValueError as exc:
                ui.notify(str(exc), type="warning")
                return
            await run_blocking(lambda: self._ctx.post_store_manager.save_post(updated))
            self._active_post = updated
            self.modal.close()
            ui.notify("Post updated.", type="positive")
            await self._on_mutated()

        self.modal = PostReaderModal(editable=True, on_save=_save_edit)

        with layout.modal_dialog(size="md", blur="blur(3px)") as (confirm_dialog, _):
            primitives.heading("Delete post?", level=1)
            primitives.text(
                "This permanently removes the post and its embedding from your local archive.",
                tone="muted",
            )
            with primitives.row(justify="end", gap="sm"):
                cancel_del_btn = primitives.button(
                    "Cancel", variant="flat", on_click=confirm_dialog.close
                )
                confirm_del_btn = primitives.button(
                    "Delete",
                    icon="delete",
                    variant="outline",
                    color="negative",
                )

        async def _confirm_delete() -> None:
            post = self._active_post
            if post is None:
                confirm_dialog.close()
                return
            await run_blocking(
                lambda: self._ctx.post_store_manager.delete_post(post.id)
            )
            self._active_post = None
            confirm_dialog.close()
            self.modal.close()
            ui.notify("Post deleted.", type="positive")
            await self._on_mutated()

        confirm_del_btn.on_click(
            lambda: run_with_disabled(
                [cancel_del_btn, confirm_del_btn], _confirm_delete
            )
        )
        self._confirm_dialog = confirm_dialog

    def open(self, post: Post) -> None:
        self._active_post = post

        def _render_footer(target: Post) -> None:
            primitives.button(
                "Delete",
                icon="delete",
                variant="outline",
                color="negative",
                on_click=self._confirm_dialog.open,
            )
            if target.status != PostStatus.PUBLISHED:
                primitives.button(
                    "Edit",
                    icon="edit",
                    variant="outline",
                    on_click=lambda: self.modal.set_edit_mode(True, target),
                )
            primitives.button("Close", variant="flat", on_click=self.modal.close)

        self.modal.open(post, render_footer=_render_footer)


_ORIGIN_LABELS: dict[PostOrigin, str] = {
    PostOrigin.HUMAN: "Human",
    PostOrigin.AI_DRAFT: "AI Draft",
    PostOrigin.AI_EDIT: "AI Edit",
}
_STATUS_LABELS: dict[PostStatus, str] = {
    PostStatus.PUBLISHED: "Published",
    PostStatus.DRAFT: "Draft",
}


class PostFilterMenuButton:
    def __init__(
        self,
        *,
        values: PostFilterValues,
        on_change: Callable[[], Awaitable[None]],
        extra_builder: Callable[[], None] | None = None,
    ) -> None:
        self._values = values
        self._on_change = on_change
        self._syncing = False

        self.button = primitives.icon_button(
            "filter_list",
            color="primary" if values.has_active else "grey-7",
            tooltip="Filters",
        )

        with self.button, layout.filter_menu() as menu:
            self.menu = menu
            primitives.heading("Filters", level=2)

            origin_boxes: dict[PostOrigin, ui.checkbox] = {}
            primitives.filter_section_label("Origin")
            with primitives.filter_checkbox_group():
                for origin in PostOrigin:
                    origin_boxes[origin] = primitives.checkbox(
                        _ORIGIN_LABELS.get(origin, origin.value),
                        value=origin in values.origins,
                    )

            status_boxes: dict[PostStatus, ui.checkbox] = {}
            primitives.filter_section_label("Status")
            with primitives.filter_checkbox_group():
                for status in PostStatus:
                    status_boxes[status] = primitives.checkbox(
                        _STATUS_LABELS.get(status, status.value),
                        value=status in values.statuses,
                    )

            primitives.filter_section_label("Created Date")
            with primitives.filter_date_grid():
                date_from_input = primitives.date_input(
                    label="From",
                    value=values.date_from,
                    clearable=True,
                )
                date_to_input = primitives.date_input(
                    label="To",
                    value=values.date_to,
                    clearable=True,
                )

            if extra_builder is not None:
                extra_builder()

            async def _notify_change() -> None:
                self._refresh_indicator()
                await self._on_change()

            async def _on_origin_toggle(origin: PostOrigin, checked: bool) -> None:
                if self._syncing:
                    return
                if checked and origin not in self._values.origins:
                    self._values.origins.append(origin)
                elif not checked and origin in self._values.origins:
                    self._values.origins.remove(origin)
                await _notify_change()

            async def _on_status_toggle(status: PostStatus, checked: bool) -> None:
                if self._syncing:
                    return
                if checked and status not in self._values.statuses:
                    self._values.statuses.append(status)
                elif not checked and status in self._values.statuses:
                    self._values.statuses.remove(status)
                await _notify_change()

            async def _on_date_from_change(e: Any) -> None:
                if self._syncing:
                    return
                self._values.date_from = e.value or ""
                await _notify_change()

            async def _on_date_to_change(e: Any) -> None:
                if self._syncing:
                    return
                self._values.date_to = e.value or ""
                await _notify_change()

            async def _clear_all() -> None:
                self._syncing = True
                try:
                    self._values.origins = []
                    self._values.statuses = []
                    self._values.date_from = ""
                    self._values.date_to = ""
                    for box in origin_boxes.values():
                        box.set_value(False)
                    for box in status_boxes.values():
                        box.set_value(False)
                    date_from_input.set_value("")
                    date_to_input.set_value("")
                finally:
                    self._syncing = False
                await _notify_change()

            for orig, box in origin_boxes.items():
                box.on_value_change(
                    lambda e, o=orig: _on_origin_toggle(o, bool(e.value))
                )
            for stat, box in status_boxes.items():
                box.on_value_change(
                    lambda e, s=stat: _on_status_toggle(s, bool(e.value))
                )
            date_from_input.on_value_change(_on_date_from_change)
            date_to_input.on_value_change(_on_date_to_change)

            with primitives.row(justify="between"):
                primitives.button(
                    "Clear",
                    variant="flat",
                    size="sm",
                    on_click=_clear_all,
                )
                primitives.button(
                    "Done",
                    variant="flat",
                    size="sm",
                    on_click=menu.close,
                )

    def _refresh_indicator(self) -> None:
        primitives.set_button_color(
            self.button, "primary" if self._values.has_active else "grey-7"
        )

    def set_anchor(self, side: Literal["left", "right"]) -> None:
        self.menu.props(f'anchor="bottom {side}" self="top {side}"')


class PostTableHeader:
    """Aligned post table header with per-column sorting and filter popovers."""

    def __init__(
        self,
        *,
        filters: PostFilterValues,
        get_sort: Callable[[], tuple[PostSortField, SortDirection]],
        on_sort: Callable[[PostSortField], Awaitable[None]],
        on_filter: Callable[[], Awaitable[None]],
        selectable: bool = False,
        on_select_all: Callable[[bool], Any] | None = None,
    ) -> None:
        self._filters = filters
        self._get_sort = get_sort
        self._on_sort = on_sort
        self._on_filter = on_filter
        self._syncing = False
        self.select_all_box: ui.checkbox | None = None

        with (
            primitives.table_header_row(),
            primitives.row(justify="between", no_wrap=True, gap="md"),
        ):
            if selectable:
                with primitives.post_cell("select"):
                    self.select_all_box = primitives.checkbox(value=True, compact=True)
                    if on_select_all is not None:
                        self.select_all_box.on_value_change(
                            lambda e: on_select_all(bool(e.value))
                        )
            primitives.table_header_label("Post", grow=True)

            with primitives.row(full_width=False, shrink=True, gap="sm", no_wrap=True):
                with primitives.post_cell("words"):
                    _, self._words_icon = primitives.table_sort_trigger(
                        "Words",
                        tooltip="Sort by word count",
                        on_click=lambda: self._handle_sort(PostSortField.WORD_COUNT),
                    )

                with primitives.post_cell("date"):
                    _, self._date_icon = primitives.table_sort_trigger(
                        "Date",
                        tooltip="Sort by created date",
                        on_click=lambda: self._handle_sort(PostSortField.CREATED_AT),
                    )
                    self._date_filter_btn = primitives.icon_button(
                        "filter_alt",
                        size="xs",
                        color="primary" if filters.has_date_filter else "grey-7",
                        tooltip="Filter by date range",
                    )
                    with self._date_filter_btn, layout.filter_menu(size="sm") as d_menu:
                        primitives.filter_section_label("Created Date")
                        with primitives.filter_date_grid():
                            date_from_input = primitives.date_input(
                                label="From",
                                value=filters.date_from,
                                clearable=True,
                            )
                            date_to_input = primitives.date_input(
                                label="To",
                                value=filters.date_to,
                                clearable=True,
                            )

                        async def _on_df(e: Any) -> None:
                            if self._syncing:
                                return
                            self._filters.date_from = e.value or ""
                            await self._notify_filter()

                        async def _on_dt(e: Any) -> None:
                            if self._syncing:
                                return
                            self._filters.date_to = e.value or ""
                            await self._notify_filter()

                        async def _clear_dates() -> None:
                            self._syncing = True
                            try:
                                self._filters.date_from = ""
                                self._filters.date_to = ""
                                date_from_input.set_value("")
                                date_to_input.set_value("")
                            finally:
                                self._syncing = False
                            await self._notify_filter()

                        date_from_input.on_value_change(_on_df)
                        date_to_input.on_value_change(_on_dt)
                        with primitives.row(justify="between"):
                            primitives.button(
                                "Clear",
                                variant="flat",
                                size="sm",
                                on_click=_clear_dates,
                            )
                            primitives.button(
                                "Done",
                                variant="flat",
                                size="sm",
                                on_click=d_menu.close,
                            )

                with primitives.post_cell("status"):
                    primitives.table_header_label("Origin · Status")
                    self._os_filter_btn = primitives.icon_button(
                        "filter_alt",
                        size="xs",
                        color="primary"
                        if filters.has_origin_status_filter
                        else "grey-7",
                        tooltip="Filter by origin & status",
                    )
                    with self._os_filter_btn, layout.filter_menu(size="sm") as os_menu:
                        origin_boxes: dict[PostOrigin, ui.checkbox] = {}
                        primitives.filter_section_label("Origin")
                        with primitives.filter_checkbox_group():
                            for origin in PostOrigin:
                                origin_boxes[origin] = primitives.checkbox(
                                    _ORIGIN_LABELS.get(origin, origin.value),
                                    value=origin in filters.origins,
                                )

                        status_boxes: dict[PostStatus, ui.checkbox] = {}
                        primitives.filter_section_label("Status")
                        with primitives.filter_checkbox_group():
                            for status in PostStatus:
                                status_boxes[status] = primitives.checkbox(
                                    _STATUS_LABELS.get(status, status.value),
                                    value=status in filters.statuses,
                                )

                        async def _on_orig(origin: PostOrigin, checked: bool) -> None:
                            if self._syncing:
                                return
                            if checked and origin not in self._filters.origins:
                                self._filters.origins.append(origin)
                            elif not checked and origin in self._filters.origins:
                                self._filters.origins.remove(origin)
                            await self._notify_filter()

                        async def _on_stat(status: PostStatus, checked: bool) -> None:
                            if self._syncing:
                                return
                            if checked and status not in self._filters.statuses:
                                self._filters.statuses.append(status)
                            elif not checked and status in self._filters.statuses:
                                self._filters.statuses.remove(status)
                            await self._notify_filter()

                        async def _clear_os() -> None:
                            self._syncing = True
                            try:
                                self._filters.origins = []
                                self._filters.statuses = []
                                for box in origin_boxes.values():
                                    box.set_value(False)
                                for box in status_boxes.values():
                                    box.set_value(False)
                            finally:
                                self._syncing = False
                            await self._notify_filter()

                        for orig, box in origin_boxes.items():
                            box.on_value_change(
                                lambda e, o=orig: _on_orig(o, bool(e.value))
                            )
                        for stat, box in status_boxes.items():
                            box.on_value_change(
                                lambda e, s=stat: _on_stat(s, bool(e.value))
                            )
                        with primitives.row(justify="between"):
                            primitives.button(
                                "Clear",
                                variant="flat",
                                size="sm",
                                on_click=_clear_os,
                            )
                            primitives.button(
                                "Done",
                                variant="flat",
                                size="sm",
                                on_click=os_menu.close,
                            )

        self.refresh()

    async def _handle_sort(self, field: PostSortField) -> None:
        await self._on_sort(field)
        self.refresh()

    async def _notify_filter(self) -> None:
        self.refresh()
        await self._on_filter()

    def refresh(self) -> None:
        sort_by, sort_dir = self._get_sort()
        arrow = "arrow_upward" if sort_dir == SortDirection.ASC else "arrow_downward"
        primitives.set_icon_name(
            self._words_icon,
            arrow if sort_by == PostSortField.WORD_COUNT else "unfold_more",
        )
        primitives.set_icon_name(
            self._date_icon,
            arrow if sort_by == PostSortField.CREATED_AT else "unfold_more",
        )
        primitives.set_button_color(
            self._date_filter_btn,
            "primary" if self._filters.has_date_filter else "grey-7",
        )
        primitives.set_button_color(
            self._os_filter_btn,
            "primary" if self._filters.has_origin_status_filter else "grey-7",
        )


class HashtagDropdownFilter:
    """Dropdown menu with DB search, scrollable checkbox items, and paged loading."""

    def __init__(
        self,
        *,
        fetch_hashtags: Callable[[HashtagQuery], Awaitable[list[str]]],
        selected_hashtags: Callable[[], list[str]],
        match_mode: Callable[[], MatchMode],
        on_toggle_hashtag: Callable[[str, bool], Awaitable[None] | None],
        on_mode_change: Callable[[MatchMode], Awaitable[None] | None],
        on_clear_hashtags: Callable[[], Awaitable[None] | None] | None = None,
        page_size: int = 20,
    ) -> None:
        self._fetch_hashtags = fetch_hashtags
        self._selected_hashtags = selected_hashtags
        self._match_mode = match_mode
        self._on_toggle_hashtag = on_toggle_hashtag
        self._on_mode_change = on_mode_change
        self._on_clear_hashtags = on_clear_hashtags

        self._state = HashtagPickerState(page_size=page_size)
        self._checkboxes: dict[str, ui.checkbox] = {}
        self._syncing: bool = False
        self._fetch_failed: bool = False
        self._search_timer: ui.timer | None = None

        initial_selected = self._selected_hashtags()

        with primitives.row(full_width=False, shrink=True, gap="xs", align="center"):
            self._trigger_btn = primitives.button(
                HashtagPickerState.format_trigger_label(len(initial_selected)),
                icon="tag",
                variant="outline",
            )
            self._mode_toggle = primitives.toggle_group(
                {MatchMode.OR.value: "OR", MatchMode.AND.value: "AND"},
                value=self._match_mode().value,
            )

        with (
            self._trigger_btn,
            layout.filter_menu(
                size="dropdown",
                anchor="right",
                fit=False,
                no_focus=True,
            ) as self._menu,
        ):
            with primitives.row(align="center", gap="xs", no_wrap=True):
                self._filter_input = primitives.text_input(
                    "Filter hashtags",
                    placeholder="Type to search...",
                    clearable=True,
                    grow=True,
                )
                self._clear_btn = primitives.icon_button(
                    "deselect",
                    tooltip="Deselect all hashtags",
                    shrink=True,
                    on_click=self._on_clear_click,
                )
            self._items_scroll = primitives.hashtag_scroll_column()
            self._empty_label = primitives.text("No matching hashtags", tone="empty")
            self._load_more_btn = primitives.button(
                "Load more",
                variant="flat",
                size="sm",
                on_click=self._on_load_more_click,
            )

        self._sync_clear_button(len(initial_selected))
        self._sync_fetch_controls()

        self._menu.on("show", self._on_menu_open)
        self._filter_input.on_value_change(self._on_search_changed)
        self._mode_toggle.on_value_change(self._on_mode_changed)

    def sync_summary(self, filter_state: MultiValueFilter[str]) -> None:
        count = len(filter_state.values)
        self._trigger_btn.set_text(HashtagPickerState.format_trigger_label(count))
        self._sync_clear_button(count)

        selected_set = set(filter_state.values)
        self._syncing = True
        try:
            if self._mode_toggle.value != filter_state.match_mode.value:
                self._mode_toggle.value = filter_state.match_mode.value
            for tag, cb in self._checkboxes.items():
                should_be_checked = tag in selected_set
                if cb.value != should_be_checked:
                    cb.value = should_be_checked
        finally:
            self._syncing = False

    def _sync_clear_button(self, selected_count: int) -> None:
        supports_clear = self._on_clear_hashtags is not None
        self._clear_btn.set_visibility(supports_clear)
        can_clear = supports_clear and selected_count > 0
        self._clear_btn.set_enabled(can_clear)
        primitives.set_button_color(
            self._clear_btn, "primary" if can_clear else "grey-6"
        )

    def _sync_fetch_controls(self) -> None:
        has_items = len(self._state.loaded_items) > 0
        show_empty = (
            not has_items
            and not self._state.loading
            and (self._state.fetched_once or self._fetch_failed)
        )
        # Keep the fixed-height scroll area visible while loading to prevent typing jitter.
        self._items_scroll.set_visibility(not show_empty)
        self._empty_label.set_text(
            "Failed to load hashtags" if self._fetch_failed else "No matching hashtags"
        )
        self._empty_label.set_visibility(show_empty)
        self._load_more_btn.set_visibility(self._state.has_more)
        self._load_more_btn.set_text(
            "Loading..." if self._state.loading else "Load more"
        )
        self._load_more_btn.set_enabled(not self._state.loading)

    def _cancel_search_timer(self) -> None:
        if self._search_timer is not None:
            self._search_timer.cancel()
            self._search_timer = None

    async def _on_menu_open(self, _: Any) -> None:
        req = self._state.start_initial_fetch()
        if req is None:
            return
        await self._execute_fetch(req)

    async def _on_search_changed(self, event: Any) -> None:
        self._cancel_search_timer()
        raw = (event.value or "").strip()
        if not raw:
            await self._apply_search(None)
            return

        async def _debounced_search() -> None:
            self._search_timer = None
            await self._apply_search(raw)

        self._search_timer = ui.timer(0.25, _debounced_search, once=True)

    async def _apply_search(self, raw: str | None) -> None:
        req = self._state.start_search(raw)
        if req is None:
            return
        await self._execute_fetch(req)

    async def _on_load_more_click(self, _: Any) -> None:
        req = self._state.start_next_page()
        if req is None:
            return
        await self._execute_fetch(req)

    async def _execute_fetch(self, req: HashtagFetchRequest) -> None:
        self._fetch_failed = False
        self._sync_fetch_controls()
        try:
            batch = await self._fetch_hashtags(req.query)
        except Exception:
            self._state.fail_fetch(req.seq)
            if req.seq == self._state.fetch_seq:
                self._fetch_failed = True
                self._sync_fetch_controls()
            raise

        result = self._state.apply_fetch_result(
            req.seq,
            page=req.page,
            append=req.append,
            batch=batch,
        )
        if not result.applied:
            return

        if not req.append:
            self._checkboxes.clear()
            self._items_scroll.clear()

        selected_set = set(self._selected_hashtags())
        with self._items_scroll:
            for tag in result.added_items:
                cb = primitives.checkbox(tag, value=tag in selected_set)
                cb.on_value_change(lambda e, t=tag: self._on_checkbox_changed(t, e))
                self._checkboxes[tag] = cb

        self._sync_fetch_controls()

    def _on_checkbox_changed(self, tag: str, event: Any) -> Awaitable[None] | None:
        # Check _syncing synchronously before returning an awaitable so programmatic
        # value updates in sync_summary never schedule redundant callbacks.
        if self._syncing:
            return None
        return self._invoke_callback(self._on_toggle_hashtag, tag, bool(event.value))

    def _on_mode_changed(self, event: Any) -> Awaitable[None] | None:
        if self._syncing or not event.value:
            return None
        return self._invoke_callback(self._on_mode_change, MatchMode(event.value))

    async def _on_clear_click(self, _: Any) -> None:
        await self._invoke_callback(self._on_clear_hashtags)

    @staticmethod
    async def _invoke_callback(
        cb: Callable[..., Awaitable[None] | None] | None,
        *args: Any,
    ) -> None:
        if cb is None:
            return
        result = cb(*args)
        if inspect.isawaitable(result):
            await result
