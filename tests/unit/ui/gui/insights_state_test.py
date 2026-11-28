from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from linkedin_idea_to_post.domain.insights import ClusterMode
from linkedin_idea_to_post.domain.post import Post, PostOrigin, PostStatus
from linkedin_idea_to_post.domain.query import MatchMode, SortDirection
from linkedin_idea_to_post.ui.gui.components import cluster_size_tier
from linkedin_idea_to_post.ui.gui.insights_state import InsightsState


def _make_post(body: str = "Hello #ai", status: PostStatus = PostStatus.DRAFT) -> Post:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return Post(
        id=str(uuid4()),
        body=body,
        url=None,
        hashtags=[],
        origin=PostOrigin.AI_DRAFT,
        status=status,
        created_at=now,
        updated_at=now,
    )


def test_insights_state_defaults_and_queries() -> None:
    state = InsightsState()
    cluster_query = state.build_cluster_query()
    posts_query = state.build_posts_query()

    assert cluster_query.mode == ClusterMode.HASHTAG
    assert cluster_query.hashtags.values == []
    assert cluster_query.hashtags.match_mode == MatchMode.OR
    assert cluster_query.sort_direction == SortDirection.DESC
    assert cluster_query.page == 1

    assert posts_query.hashtags.values == []
    assert posts_query.hashtags.match_mode == MatchMode.OR
    assert posts_query.page == 1


def test_hashtag_selection_and_toggle_resets_pagination() -> None:
    state = InsightsState(cluster_page=3, posts_page=4)

    state.set_selected_hashtags(["#AI", "python", "ai"])
    assert state.selected_hashtags == ["ai", "python"]
    assert state.cluster_page == 1
    assert state.posts_page == 1

    state.next_cluster_page()
    state.next_posts_page()
    toggled = state.toggle_hashtag("#AI")
    assert toggled == ["python"]
    assert state.cluster_page == 1
    assert state.posts_page == 1

    toggled = state.toggle_hashtag("llm")
    assert toggled == ["python", "llm"]


def test_match_mode_and_sort_toggles() -> None:
    state = InsightsState(cluster_page=2, posts_page=2)

    assert state.toggle_match_mode() == MatchMode.AND
    assert state.cluster_page == 1
    assert state.posts_page == 1
    assert state.build_posts_query().hashtags.match_mode == MatchMode.AND

    assert state.toggle_cluster_sort_direction() == SortDirection.ASC
    assert state.build_cluster_query().sort_direction == SortDirection.ASC

    assert state.toggle_posts_sort_direction() == SortDirection.ASC
    assert state.build_posts_query().sort_direction == SortDirection.ASC


def test_cluster_and_posts_pagination() -> None:
    state = InsightsState(cluster_limit=10, posts_limit=5)

    assert not state.can_go_prev_clusters()
    assert not state.prev_cluster_page()
    assert not state.can_go_next_clusters(9)
    assert state.can_go_next_clusters(10)

    state.next_cluster_page()
    assert state.cluster_page == 2
    assert state.can_go_prev_clusters()
    assert state.prev_cluster_page()
    assert state.cluster_page == 1

    assert not state.can_go_prev_posts()
    assert not state.prev_posts_page()
    assert state.can_go_next_posts(5)
    state.next_posts_page()
    assert state.posts_page == 2
    assert state.prev_posts_page()
    assert state.posts_page == 1


def test_build_cluster_posts_query_normalizes_key() -> None:
    state = InsightsState()
    query = state.build_cluster_posts_query("#GenAI")
    assert query.hashtags.values == ["genai"]
    assert query.hashtags.match_mode == MatchMode.OR


def test_build_updated_post() -> None:
    state = InsightsState()
    assert state.build_updated_post("anything") is None

    post = _make_post("Old body")
    state.active_post = post
    updated = state.build_updated_post("  New body  ")
    assert updated is not None
    assert updated.body == "New body"
    assert state.active_post == updated

    with pytest.raises(ValueError, match="empty"):
        state.build_updated_post("   ")


def test_cluster_size_tier() -> None:
    assert cluster_size_tier(5, 5, 5) == "md"
    assert cluster_size_tier(1, 1, 10) == "sm"
    assert cluster_size_tier(5, 1, 10) == "md"
    assert cluster_size_tier(9, 1, 10) == "lg"
