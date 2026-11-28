from __future__ import annotations

from nicegui import ui

from linkedin_idea_to_post.app_context import AppContext
from linkedin_idea_to_post.ui.gui import components, layout, primitives
from linkedin_idea_to_post.ui.gui.helpers import run_blocking
from linkedin_idea_to_post.ui.gui.posts_state import (
    MAX_PAGE_SIZE,
    MIN_PAGE_SIZE,
    PostsState,
)

_INITIAL_LOAD_DELAY_SEC = 0.05


def build_posts_tab(ctx: AppContext) -> None:
    state = PostsState(limit=ctx.config.storage.post_get_all_page_size)
    page_size_input: ui.number | None = None

    async def load_page() -> None:
        if page_size_input is not None:
            state.set_limit(page_size_input.value)
        state.search_term = search_input.value or ""

        posts = await run_blocking(
            lambda: ctx.post_storage.get_all(state.build_query())
        )
        filtered = state.filter_posts(posts)

        count_label.set_text(f"{len(filtered)} post(s)")
        page_label.set_text(f"Page {state.page}")
        prev_btn.set_enabled(state.can_go_prev())
        next_btn.set_enabled(state.can_go_next(len(filtered)))
        components.render_post_list(
            list_container,
            filtered,
            post_modal.open,
            empty_message="No posts match the current search or filters.",
        )

    post_modal = components.ManagedPostModal(ctx, on_mutated=load_page)

    async def on_filter_or_search() -> None:
        state.reset_page()
        await load_page()

    async def on_prev() -> None:
        if state.prev_page():
            await load_page()

    async def on_next() -> None:
        state.next_page()
        await load_page()

    def _build_rows_filter() -> None:
        nonlocal page_size_input
        page_size_input = primitives.number_input(
            "Rows",
            value=state.limit,
            min_val=MIN_PAGE_SIZE,
            max_val=MAX_PAGE_SIZE,
            step=1,
            width="xs",
        )
        page_size_input.on_value_change(lambda _: on_filter_or_search())

    with layout.page_container(), layout.panel_card(size="fill"):
        with primitives.row(wrap=True, gap="sm", shrink=True, align="center"):
            search_input = primitives.text_input(
                "Search",
                placeholder="Keywords or #tags...",
                grow=True,
            )
            components.PostFilterMenuButton(
                values=state.filters,
                on_change=on_filter_or_search,
                extra_builder=_build_rows_filter,
            )

        ui.separator()
        list_container = primitives.column(scroll=True)
        ui.separator()

        with primitives.row(justify="between", shrink=True):
            count_label = primitives.text("0 post(s)", tone="muted")
            page_label, prev_btn, next_btn = components.pagination_bar(
                f"Page {state.page}", on_prev, on_next
            )

    search_input.on_value_change(lambda _: on_filter_or_search())
    ui.timer(_INITIAL_LOAD_DELAY_SEC, load_page, once=True)
