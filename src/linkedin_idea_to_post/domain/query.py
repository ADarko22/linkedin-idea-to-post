from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum

from pydantic import BaseModel, Field


class MatchMode(StrEnum):
    OR = "or"
    AND = "and"


class SortDirection(StrEnum):
    ASC = "asc"
    DESC = "desc"


class PostSortField(StrEnum):
    CREATED_AT = "created_at"
    UPDATED_AT = "updated_at"
    WORD_COUNT = "word_count"


class ClusterSortField(StrEnum):
    COUNT = "count"
    LABEL = "label"


class MultiValueFilter[T](BaseModel):
    values: list[T] = Field(default_factory=list)
    match_mode: MatchMode = MatchMode.OR

    @property
    def is_empty(self) -> bool:
        return len(self.values) == 0


def normalize_hashtag(raw: str) -> str:
    return raw.strip().lstrip("#").lower()


def normalize_hashtags(tags: Iterable[str]) -> list[str]:
    normalized = [normalize_hashtag(tag) for tag in tags]
    return list(dict.fromkeys(tag for tag in normalized if tag))
