from __future__ import annotations

from linkedin_idea_to_post.domain.query import PostSortField, SortDirection
from linkedin_idea_to_post.ui.gui.helpers import (
    apply_unicode_style_to_selection,
    toggle_post_sort,
)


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
    by, direction = toggle_post_sort(
        PostSortField.CREATED_AT, SortDirection.DESC, PostSortField.CREATED_AT
    )
    assert (by, direction) == (PostSortField.CREATED_AT, SortDirection.ASC)

    by2, direction2 = toggle_post_sort(by, direction, PostSortField.WORD_COUNT)
    assert (by2, direction2) == (PostSortField.WORD_COUNT, SortDirection.DESC)
