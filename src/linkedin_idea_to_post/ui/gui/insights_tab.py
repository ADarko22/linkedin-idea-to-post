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
from linkedin_idea_to_post.domain.query import SortDirection
from linkedin_idea_to_post.ui.gui import components, layout, primitives
from linkedin_idea_to_post.ui.gui.helpers import run_blocking
from linkedin_idea_to_post.ui.gui.insights_state import InsightsState

_INITIAL_LOAD_DELAY_SEC = 0.05

_MODE_OPTIONS: dict[str, str] = {
    ClusterMode.HASHTAG.value: "Hashtags",
    ClusterMode.SEMANTIC.value: "Semantic (soon)",
}


def _render_clusters(
    container: ui.column,
    clusters: list[TopicCluster],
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
        with primitives.cluster_grid():
            for cluster in clusters:
                components.topic_cluster_card(
                    cluster,
                    size_tier=components.cluster_size_tier(
                        cluster.count, min_count, max_count
                    ),
                    on_click=on_select,
                )


def build_insights_tab(ctx: AppContext) -> None:
    state = InsightsState()
    syncing_controls = False

    async def refresh_after_mutation() -> None:
        await load_clusters()
        if state.active_cluster is not None:
            await load_cluster_modal_posts(state.active_cluster)

    post_modal = components.ManagedPostModal(ctx, on_mutated=refresh_after_mutation)

    with layout.modal_dialog(size="lg") as (cluster_dialog, _):
        cluster_modal_header = primitives.heading("", level=1)
        with primitives.scroll_box(height="md"):
            cluster_posts_box = primitives.column()
        with primitives.row(justify="between", shrink=True):
            cluster_modal_page_label, cluster_modal_prev_btn, cluster_modal_next_btn = (
                components.pagination_bar(
                    "Page 1",
                    lambda: on_cluster_posts_prev(),
                    lambda: on_cluster_posts_next(),
                )
            )
            primitives.button(
                "Close", variant="flat", on_click=lambda: close_cluster_modal()
            )

    def close_cluster_modal() -> None:
        state.active_cluster = None
        cluster_dialog.close()

    async def load_cluster_modal_posts(cluster: TopicCluster) -> None:
        posts = await run_blocking(
            lambda: ctx.post_storage.get_all(
                state.build_cluster_posts_query(cluster.key)
            )
        )
        if state.active_cluster != cluster:
            return
        cluster_modal_header.set_text(f"{cluster.label} · {cluster.count} post(s)")
        cluster_modal_page_label.set_text(f"Page {state.cluster_posts_page}")
        cluster_modal_prev_btn.set_enabled(state.can_go_prev_cluster_posts())
        cluster_modal_next_btn.set_enabled(state.can_go_next_cluster_posts(len(posts)))
        components.render_post_list(
            cluster_posts_box,
            posts,
            post_modal.open,
            empty_message="No posts found in this cluster.",
        )

    async def open_cluster_modal(cluster: TopicCluster) -> None:
        state.active_cluster = cluster
        state.reset_cluster_posts_page()
        cluster_dialog.open()
        await load_cluster_modal_posts(cluster)

    async def on_cluster_posts_prev() -> None:
        if state.active_cluster is not None and state.prev_cluster_posts_page():
            await load_cluster_modal_posts(state.active_cluster)

    async def on_cluster_posts_next() -> None:
        if state.active_cluster is not None:
            state.next_cluster_posts_page()
            await load_cluster_modal_posts(state.active_cluster)

    async def load_available_hashtags() -> None:
        nonlocal syncing_controls
        await run_blocking(
            lambda: ctx.post_storage.get_hashtag_clusters(
                ClusterQuery(limit=200, page=1)
            )
        )

    async def load_clusters() -> None:
        await load_available_hashtags()
        clusters = await run_blocking(
            lambda: ctx.post_storage.get_hashtag_clusters(state.build_cluster_query())
        )
        cluster_count_label.set_text(f"{len(clusters)} cluster(s)")
        cluster_page_label.set_text(f"Page {state.cluster_page}")
        cluster_prev_btn.set_enabled(state.can_go_prev_clusters())
        cluster_next_btn.set_enabled(state.can_go_next_clusters(len(clusters)))
        _render_clusters(
            cluster_container,
            clusters,
            open_cluster_modal,
        )

    async def on_filters_changed() -> None:
        state.reset_cluster_page()
        await load_clusters()

    async def on_mode_change(e: Any) -> None:
        nonlocal syncing_controls
        if syncing_controls:
            return
        selected_mode = ClusterMode(e.value)

        # todo handle other clusters and remove this if
        if selected_mode != ClusterMode.HASHTAG:
            ui.notify("This clustering mode is coming soon.", type="info")
            return

        state.set_mode(selected_mode)
        await load_clusters()

    async def on_toggle_cluster_sort() -> None:
        direction = state.toggle_cluster_sort_direction()
        primitives.set_button_icon(
            cluster_sort_btn,
            "arrow_upward" if direction == SortDirection.ASC else "arrow_downward",
        )
        cluster_sort_btn.tooltip(
            "Cluster order: ascending count"
            if direction == SortDirection.ASC
            else "Cluster order: descending count"
        )
        await load_clusters()

    async def on_clusters_prev() -> None:
        if state.prev_cluster_page():
            await load_clusters()

    async def on_clusters_next() -> None:
        state.next_cluster_page()
        await load_clusters()

    with layout.page_container(), layout.panel_card(size="fill"):
        with primitives.row(wrap=True, gap="sm", shrink=True, align="center"):
            mode_select = primitives.select_input(
                _MODE_OPTIONS,
                value=ClusterMode.HASHTAG.value,
                width="sm",
                compact=True,
                tooltip="Clustering mode",
            )
            components.PostFilterMenuButton(
                values=state.filters,
                on_change=on_filters_changed,
            )
            cluster_sort_btn = primitives.icon_button(
                "arrow_downward",
                tooltip="Cluster order: descending count",
                on_click=on_toggle_cluster_sort,
                shrink=True,
            )
            primitives.icon_button(
                "refresh",
                tooltip="Refresh clusters",
                on_click=load_clusters,
                shrink=True,
            )

        ui.separator()
        cluster_container = primitives.column(scroll=True)
        ui.separator()

        with primitives.row(justify="between", shrink=True):
            cluster_count_label = primitives.text("0 cluster(s)", tone="muted")
            cluster_page_label, cluster_prev_btn, cluster_next_btn = (
                components.pagination_bar(
                    f"Page {state.cluster_page}",
                    on_clusters_prev,
                    on_clusters_next,
                )
            )

    mode_select.on_value_change(on_mode_change)
    ui.timer(_INITIAL_LOAD_DELAY_SEC, load_clusters, once=True)
