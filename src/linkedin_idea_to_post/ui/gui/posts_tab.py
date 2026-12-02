from __future__ import annotations

from nicegui import ui

from linkedin_idea_to_post.app_context import AppContext
from linkedin_idea_to_post.domain.query import HashtagQuery, MatchMode, PostSortField
from linkedin_idea_to_post.ui.gui import (
    hashtag_dropdown,
    layout,
    post_cards,
    post_filters,
    post_modals,
    primitives,
)
from linkedin_idea_to_post.ui.gui.helpers import run_blocking
from linkedin_idea_to_post.ui.gui.posts_state import (
    MAX_PAGE_SIZE,
    MIN_PAGE_SIZE,
    PostsState,
)

_INITIAL_LOAD_DELAY_SEC = 0.05


def build_posts_tab(ctx: AppContext) -> None:
    state = PostsState(limit=ctx.config.storage.post_get_all_page_size)

    async def load_page() -> None:
        state.set_limit(page_size_input.value)
        state.search_term = search_input.value or ""

        posts = await run_blocking(
            lambda: ctx.post_storage.get_all(state.build_query())
        )
        filtered = state.filter_posts(posts)

        count_label.set_text(f"{len(filtered)} post(s)")
        pagination.sync(
            state.page,
            can_prev=state.can_go_prev(),
            can_next=state.can_go_next(len(filtered)),
        )
        post_cards.render_post_list(
            list_container,
            filtered,
            post_modal.open,
            empty_message="No posts match the current search or filters.",
        )

    post_modal = post_modals.ManagedPostModal(ctx, on_mutated=load_page)

    async def on_filter_or_search() -> None:
        state.reset_page()
        await load_page()

    async def on_sort(field: PostSortField) -> None:
        state.toggle_sort(field)
        await load_page()

    async def on_prev() -> None:
        if state.prev_page():
            await load_page()

    async def on_next() -> None:
        state.next_page()
        await load_page()

    async def fetch_hashtags_page(query: HashtagQuery) -> list[str]:
        return await run_blocking(lambda: ctx.post_storage.get_hashtags(query))

    async def handle_toggle_hashtag(tag: str, selected: bool) -> None:
        state.set_hashtag_selected(tag, selected)
        hashtag_menu.sync_summary(state.hashtags)
        await load_page()

    async def handle_mode_change(mode: MatchMode) -> None:
        state.set_hashtag_match_mode(mode)
        hashtag_menu.sync_summary(state.hashtags)
        await load_page()

    async def handle_clear_hashtags() -> None:
        state.clear_hashtags()
        hashtag_menu.sync_summary(state.hashtags)
        await load_page()

    with layout.page_container(), layout.panel_card(size="fill"):
        with primitives.row(wrap=True, gap="sm", shrink=True, align="center"):
            search_input = primitives.text_input(
                "Search",
                placeholder="Keywords or #tags...",
                grow=True,
            )

            hashtag_menu = hashtag_dropdown.HashtagDropdownFilter(
                fetch_hashtags=fetch_hashtags_page,
                selected_hashtags=lambda: state.hashtags.values,
                match_mode=lambda: state.hashtags.match_mode,
                on_toggle_hashtag=handle_toggle_hashtag,
                on_mode_change=handle_mode_change,
                on_clear_hashtags=handle_clear_hashtags,
                page_size=ctx.config.storage.post_get_all_page_size,
            )

        post_filters.PostTableHeader(
            filters=state.filters,
            get_sort=lambda: (state.sort_by, state.sort_direction),
            on_sort=on_sort,
            on_filter=on_filter_or_search,
        )
        list_container = primitives.column(scroll=True)
        primitives.separator()

        with primitives.row(justify="between", shrink=True, align="center"):
            count_label = primitives.text("0 post(s)", tone="muted")
            with primitives.row(
                full_width=False, shrink=True, gap="sm", align="center"
            ):
                page_size_input = primitives.number_input(
                    "Rows",
                    value=state.limit,
                    min_val=MIN_PAGE_SIZE,
                    max_val=MAX_PAGE_SIZE,
                    step=1,
                    width="xs",
                )
                pagination = layout.pagination_bar(
                    f"Page {state.page}", on_prev, on_next
                )

    page_size_input.on_value_change(lambda _: on_filter_or_search())
    search_input.on_value_change(lambda _: on_filter_or_search())
    ui.timer(_INITIAL_LOAD_DELAY_SEC, load_page, once=True)
