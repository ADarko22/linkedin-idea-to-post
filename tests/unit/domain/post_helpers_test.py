import pytest

from linkedin_idea_to_post.domain.drafting import Draft
from linkedin_idea_to_post.domain.post import PostOrigin, PostStatus, count_words
from linkedin_idea_to_post.domain.post_helpers import (
    extract_hashtags,
    markdown_to_unicode,
    post_from_draft,
    sanitize_body,
    to_unicode_bold,
    to_unicode_italic,
    toggle_unicode_style,
)


###############################################################################################################
# Extract hashtags
@pytest.mark.parametrize(
    "raw_body, expected_hashtags_set",
    [
        ("#python", {"python"}),
        (
            "#python #coding,#pytest;#unit_test",
            {"python", "coding", "pytest", "unit_test"},
        ),
        (
            """
                            Some formatted text.
                            With some valid and invalid hashtags. #python.#coding #unit-test #unit_test
                            """,
            {"python", "coding", "unit_test"},
        ),
        ("no hashtags", set()),
        (
            "not/#hashtags #1 #100 #b2b!#Python #PYTHON? #LoveCoding!",
            {"b2b", "python", "lovecoding"},
        ),
        ("#Python #PYTHON? #python!", {"python"}),
    ],
)
def test_extract_hashtags(raw_body: str, expected_hashtags_set: set[str]) -> None:
    assert extract_hashtags(raw_body) == expected_hashtags_set


@pytest.mark.parametrize(
    "raw_body, expected_count",
    [
        ("", 0),
        ("   \n\t  ", 0),
        ("Hello world", 2),
        ("One  two\nthree\t#four", 4),
    ],
)
def test_count_words(raw_body: str, expected_count: int) -> None:
    assert count_words(raw_body) == expected_count


def test_post_from_draft_computes_word_count_and_respects_override() -> None:
    draft = Draft(idea="idea", generated_content="First draft body #ai")
    post = post_from_draft(draft, status=PostStatus.DRAFT)
    assert post.origin == PostOrigin.AI_DRAFT
    assert post.word_count == 4
    assert post.hashtags == {"ai"}

    edited = post_from_draft(
        draft,
        status=PostStatus.PUBLISHED,
        body_override="Short edited post",
    )
    assert edited.origin == PostOrigin.AI_DRAFT
    assert edited.word_count == 3
    assert edited.hashtags == set()


def test_sanitize_body_normalizes_unicode_and_strips_quotes() -> None:
    assert sanitize_body("") == ""
    assert sanitize_body(" 1. 𝘾𝙤𝙢𝙥𝙡𝙚𝙭𝙞𝙩𝙮") == "1. Complexity"
    assert (
        sanitize_body('""📖 𝙪𝙣𝙞𝙣𝙩𝙚𝙣𝙙𝙚𝙙 𝙘𝙤𝙣𝙨𝙚𝙦𝙪𝙚𝙣𝙘𝙚𝙨""\n\n  "Next line"  ')
        == "📖 unintended consequences\nNext line"
    )


def test_unicode_bold_italic_and_toggle() -> None:
    bold = to_unicode_bold("Hello 2026 📖")
    assert bold == "𝗛𝗲𝗹𝗹𝗼 𝟮𝟬𝟮𝟲 📖"
    assert sanitize_body(bold) == "Hello 2026 📖"

    italic = to_unicode_italic("Hello!")
    assert italic == "𝘏𝘦𝘭𝘭𝘰!"
    assert sanitize_body(italic) == "Hello!"

    # Toggling twice restores plain ASCII
    assert toggle_unicode_style("Hello", "bold") == "𝗛𝗲𝗹𝗹𝗼"
    assert toggle_unicode_style("𝗛𝗲𝗹𝗹𝗼", "bold") == "Hello"
    assert toggle_unicode_style("Hello", "italic") == "𝘏𝘦𝘭𝘭𝘰"
    assert toggle_unicode_style("𝘏𝘦𝘭𝘭𝘰", "italic") == "Hello"
    # Combining bold and italic toggles both independently
    assert toggle_unicode_style("𝗛𝗲𝗹𝗹𝗼", "italic") == "𝙃𝙚𝙡𝙡𝙤"
    assert toggle_unicode_style("𝘏𝘦𝘭𝘭𝘰", "bold") == "𝙃𝙚𝙡𝙡𝙤"
    assert toggle_unicode_style("𝙃𝙚𝙡𝙡𝙤", "bold") == "𝘏𝘦𝘭𝘭𝘰"
    assert toggle_unicode_style("𝙃𝙚𝙡𝙡𝙤", "italic") == "𝗛𝗲𝗹𝗹𝗼"
    assert sanitize_body("𝙃𝙚𝙡𝙡𝙤") == "Hello"


def test_extract_hashtags_handles_unicode_styled_tags() -> None:
    assert extract_hashtags("Check #𝗽𝘆𝘁𝗵𝗼𝗻 and #𝘈𝘐!") == {"python", "ai"}


def test_markdown_to_unicode_converts_stray_markdown_safely() -> None:
    raw = (
        "## Key Takeaway\n\n"
        "Use **clean hooks**, *subtle emphasis*, and ***bold italic***.\n"
        "Read [the docs](https://example.com/some_path) and keep snake_case_var intact.\n"
        "#python #ai"
    )
    converted = markdown_to_unicode(raw)
    assert converted == (
        "𝗞𝗲𝘆 𝗧𝗮𝗸𝗲𝗮𝘄𝗮𝘆\n\n"
        "Use 𝗰𝗹𝗲𝗮𝗻 𝗵𝗼𝗼𝗸𝘀, 𝘴𝘶𝘣𝘵𝘭𝘦 𝘦𝘮𝘱𝘩𝘢𝘴𝘪𝘴, and 𝙗𝙤𝙡𝙙 𝙞𝙩𝙖𝙡𝙞𝙘.\n"
        "Read the docs (https://example.com/some_path) and keep snake_case_var intact.\n"
        "#python #ai"
    )
