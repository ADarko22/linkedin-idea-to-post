from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

from linkedin_idea_to_post.domain.query import (
    ClusterSortField,
    MultiValueFilter,
    SortDirection,
)

DEFAULT_CLUSTER_PAGE_SIZE = 20


class ClusterMode(StrEnum):
    HASHTAG = "hashtag"
    SEMANTIC = "semantic"
    FULL_TEXT = "full_text"
    HYBRID = "hybrid"


class TopicCluster(BaseModel):
    key: str
    label: str
    count: int
    mode: ClusterMode = ClusterMode.HASHTAG
    score: float | None = None


class ClusterQuery(BaseModel):
    mode: ClusterMode = ClusterMode.HASHTAG
    hashtags: MultiValueFilter[str] = Field(default_factory=MultiValueFilter)
    sort_by: ClusterSortField = ClusterSortField.COUNT
    sort_direction: SortDirection = SortDirection.DESC
    limit: int = DEFAULT_CLUSTER_PAGE_SIZE
    page: int = 1
