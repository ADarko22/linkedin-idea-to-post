from typing import Protocol
from uuid import UUID

from pydantic import BaseModel, Field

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
    sort_by: PostSortField = PostSortField.CREATED_AT
    sort_direction: SortDirection = SortDirection.DESC
    limit: int = DEFAULT_PAGE_SIZE
    page: int = 1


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
