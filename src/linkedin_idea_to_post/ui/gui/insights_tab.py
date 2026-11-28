from __future__ import annotations

from collections.abc import Callable
from typing import Any

from nicegui import ui

from linkedin_idea_to_post.app_context import AppContext
from linkedin_idea_to_post.domain.insights import (
    ClusterMode,
    ClusterQuery,
    TopicCluster,
)
from linkedin_idea_to_post.domain.post import Post, PostStatus
from linkedin_idea_to_post.domain.query import MatchMode, SortDirection
from linkedin_idea_to_post.ui.gui import components, layout, primitives
from linkedin_idea_to_post.ui.gui.helpers import run_blocking
from linkedin_idea_to_post.ui.gui.insights_state import InsightsState

_INITIAL_LOAD_DELAY_SEC = 0.05

_MODE_OPTIONS: dict[str, str] = {
    ClusterMode.HASHTAG.value: "Hashtags",
    ClusterMode.SEMANTIC.value: "Semantic (soon)",
    ClusterMode.FULL_TEXT.value: "Full-Text (soon)",
    ClusterMode.HYBRID.value: "Hybrid (soon)",
}


def _render_clusters(
    container: ui.column,
    clusters: list[TopicCluster],
    selected_hashtags: list[str],
    on_select: Callable[[TopicCluster], Any],
) -> None:
    container.clear()
    with container:
        if not clusters:
            primitives.text(
                "No topic clusters match the current filters.", tone="empty"
            )
            return
        counts = [cluster.count for cluster in clusters]
        min_count = min(counts)
        max_count = max(counts)
        selected_set = set(selected_hashtags)
        with primitives.cluster_grid():
            for cluster in clusters:
                components.topic_cluster_card(
                    cluster,
                    size_tier=components.cluster_size_tier(
                        cluster.count, min_count, max_count
                    ),
                    active=cluster.key in selected_set,
                    on_click=on_select,
                )


def _render_posts(
    container: ui.column,
    posts: list[Post],
    on_select: Callable[[Post], Any],
) -> None:
    container.clear()
    with container:
        if not posts:
            primitives.text("No posts match the current filters.", tone="empty")
            return
        for post in posts:
            components.post_summary_card(post, on_select)


