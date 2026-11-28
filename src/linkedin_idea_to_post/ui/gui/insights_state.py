from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from linkedin_idea_to_post.domain.insights import (
    ClusterMode,
    ClusterQuery,
    TopicCluster,
)
from linkedin_idea_to_post.domain.post import Post, PostOrigin, count_words
from linkedin_idea_to_post.domain.post_helpers import extract_hashtags
from linkedin_idea_to_post.domain.query import (
    ClusterSortField,
    MatchMode,
    MultiValueFilter,
    PostSortField,
    SortDirection,
    normalize_hashtag,
    normalize_hashtags,
)
from linkedin_idea_to_post.domain.storage import PostGetQuery

DEFAULT_CLUSTER_PAGE_SIZE = 18
DEFAULT_POSTS_PAGE_SIZE = 20


@dataclass
class InsightsState:
    mode: ClusterMode = ClusterMode.HASHTAG
    selected_hashtags: list[str] = field(default_factory=list)
    match_mode: MatchMode = MatchMode.OR
    cluster_sort_by: ClusterSortField = ClusterSortField.COUNT
    cluster_sort_direction: SortDirection = SortDirection.DESC
    cluster_limit: int = DEFAULT_CLUSTER_PAGE_SIZE
    cluster_page: int = 1
    posts_sort_by: PostSortField = PostSortField.CREATED_AT
    posts_sort_direction: SortDirection = SortDirection.DESC
    posts_limit: int = DEFAULT_POSTS_PAGE_SIZE
    posts_page: int = 1
    active_cluster: TopicCluster | None = None
    active_post: Post | None = None

    def set_mode(self, mode: ClusterMode) -> None:
        self.mode = mode
        self.cluster_page = 1

    def set_selected_hashtags(self, tags: list[str]) -> None:
        self.selected_hashtags = normalize_hashtags(tags)
        self.cluster_page = 1
        self.posts_page = 1

    def toggle_hashtag(self, tag: str) -> list[str]:
        normalized = normalize_hashtag(tag)
        if not normalized:
            return list(self.selected_hashtags)
        if normalized in self.selected_hashtags:
            self.selected_hashtags = [
                item for item in self.selected_hashtags if item != normalized
            ]
        else:
            self.selected_hashtags = [*self.selected_hashtags, normalized]
        self.cluster_page = 1
        self.posts_page = 1
        return list(self.selected_hashtags)

    def toggle_match_mode(self) -> MatchMode:
        self.match_mode = (
            MatchMode.AND if self.match_mode == MatchMode.OR else MatchMode.OR
        )
        self.cluster_page = 1
        self.posts_page = 1
        return self.match_mode

    def toggle_cluster_sort_direction(self) -> SortDirection:
        self.cluster_sort_direction = (
            SortDirection.ASC
            if self.cluster_sort_direction == SortDirection.DESC
            else SortDirection.DESC
        )
        self.cluster_page = 1
        return self.cluster_sort_direction

    def toggle_posts_sort_direction(self) -> SortDirection:
        self.posts_sort_direction = (
            SortDirection.ASC
            if self.posts_sort_direction == SortDirection.DESC
            else SortDirection.DESC
        )
        self.posts_page = 1
        return self.posts_sort_direction

    def can_go_prev_clusters(self) -> bool:
        return self.cluster_page > 1

    def can_go_next_clusters(self, current_result_count: int) -> bool:
        return current_result_count >= self.cluster_limit

    def prev_cluster_page(self) -> bool:
        if not self.can_go_prev_clusters():
            return False
        self.cluster_page -= 1
        return True

    def next_cluster_page(self) -> None:
        self.cluster_page += 1

    def can_go_prev_posts(self) -> bool:
        return self.posts_page > 1

    def can_go_next_posts(self, current_result_count: int) -> bool:
        return current_result_count >= self.posts_limit

    def prev_posts_page(self) -> bool:
        if not self.can_go_prev_posts():
            return False
        self.posts_page -= 1
        return True

    def next_posts_page(self) -> None:
        self.posts_page += 1

    def build_cluster_query(self) -> ClusterQuery:
        return ClusterQuery(
            mode=self.mode,
            hashtags=MultiValueFilter(
                values=list(self.selected_hashtags),
                match_mode=self.match_mode,
            ),
            sort_by=self.cluster_sort_by,
            sort_direction=self.cluster_sort_direction,
            limit=self.cluster_limit,
            page=self.cluster_page,
        )

    def build_posts_query(self) -> PostGetQuery:
        return PostGetQuery(
            hashtags=MultiValueFilter(
                values=list(self.selected_hashtags),
                match_mode=self.match_mode,
            ),
            sort_by=self.posts_sort_by,
            sort_direction=self.posts_sort_direction,
            limit=self.posts_limit,
            page=self.posts_page,
        )

    def build_cluster_posts_query(
        self,
        cluster_key: str,
        *,
        limit: int = 50,
        page: int = 1,
    ) -> PostGetQuery:
        return PostGetQuery(
            hashtags=MultiValueFilter(
                values=[normalize_hashtag(cluster_key)],
                match_mode=MatchMode.OR,
            ),
            sort_by=self.posts_sort_by,
            sort_direction=self.posts_sort_direction,
            limit=limit,
            page=page,
        )

    def build_updated_post(self, raw_body: str) -> Post | None:
        if self.active_post is None:
            return None
        cleaned = raw_body.strip()
        if not cleaned:
            raise ValueError("Post body cannot be empty.")
        post_origin = (
            PostOrigin.AI_EDIT
            if self.active_post.origin == PostOrigin.AI_DRAFT
            else self.active_post.origin
        )
        updated = self.active_post.model_copy(
            update={
                "body": cleaned,
                "word_count": count_words(cleaned),
                "hashtags": extract_hashtags(cleaned),
                "origin": post_origin,
                "updated_at": datetime.now(UTC),
            }
        )
        self.active_post = updated
        return updated
