import pytest

from linkedin_idea_to_post.domain.drafting import Draft
from linkedin_idea_to_post.domain.post import PostOrigin, PostStatus, count_words
from linkedin_idea_to_post.domain.post_helpers import (
    extract_hashtags,
    post_from_draft,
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