def build_insights_tab(ctx: AppContext) -> None:
    state = InsightsState(posts_limit=ctx.config.storage.post_get_all_page_size)

    async def on_save_edit(raw_body: str) -> None:
        try:
            updated_post = state.build_updated_post(raw_body)
        except ValueError as exc:
            ui.notify(str(exc), type="warning")
            return
        if updated_post is None:
            return
        await run_blocking(lambda: ctx.post_store_manager.save_post(updated_post))
        ui.notify("Post updated.", type="positive")
        reader_modal.close()
        await refresh_all()

    reader_modal = components.PostReaderModal(editable=True, on_save=on_save_edit)

    async def on_confirm_delete() -> None:
        target = state.active_post
        if target is None:
            confirm_dialog.close()
            return
        await run_blocking(lambda: ctx.post_store_manager.delete_post(target.id))
        state.active_post = None
        confirm_dialog.close()
        reader_modal.close()
        ui.notify("Post deleted.", type="positive")
        await refresh_all()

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
                on_click=lambda: components.run_with_disabled(
                    [cancel_del_btn, confirm_del_btn], on_confirm_delete
                ),
            )

    def _copy_body(body: str) -> None:
        ui.clipboard.write(body)
        ui.notify("Copied to clipboard.", type="positive")

    def open_post_dialog(post: Post) -> None:
        state.active_post = post

        def render_footer(target: Post) -> None:
            primitives.button(
                "Delete",
                icon="delete",
                variant="outline",
                color="negative",
                on_click=confirm_dialog.open,
            )
            if target.status != PostStatus.PUBLISHED:
                primitives.button(
                    "Edit",
                    icon="edit",
                    variant="outline",
                    on_click=lambda: reader_modal.set_edit_mode(True, target),
                )
            primitives.button(
                "Copy",
                icon="content_copy",
                variant="primary",
                on_click=lambda: _copy_body(target.body),
            )

        reader_modal.open(post, render_footer=render_footer)

    with layout.modal_dialog(size="lg") as (cluster_modal, _):
        with primitives.row(justify="between", align="center"):
            cluster_modal_title = primitives.heading("Topic Cluster", level=1)
            with primitives.row(full_width=False, gap="xs", shrink=True):
                cluster_filter_btn = primitives.icon_button(
                    "filter_alt",
                    tooltip="Toggle hashtag in filter",
                    on_click=lambda: toggle_active_cluster_filter(),
                )
                primitives.icon_button(
                    "close",
                    tooltip="Close",
                    on_click=cluster_modal.close,
                )
        cluster_modal_meta = primitives.text("", tone="muted")
        with primitives.scroll_box(height="md"):
            cluster_posts_box = primitives.column(gap="xs")

    async def toggle_active_cluster_filter() -> None:
        cluster = state.active_cluster
        if cluster is None:
            return
        updated = state.toggle_hashtag(cluster.key)
        hashtag_select.set_value(updated)
        cluster_modal.close()
        await refresh_all()

    async def open_cluster_modal(cluster: TopicCluster) -> None:
        state.active_cluster = cluster
        cluster_modal_title.set_text(cluster.label)
        cluster_modal_meta.set_text(f"{cluster.count} post(s)")
        is_selected = cluster.key in state.selected_hashtags
        primitives.set_button_icon(
            cluster_filter_btn,
            "filter_alt_off" if is_selected else "filter_alt",
        )
        cluster_posts_box.clear()
        with cluster_posts_box:
            primitives.text("Loading...", tone="empty")
        cluster_modal.open()
        query = state.build_cluster_posts_query(cluster.key)
        posts = await run_blocking(lambda: ctx.post_storage.get_all(query))
        _render_posts(cluster_posts_box, posts, open_post_dialog)

    with layout.page_container():
        with layout.panel_card(size="sm"):
            with primitives.row(justify="between", align="center", wrap=True, gap="sm"):
                mode_select = primitives.select_input(
                    _MODE_OPTIONS,
                    value=state.mode.value,
                    width="sm",
                    compact=True,
                    tooltip="Cluster mode",
                )
                hashtag_select = primitives.select_input(
                    {},
                    value=[],
                    multiple=True,
                    use_chips=True,
                    clearable=True,
                    width="grow",
                    compact=True,
                    tooltip="Filter by hashtags",
                )
                with primitives.row(full_width=False, gap="xs", shrink=True):
                    match_mode_btn = primitives.icon_button(
                        "join_full",
                        tooltip="Match: OR (any selected hashtag)",
                        on_click=lambda: on_toggle_match_mode(),
                    )
                    sort_dir_btn = primitives.icon_button(
                        "arrow_downward",
                        tooltip="Sort clusters: Most posts first",
                        on_click=lambda: on_toggle_cluster_sort(),
                    )
                    primitives.icon_button(
                        "refresh",
                        tooltip="Refresh insights",
                        on_click=lambda: refresh_all(),
                    )

        with layout.split_workspace(ratio="equal"):
            with layout.panel_card(size="fill"):
                with primitives.row(justify="between", align="center", shrink=True):
                    primitives.heading("Clusters", level=2)
                    cluster_count_label = primitives.text("", tone="mono")
                ui.separator()
                cluster_list_box = primitives.column(scroll=True)
                ui.separator()
                with primitives.row(justify="end", shrink=True):
                    (
                        cluster_page_label,
                        cluster_prev_btn,
                        cluster_next_btn,
                    ) = components.pagination_bar(
                        f"Page {state.cluster_page}",
                        on_prev=lambda: on_cluster_prev(),
                        on_next=lambda: on_cluster_next(),
                    )

            with layout.panel_card(size="fill"):
                with primitives.row(justify="between", align="center", shrink=True):
                    primitives.heading("Posts", level=2)
                    posts_count_label = primitives.text("", tone="mono")
                ui.separator()
                posts_list_box = primitives.column(scroll=True)
                ui.separator()
                with primitives.row(justify="end", shrink=True):
                    (
                        posts_page_label,
                        posts_prev_btn,
                        posts_next_btn,
                    ) = components.pagination_bar(
                        f"Page {state.posts_page}",
                        on_prev=lambda: on_posts_prev(),
                        on_next=lambda: on_posts_next(),
                    )

    async def refresh_hashtag_options() -> None:
        top_clusters = await run_blocking(
            lambda: ctx.post_storage.get_hashtag_clusters(
                ClusterQuery(limit=200, page=1)
            )
        )
        options = {
            cluster.key: f"{cluster.label} ({cluster.count})"
            for cluster in top_clusters
        }
        hashtag_select.set_options(options, value=list(state.selected_hashtags))

    async def load_clusters() -> None:
        query = state.build_cluster_query()
        clusters = await run_blocking(
            lambda: ctx.post_storage.get_hashtag_clusters(query)
        )
        _render_clusters(
            cluster_list_box,
            clusters,
            state.selected_hashtags,
            open_cluster_modal,
        )
        cluster_count_label.set_text(f"{len(clusters)} shown")
        cluster_page_label.set_text(f"Page {state.cluster_page}")
        cluster_prev_btn.set_enabled(state.can_go_prev_clusters())
        cluster_next_btn.set_enabled(state.can_go_next_clusters(len(clusters)))

    async def load_posts() -> None:
        query = state.build_posts_query()
        posts = await run_blocking(lambda: ctx.post_storage.get_all(query))
        _render_posts(posts_list_box, posts, open_post_dialog)
        posts_count_label.set_text(f"{len(posts)} shown")
        posts_page_label.set_text(f"Page {state.posts_page}")
        posts_prev_btn.set_enabled(state.can_go_prev_posts())
        posts_next_btn.set_enabled(state.can_go_next_posts(len(posts)))

    async def refresh_all() -> None:
        await refresh_hashtag_options()
        await load_clusters()
        await load_posts()

    async def on_mode_change(event: Any) -> None:
        raw = event.value
        if raw != ClusterMode.HASHTAG.value:
            ui.notify(
                "Semantic, Full-Text, and Hybrid clustering are coming soon.",
                type="info",
            )
            mode_select.set_value(ClusterMode.HASHTAG.value)
            return
        state.set_mode(ClusterMode.HASHTAG)
        await load_clusters()

    async def on_hashtag_filter_change(event: Any) -> None:
        values = list(event.value or [])
        state.set_selected_hashtags(values)
        await load_clusters()
        await load_posts()

    async def on_toggle_match_mode() -> None:
        new_mode = state.toggle_match_mode()
        is_and = new_mode == MatchMode.AND
        primitives.set_button_icon(
            match_mode_btn, "join_inner" if is_and else "join_full"
        )
        match_mode_btn.tooltip(
            "Match: AND (all selected hashtags)"
            if is_and
            else "Match: OR (any selected hashtag)"
        )
        await load_clusters()
        await load_posts()

    async def on_toggle_cluster_sort() -> None:
        new_dir = state.toggle_cluster_sort_direction()
        is_asc = new_dir == SortDirection.ASC
        primitives.set_button_icon(
            sort_dir_btn, "arrow_upward" if is_asc else "arrow_downward"
        )
        sort_dir_btn.tooltip(
            "Sort clusters: Least posts first"
            if is_asc
            else "Sort clusters: Most posts first"
        )
        await load_clusters()

    async def on_cluster_prev() -> None:
        if state.prev_cluster_page():
            await load_clusters()

    async def on_cluster_next() -> None:
        state.next_cluster_page()
        await load_clusters()

    async def on_posts_prev() -> None:
        if state.prev_posts_page():
            await load_posts()

    async def on_posts_next() -> None:
        state.next_posts_page()
        await load_posts()

    mode_select.on_value_change(on_mode_change)
    hashtag_select.on_value_change(on_hashtag_filter_change)
    ui.timer(_INITIAL_LOAD_DELAY_SEC, refresh_all, once=True)
