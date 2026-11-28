from __future__ import annotations

from dataclasses import dataclass, field

from linkedin_idea_to_post.domain.insights import (
    ClusterMode,
    ClusterQuery,
    TopicCluster,
)
from linkedin_idea_to_post.domain.post import Post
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
from linkedin_idea_to_post.ui.gui.helpers import (
    PostFilterValues,
    apply_post_body_edit,
    parse_filter_date,
)

DEFAULT_CLUSTER_PAGE_SIZE = 30
DEFAULT_CLUSTER_POSTS_PAGE_SIZE = 20


@dataclass
class InsightsState:
    mode: ClusterMode = ClusterMode.HASHTAG
    selected_hashtags: list[str] = field(default_factory=list)
    match_mode: MatchMode = MatchMode.OR
    filters: PostFilterValues = field(default_factory=PostFilterValues)
    cluster_sort_by: ClusterSortField = ClusterSortField.COUNT
    cluster_sort_direction: SortDirection = SortDirection.DESC
    cluster_limit: int = DEFAULT_CLUSTER_PAGE_SIZE
    cluster_page: int = 1
    cluster_posts_limit: int = DEFAULT_CLUSTER_POSTS_PAGE_SIZE
    cluster_posts_page: int = 1
    active_cluster: TopicCluster | None = None
    active_post: Post | None = None

    def set_mode(self, mode: ClusterMode) -> None:
        self.mode = mode
        self.cluster_page = 1

    def set_selected_hashtags(self, tags: list[str]) -> None:
        self.selected_hashtags = normalize_hashtags(tags)
        self.cluster_page = 1

    def prune_selected_hashtags(self, available_tags: list[str]) -> list[str]:
        allowed = set(normalize_hashtags(available_tags))
        self.selected_hashtags = [t for t in self.selected_hashtags if t in allowed]
        return list(self.selected_hashtags)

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
        return list(self.selected_hashtags)

    def toggle_match_mode(self) -> MatchMode:
        self.match_mode = (
            MatchMode.AND if self.match_mode == MatchMode.OR else MatchMode.OR
        )
        self.cluster_page = 1
        return self.match_mode

    def toggle_cluster_sort_direction(self) -> SortDirection:
        self.cluster_sort_direction = (
            SortDirection.ASC
            if self.cluster_sort_direction == SortDirection.DESC
            else SortDirection.DESC
        )
        self.cluster_page = 1
        return self.cluster_sort_direction

    def reset_cluster_page(self) -> None:
        self.cluster_page = 1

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

    def reset_cluster_posts_page(self) -> None:
        self.cluster_posts_page = 1

    def can_go_prev_cluster_posts(self) -> bool:
        return self.cluster_posts_page > 1

    def can_go_next_cluster_posts(self, current_result_count: int) -> bool:
        return current_result_count >= self.cluster_posts_limit

    def prev_cluster_posts_page(self) -> bool:
        if not self.can_go_prev_cluster_posts():
            return False
        self.cluster_posts_page -= 1
        return True

    def next_cluster_posts_page(self) -> None:
        self.cluster_posts_page += 1

    def build_cluster_query(self) -> ClusterQuery:
        return ClusterQuery(
            mode=self.mode,
            origins=list(self.filters.origins),
            statuses=list(self.filters.statuses),
            hashtags=MultiValueFilter(
                values=list(self.selected_hashtags),
                match_mode=self.match_mode,
            ),
            created_from=parse_filter_date(self.filters.date_from),
            created_to=parse_filter_date(self.filters.date_to, end_of_day=True),
            sort_by=self.cluster_sort_by,
            sort_direction=self.cluster_sort_direction,
            limit=self.cluster_limit,
            page=self.cluster_page,
        )

    def build_cluster_posts_query(self, cluster_key: str) -> PostGetQuery:
        return PostGetQuery(
            origins=list(self.filters.origins),
            statuses=list(self.filters.statuses),
            hashtags=MultiValueFilter(
                values=[normalize_hashtag(cluster_key)],
                match_mode=MatchMode.OR,
            ),
            created_from=parse_filter_date(self.filters.date_from),
            created_to=parse_filter_date(self.filters.date_to, end_of_day=True),
            sort_by=PostSortField.CREATED_AT,
            sort_direction=SortDirection.DESC,
            limit=self.cluster_posts_limit,
            page=self.cluster_posts_page,
        )

    def build_updated_post(self, raw_body: str) -> Post | None:
        if self.active_post is None:
            return None
        updated = apply_post_body_edit(self.active_post, raw_body)
        self.active_post = updated
        return updated
