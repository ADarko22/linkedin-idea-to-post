from __future__ import annotations

import asyncio
import html
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal, TypeVar

from linkedin_idea_to_post.domain.post import (
    Post,
    PostOrigin,
    PostStatus,
    count_words,
)
from linkedin_idea_to_post.domain.post_helpers import (
    extract_hashtags,
    toggle_unicode_style,
)

T = TypeVar("T")

_URL_PATTERN = re.compile(r"https?://[^\s<>\"')\]]+")


async def run_blocking[T](fn: Callable[[], T]) -> T:
    """Run synchronous I/O, embedding, or CrewAI calls off the event loop."""
    return await asyncio.to_thread(fn)


def render_formatted_body_html(body: str) -> str:
    """Render LinkedIn-formatted plain text as safe HTML with clickable links."""
    parts: list[str] = []
    last_end = 0
    for match in _URL_PATTERN.finditer(body):
        start, end = match.span()
        if start > last_end:
            parts.append(html.escape(body[last_end:start], quote=True))
        url = match.group(0).rstrip(".,;:!?")
        trailing = match.group(0)[len(url) :]
        escaped_url = html.escape(url, quote=True)
        parts.append(
            f'<a href="{escaped_url}" target="_blank" '
            f'rel="noopener noreferrer" class="li2p-link">{escaped_url}</a>'
        )
        if trailing:
            parts.append(html.escape(trailing, quote=True))
        last_end = end
    if last_end < len(body):
        parts.append(html.escape(body[last_end:], quote=True))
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


def apply_post_body_edit(post: Post, raw_body: str) -> Post:
    body = raw_body.strip()
    if not body:
        raise ValueError("Post content cannot be empty.")
    post_origin = (
        PostOrigin.AI_EDIT if post.origin == PostOrigin.AI_DRAFT else post.origin
    )
    return post.model_copy(
        update={
            "body": body,
            "hashtags": extract_hashtags(body),
            "word_count": count_words(body),
            "origin": post_origin,
            "updated_at": datetime.now(UTC),
        }
    )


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
