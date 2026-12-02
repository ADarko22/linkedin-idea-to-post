from __future__ import annotations

import asyncio
import html
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal

from linkedin_idea_to_post.domain.post import (
    Post,
    PostOrigin,
    PostStatus,
)
from linkedin_idea_to_post.domain.post_helpers import (
    apply_post_body_edit as apply_post_body_edit,  # Compatibility re-export for GUI callers until Track 2 split.
)
from linkedin_idea_to_post.domain.post_helpers import (
    split_body_urls,
    toggle_unicode_style,
)
from linkedin_idea_to_post.domain.query import PostSortField, SortDirection


async def run_blocking[T](fn: Callable[[], T]) -> T:
    """Run synchronous I/O, embedding, or CrewAI calls off the event loop."""
    return await asyncio.to_thread(fn)


def render_formatted_body_html(body: str) -> str:
    """Render LinkedIn-formatted plain text as safe HTML with clickable links."""
    parts: list[str] = []
    for is_url, segment in split_body_urls(body):
        escaped = html.escape(segment, quote=True)
        if is_url:
            parts.append(
                f'<a href="{escaped}" target="_blank" '
                f'rel="noopener noreferrer" class="li2p-link">{escaped}</a>'
            )
        else:
            parts.append(escaped)
    return "".join(parts)


def apply_unicode_style_to_selection(
    text: str,
    start: int,
    end: int,
    style: Literal["bold", "italic"],
) -> tuple[str, int, int]:
    """Toggle Unicode bold/italic on [start:end] and return (new_text, new_start, new_end)."""
    length = len(text)
    clamped_start = max(0, min(start, length))
    clamped_end = max(0, min(end, length))
    if clamped_start >= clamped_end:
        return text, clamped_start, clamped_end
    transformed = toggle_unicode_style(text[clamped_start:clamped_end], style)
    new_text = f"{text[:clamped_start]}{transformed}{text[clamped_end:]}"
    return new_text, clamped_start, clamped_start + len(transformed)


def post_short_preview(post: Post, max_chars: int = 90) -> str:
    """Compact single-line preview from post body (since Post has no title)."""
    collapsed = " ".join(post.body.split())
    if len(collapsed) <= max_chars:
        return collapsed
    return f"{collapsed[: max_chars - 1].rstrip()}…"


def format_hashtags(post: Post) -> str:
    if not post.hashtags:
        return ""
    return " ".join(
        tag if tag.startswith("#") else f"#{tag}" for tag in sorted(post.hashtags)
    )


def format_word_count(post: Post, *, compact: bool = True) -> str:
    if compact:
        return f"{post.word_count}w"
    unit = "word" if post.word_count == 1 else "words"
    return f"{post.word_count} {unit}"


def parse_filter_date(raw: str | None, *, end_of_day: bool = False) -> datetime | None:
    text = (raw or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        return None
    if end_of_day:
        return parsed.replace(
            hour=23, minute=59, second=59, microsecond=999999, tzinfo=UTC
        )
    return parsed.replace(tzinfo=UTC)


@dataclass
class PostFilterValues:
    origins: list[PostOrigin] = field(default_factory=list)
    statuses: list[PostStatus] = field(default_factory=list)
    date_from: str = ""
    date_to: str = ""

    @property
    def has_active(self) -> bool:
        return bool(
            self.origins
            or self.statuses
            or self.date_from.strip()
            or self.date_to.strip()
        )

    @property
    def has_date_filter(self) -> bool:
        return bool(self.date_from.strip() or self.date_to.strip())

    @property
    def has_origin_status_filter(self) -> bool:
        return bool(self.origins or self.statuses)


def toggle_post_sort(
    current_by: PostSortField,
    current_dir: SortDirection,
    target_by: PostSortField,
) -> tuple[PostSortField, SortDirection]:
    if current_by == target_by:
        next_dir = (
            SortDirection.ASC
            if current_dir == SortDirection.DESC
            else SortDirection.DESC
        )
        return target_by, next_dir
    return target_by, SortDirection.DESC
