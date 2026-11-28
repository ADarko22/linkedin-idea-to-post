from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from linkedin_idea_to_post.domain.post import Post, PostOrigin, PostStatus
from linkedin_idea_to_post.ui.gui.components import (
    format_created_at,
    format_post_badge,
    status_badge_color,
)
from linkedin_idea_to_post.ui.gui.helpers import (
    apply_unicode_style_to_selection,
    format_hashtags,
    format_word_count,
    post_short_preview,
    render_formatted_body_html,
)


def _make_post(
    *,
    body: str = "Hello LinkedIn world",
    hashtags: set[str] | None = None,
    origin: PostOrigin = PostOrigin.HUMAN,
    status: PostStatus = PostStatus.PUBLISHED,
) -> Post:
    return Post(
        id=UUID(int=1),
        url=None,
        body=body,
        hashtags=hashtags if hashtags is not None else set(),
        origin=origin,
        status=status,
        created_at=datetime(2026, 3, 15, 14, 30, tzinfo=UTC),
        updated_at=datetime(2026, 3, 15, 14, 30, tzinfo=UTC),
    )


def test_format_created_at_renders_utc_timestamp() -> None:
    post = _make_post()
    assert format_created_at(post) == "2026-03-15 14:30 UTC"


def test_status_badge_color() -> None:
    assert status_badge_color(PostStatus.PUBLISHED) == "positive"
    assert status_badge_color(PostStatus.DRAFT) == "warning"


def test_format_post_badge() -> None:
    assert (
        format_post_badge(PostOrigin.AI_DRAFT, PostStatus.DRAFT) == "AI_DRAFT · DRAFT"
    )


def test_post_short_preview_collapses_whitespace_and_truncates() -> None:
    short = _make_post(body="Line one\n\n   Line two")
    assert post_short_preview(short) == "Line one Line two"

    long_post = _make_post(body="word " * 30)
    preview = post_short_preview(long_post, max_chars=20)
    assert len(preview) <= 20
    assert preview.endswith("…")


def test_format_hashtags_sorts_and_prefixes() -> None:
    post = _make_post(hashtags={"python", "#ai"})
    assert format_hashtags(post) == "#ai #python"
    assert format_hashtags(_make_post(hashtags=set())) == ""


def test_format_word_count() -> None:
    single = _make_post(body="One")
    assert format_word_count(single) == "1w"
    assert format_word_count(single, compact=False) == "1 word"

    multi = _make_post(body="Hello LinkedIn world")
    assert format_word_count(multi) == "3w"
    assert format_word_count(multi, compact=False) == "3 words"


def test_render_formatted_body_html_escapes_html_and_links_urls() -> None:
    body = "🚀 𝗛𝗼𝗼𝗸 <script>alert(1)</script>\nSee https://example.com/a?x=1&y=2."
    rendered = render_formatted_body_html(body)
    assert "<script>" not in rendered
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in rendered
    assert (
        '<a href="https://example.com/a?x=1&amp;y=2" target="_blank" '
        'rel="noopener noreferrer" class="li2p-link">'
        "https://example.com/a?x=1&amp;y=2</a>."
    ) in rendered


def test_apply_unicode_style_to_selection_toggles_and_updates_range() -> None:
    new_text, start, end = apply_unicode_style_to_selection(
        "Hello LinkedIn world", 6, 14, "bold"
    )
    assert new_text == "Hello 𝗟𝗶𝗻𝗸𝗲𝗱𝗜𝗻 world"
    assert (start, end) == (6, 14)

    toggled_back, start2, end2 = apply_unicode_style_to_selection(
        new_text, start, end, "bold"
    )
    assert toggled_back == "Hello LinkedIn world"
    assert (start2, end2) == (6, 14)

    unchanged, s0, e0 = apply_unicode_style_to_selection("Hello", 2, 2, "italic")
    assert unchanged == "Hello"
    assert (s0, e0) == (2, 2)


def test_utf16_offset_accounts_for_non_bmp_unicode() -> None:
    from linkedin_idea_to_post.ui.gui.components import (
        _find_textarea_js,
        _utf16_offset,
    )

    # "🚀 " has 1 emoji (2 UTF-16 code units) + 1 space (1 UTF-16 code unit) = 3 UTF-16 units
    text = "🚀 𝗛𝗲𝗹𝗹𝗼 world"
    assert _utf16_offset(text, 2) == 3
    # "🚀 𝗛𝗲𝗹𝗹𝗼" has 1 emoji (2) + space (1) + 5 bold chars (10) = 13 UTF-16 units
    assert _utf16_offset(text, 7) == 13

    js = _find_textarea_js(42)
    assert "qRef" in js
    assert "c42" in js


def test_toggle_post_sort_switches_field_and_direction() -> None:
    from linkedin_idea_to_post.domain.query import PostSortField, SortDirection
    from linkedin_idea_to_post.ui.gui.helpers import toggle_post_sort

    by, direction = toggle_post_sort(
        PostSortField.CREATED_AT, SortDirection.DESC, PostSortField.CREATED_AT
    )
    assert (by, direction) == (PostSortField.CREATED_AT, SortDirection.ASC)

    by2, direction2 = toggle_post_sort(by, direction, PostSortField.WORD_COUNT)
    assert (by2, direction2) == (PostSortField.WORD_COUNT, SortDirection.DESC)


def test_sort_and_filter_posts_applies_filters_and_sorting() -> None:
    from datetime import UTC, datetime
    from uuid import uuid4

    from linkedin_idea_to_post.domain.post import Post, PostOrigin, PostStatus
    from linkedin_idea_to_post.domain.query import PostSortField, SortDirection
    from linkedin_idea_to_post.ui.gui.helpers import (
        PostFilterValues,
        sort_and_filter_posts,
    )

    p1 = Post(
        id=uuid4(),
        url=None,
        body="Short post",
        hashtags=set(),
        origin=PostOrigin.HUMAN,
        status=PostStatus.PUBLISHED,
        created_at=datetime(2026, 1, 10, tzinfo=UTC),
        updated_at=datetime(2026, 1, 10, tzinfo=UTC),
    )
    p2 = Post(
        id=uuid4(),
        url=None,
        body="Much longer post with several words here",
        hashtags=set(),
        origin=PostOrigin.AI_DRAFT,
        status=PostStatus.DRAFT,
        created_at=datetime(2026, 2, 10, tzinfo=UTC),
        updated_at=datetime(2026, 2, 10, tzinfo=UTC),
    )

    filtered = sort_and_filter_posts(
        [p1, p2],
        filters=PostFilterValues(origins=[PostOrigin.AI_DRAFT]),
    )
    assert filtered == [p2]

    sorted_by_words = sort_and_filter_posts(
        [p1, p2],
        filters=PostFilterValues(),
        sort_by=PostSortField.WORD_COUNT,
        sort_direction=SortDirection.ASC,
    )
    assert sorted_by_words == [p1, p2]
