from __future__ import annotations

from dataclasses import dataclass, field

from linkedin_idea_to_post.domain.post import Post, PostOrigin, PostStatus
from linkedin_idea_to_post.domain.query import (
    MatchMode,
    MultiValueFilter,
    PostSortField,
    SortDirection,
)
from linkedin_idea_to_post.domain.storage import PostGetQuery
from linkedin_idea_to_post.ui.gui.helpers import (
    PostFilterValues,
    apply_post_body_edit,
    parse_filter_date,
    toggle_post_sort,
)

DEFAULT_PAGE_SIZE = 20
MIN_PAGE_SIZE = 1
MAX_PAGE_SIZE = 200


@dataclass
class PostsState:
    limit: int = DEFAULT_PAGE_SIZE
    page: int = 1
    search_term: str = ""
    filters: PostFilterValues = field(default_factory=PostFilterValues)
    hashtags: MultiValueFilter[str] = field(default_factory=MultiValueFilter)
    sort_by: PostSortField = PostSortField.CREATED_AT
    sort_direction: SortDirection = SortDirection.DESC
    active_post: Post | None = None

    @property
    def origins(self) -> list[str]:
        return [o.value for o in self.filters.origins]

    @origins.setter
    def origins(self, values: list[str]) -> None:
        self.filters.origins = [PostOrigin(v) for v in values]

    @property
    def statuses(self) -> list[str]:
        return [s.value for s in self.filters.statuses]

    @statuses.setter
    def statuses(self, values: list[str]) -> None:
        self.filters.statuses = [PostStatus(v) for v in values]

    def set_limit(self, raw_limit: int | float | None) -> int:
        self.limit = max(MIN_PAGE_SIZE, int(raw_limit or DEFAULT_PAGE_SIZE))
        return self.limit

    def reset_page(self) -> None:
        self.page = 1

    def can_go_prev(self) -> bool:
        return self.page > 1

    def can_go_next(self, visible_count: int) -> bool:
        return visible_count >= self.limit

    def prev_page(self) -> bool:
        if self.page <= 1:
            return False
        self.page -= 1
        return True

    def next_page(self) -> None:
        self.page += 1

    def toggle_sort(self, field: PostSortField) -> tuple[PostSortField, SortDirection]:
        self.sort_by, self.sort_direction = toggle_post_sort(
            self.sort_by, self.sort_direction, field
        )
        self.reset_page()
        return self.sort_by, self.sort_direction

    def set_hashtag_selected(self, hashtag: str, selected: bool) -> None:
        current = list(self.hashtags.values)
        if selected and hashtag not in current:
            current.append(hashtag)
        elif not selected and hashtag in current:
            current.remove(hashtag)
        self.hashtags = MultiValueFilter(
            values=current,
            match_mode=self.hashtags.match_mode,
        )
        self.reset_page()

    def set_hashtag_match_mode(self, match_mode: MatchMode) -> None:
        if self.hashtags.match_mode == match_mode:
            return
        self.hashtags = MultiValueFilter(
            values=list(self.hashtags.values),
            match_mode=match_mode,
        )
        self.reset_page()

    def clear_hashtags(self) -> None:
        if not self.hashtags.values:
            return
        self.hashtags = MultiValueFilter(
            values=[],
            match_mode=self.hashtags.match_mode,
        )
        self.reset_page()

    def build_query(self) -> PostGetQuery:
        return PostGetQuery(
            origins=list(self.filters.origins),
            statuses=list(self.filters.statuses),
            hashtags=self.hashtags,
            created_from=parse_filter_date(self.filters.date_from),
            created_to=parse_filter_date(self.filters.date_to, end_of_day=True),
            sort_by=self.sort_by,
            sort_direction=self.sort_direction,
            limit=self.limit,
            page=self.page,
        )

    def filter_posts(self, posts: list[Post]) -> list[Post]:
        needle = self.search_term.strip().lower()
        if not needle:
            return posts
        return [
            p
            for p in posts
            if needle in p.body.lower()
            or any(needle in tag.lower() for tag in p.hashtags)
        ]

    def build_updated_post(self, raw_body: str) -> Post | None:
        if self.active_post is None:
            return None
        return apply_post_body_edit(self.active_post, raw_body)
