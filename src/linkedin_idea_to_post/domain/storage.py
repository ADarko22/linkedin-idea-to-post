from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, field_validator

from linkedin_idea_to_post.domain.insights import ClusterQuery, TopicCluster
from linkedin_idea_to_post.domain.post import (
    Post,
    PostEmbedding,
    PostOrigin,
    PostStatus,
)
from linkedin_idea_to_post.domain.query import (
    MultiValueFilter,
    PostSortField,
    SortDirection,
)

DEFAULT_PAGE_SIZE = 50


class PostGetQuery(BaseModel):
    origins: list[PostOrigin] = Field(default_factory=list)
    statuses: list[PostStatus] = Field(default_factory=list)
    hashtags: MultiValueFilter[str] = Field(default_factory=MultiValueFilter)
    created_from: AwareDatetime | None = None
    created_to: AwareDatetime | None = None
    sort_by: PostSortField = PostSortField.CREATED_AT
    sort_direction: SortDirection = SortDirection.DESC
    limit: int = DEFAULT_PAGE_SIZE
    page: int = 1

    @field_validator("created_from", "created_to", mode="after")
    @classmethod
    def _normalize_dates_to_utc(cls, value: datetime | None) -> datetime | None:
        return value.astimezone(UTC) if value is not None else None


class PostStorage(Protocol):
    def save(self, post: Post) -> None: ...

    def delete(self, post_id: UUID) -> None: ...

    def get(self, post_id: UUID) -> Post | None: ...

    def get_all(self, query: PostGetQuery) -> list[Post]: ...

    def get_hashtag_clusters(self, query: ClusterQuery) -> list[TopicCluster]: ...


class PostEmbeddingStorage(Protocol):
    def save(self, post_embedding: PostEmbedding) -> None: ...

    def delete(self, post_id: UUID) -> None: ...

    def get(self, post_id: UUID) -> PostEmbedding | None: ...
