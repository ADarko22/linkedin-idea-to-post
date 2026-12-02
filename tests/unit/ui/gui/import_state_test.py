from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from linkedin_idea_to_post.domain.post import Post, PostOrigin, PostStatus
from linkedin_idea_to_post.ui.gui.import_state import ImportState
from linkedin_idea_to_post.use_case.linkedin_ingestion.model import (
    CsvImporterPrepareResult,
)


def _make_post(idx: int) -> Post:
    return Post(
        id=UUID(int=idx),
        url=None,
        body=f"Post body {idx}",
        hashtags=set(),
        origin=PostOrigin.HUMAN,
        status=PostStatus.PUBLISHED,
        created_at=datetime(2026, 3, 15, 14, 30, tzinfo=UTC),
        updated_at=datetime(2026, 3, 15, 14, 30, tzinfo=UTC),
    )


def test_import_state_selection_upload_buffer_and_reset() -> None:
    posts = [_make_post(1), _make_post(2), _make_post(3)]
    res = CsvImporterPrepareResult(posts=posts, parsing_errors=[], mapping_errors=[])

    state = ImportState()
    assert state.selected_posts() == []
    state.select_all()
    assert state.selected_posts() == []
    state.toggle(0, True)
    assert state.selected_indices == set()

    state.set_uploaded("Shares.csv", "Date,ShareLink,ShareCommentary\n")
    assert state.uploaded_filename == "Shares.csv"
    assert state.uploaded_csv_text == "Date,ShareLink,ShareCommentary\n"
    state.clear_upload()
    assert state.uploaded_filename is None
    assert state.uploaded_csv_text is None
    state.set_uploaded("Shares.csv", "Date,ShareLink,ShareCommentary\n")

    state.set_prepared(res)
    assert state.selected_indices == {0, 1, 2}
    assert state.selected_posts() == posts

    state.toggle(1, False)
    assert state.selected_posts() == [posts[0], posts[2]]
    state.toggle(1, True)
    assert state.selected_posts() == posts
    state.toggle(99, True)
    assert state.selected_indices == {0, 1, 2}

    state.select_none()
    assert state.selected_posts() == []

    state.select_all()
    assert state.selected_posts() == posts

    state.reset()
    assert state.prepared is None
    assert state.selected_posts() == []
    assert state.uploaded_filename is None
    assert state.uploaded_csv_text is None
