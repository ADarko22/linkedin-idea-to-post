import re
import unicodedata
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Literal

from linkedin_idea_to_post.domain.drafting import Draft
from linkedin_idea_to_post.domain.post import (
    Post,
    PostOrigin,
    PostStatus,
    count_words,
)

_HASHTAG_REGEX = re.compile(r"(?<![^\s.,;!?)(])#([^\W\d_]\w*)(?=[\s.,;!?)(]|$)")


def _build_unicode_maps() -> tuple[dict[str, str], dict[str, str]]:
    bold_map: dict[str, str] = {}
    italic_map: dict[str, str] = {}
    for offset in range(26):
        upper = chr(ord("A") + offset)
        lower = chr(ord("a") + offset)
        bold_map[upper] = chr(0x1D5D4 + offset)
        bold_map[lower] = chr(0x1D5EE + offset)
        italic_map[upper] = chr(0x1D608 + offset)
        italic_map[lower] = chr(0x1D622 + offset)
    for offset in range(10):
        digit = chr(ord("0") + offset)
        bold_map[digit] = chr(0x1D7EC + offset)
    return bold_map, italic_map


_BOLD_MAP, _ITALIC_MAP = _build_unicode_maps()
_REVERSE_STYLE_MAP: dict[str, str] = {
    **{v: k for k, v in _BOLD_MAP.items()},
    **{v: k for k, v in _ITALIC_MAP.items()},
}


def _to_plain_ascii_if_styled(ch: str) -> str:
    if ch in _REVERSE_STYLE_MAP:
        return _REVERSE_STYLE_MAP[ch]
    if ord(ch) >= 0x1D400:
        nfkd = unicodedata.normalize("NFKD", ch)
        if len(nfkd) == 1 and nfkd.isascii() and nfkd.isalnum():
            return nfkd
    return ch


def to_unicode_bold(text: str) -> str:
    return "".join(_BOLD_MAP.get(_to_plain_ascii_if_styled(ch), ch) for ch in text)


def to_unicode_italic(text: str) -> str:
    return "".join(_ITALIC_MAP.get(_to_plain_ascii_if_styled(ch), ch) for ch in text)


def toggle_unicode_style(text: str, style: Literal["bold", "italic"]) -> str:
    target_map = _BOLD_MAP if style == "bold" else _ITALIC_MAP
    mappable = [ch for ch in text if _to_plain_ascii_if_styled(ch) in target_map]
    if mappable and all(ch in target_map.values() for ch in mappable):
        return "".join(_to_plain_ascii_if_styled(ch) for ch in text)
    return "".join(target_map.get(_to_plain_ascii_if_styled(ch), ch) for ch in text)


def sanitize_body(raw_body: str) -> str:
    """Normalize Unicode look-alikes (NFKD) and strip CSV quote/spacing artifacts for search & embeddings."""
    if not raw_body:
        return ""

    normalized = unicodedata.normalize("NFKD", raw_body)
    cleaned = normalized.replace('""', '"').strip()

    processed_lines: list[str] = []
    for line in cleaned.splitlines():
        line = line.strip()
        line = re.sub(r'^["“”]+', "", line).strip()
        line = re.sub(r'["“”]+$', "", line).strip()
        if line:
            processed_lines.append(line)

    return "\n".join(processed_lines)


def extract_hashtags(raw_body: str) -> set[str]:
    normalized = unicodedata.normalize("NFKD", raw_body)
    hashtags = _HASHTAG_REGEX.findall(normalized)
    return {hashtag.lower() for hashtag in hashtags}


def post_from_draft(
    draft: Draft,
    body_override: str | None = None,
    origin: PostOrigin = PostOrigin.AI_DRAFT,
    status: PostStatus = PostStatus.DRAFT,
    timestamp_provider: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> Post:
    """Convert a Draft (optionally edited in the UI) into a new Post entity."""
    content = body_override if body_override is not None else draft.generated_content
    now = timestamp_provider().astimezone(UTC)
    return Post(
        id=uuid.uuid4(),
        url=None,
        body=content,
        word_count=count_words(content),
        hashtags=extract_hashtags(content),
        origin=origin,
        status=status,
        created_at=now,
        updated_at=now,
    )
