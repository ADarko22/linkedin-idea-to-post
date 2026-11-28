from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest

from linkedin_idea_to_post.adapters.persistence.database import create_sqlite_connection
from linkedin_idea_to_post.adapters.persistence.sqlite_post_storage import (
    SqlitePostStorage,
)
from linkedin_idea_to_post.config import PersistenceSettings
from linkedin_idea_to_post.domain.post import Post, PostOrigin, PostStatus
from linkedin_idea_to_post.domain.storage import PostGetQuery


def test_get_unknown_post_id_returns_none(in_memory_post_storage, sample_post) -> None:
    no_post = in_memory_post_storage.get(UUID(int=0))
    assert no_post is None


def test_save_then_get_returns_an_equal_post(
    in_memory_post_storage, sample_post
) -> None:
    in_memory_post_storage.save(sample_post)
    post = in_memory_post_storage.get(sample_post.id)
    assert post == sample_post


def test_save_then_delete_removes_existing_post(
    in_memory_post_storage, sample_post
) -> None:
    in_memory_post_storage.save(sample_post)
    post = in_memory_post_storage.get(sample_post.id)
    assert post == sample_post
    in_memory_post_storage.delete(sample_post.id)
    assert in_memory_post_storage.get(sample_post.id) is None


def test_save_same_id_twice_updates_the_post(
    in_memory_post_storage, sample_post
) -> None:
    in_memory_post_storage.save(sample_post)
    updated_post = sample_post.model_copy(update={"body": "Updated Body"})
    in_memory_post_storage.save(updated_post)
    post = in_memory_post_storage.get(sample_post.id)
    assert post == updated_post


def test_uncommitted_save_is_not_visible_from_second_connection(
    tmp_path: Path, sample_post: Post
) -> None:
    db_path = tmp_path / "test.db"
    settings = PersistenceSettings(db_path=db_path)

    conn1 = create_sqlite_connection(settings)
    conn2 = create_sqlite_connection(settings)

    storage1 = SqlitePostStorage(conn1)
    storage1.save(sample_post)
    assert storage1.get(sample_post.id) == sample_post

    # changes from storage1 connection are not visible to storage2 because save is not committed!
    storage2 = SqlitePostStorage(conn2)
    assert storage2.get(sample_post.id) is None


def test_uncommitted_delete_is_not_visible_from_second_connection(
    tmp_path: Path, sample_post: Post
) -> None:
    db_path = tmp_path / "test.db"
    settings = PersistenceSettings(db_path=db_path)

    conn1 = create_sqlite_connection(settings)
    storage1 = SqlitePostStorage(conn1)

    conn2 = create_sqlite_connection(settings)
    storage2 = SqlitePostStorage(conn2)

    storage1.save(sample_post)
    conn1.commit()
    assert storage2.get(sample_post.id) == sample_post

    storage1.delete(sample_post.id)
    assert storage1.get(sample_post.id) is None

    # changes from storage1 connection are not visible to storage2 because delete is not committed!
    assert storage2.get(sample_post.id) == sample_post


def test_save_get_all_posts_raises_error_on_invalid_pagination(
    post_factory, in_memory_post_storage
):
    posts_count = 12
    # all posts with same created_at
    posts = [post_factory() for _ in range(posts_count)]

    for post in posts:
        in_memory_post_storage.save(post)

    with pytest.raises(ValueError):
        in_memory_post_storage.get_all(PostGetQuery(limit=0))

    with pytest.raises(ValueError):
        in_memory_post_storage.get_all(PostGetQuery(page=0))


def test_save_and_get_all_posts_with_pagination(
    post_factory, in_memory_post_storage
) -> None:
    posts_count = 12
    base_date = datetime.fromisoformat("2023-01-01T00:00:00Z")
    posts = [
        post_factory(created_at=base_date + timedelta(minutes=i))
        for i in range(posts_count)
    ]

    for post in posts:
        in_memory_post_storage.save(post)

    expected_ids = [
        p.id for p in sorted(posts, key=lambda p: p.created_at, reverse=True)
    ]
    page_size = posts_count // 2

    # first half posts are retrieved and is sorted by created_at
    page_1 = in_memory_post_storage.get_all(PostGetQuery(limit=page_size, page=1))
    assert [p.id for p in page_1] == expected_ids[:page_size]

    # second half posts are retrieved and is sorted by created_at
    page_2 = in_memory_post_storage.get_all(PostGetQuery(limit=page_size, page=2))
    assert [p.id for p in page_2] == expected_ids[page_size:]


def test_save_and_get_all_posts_with_pagination_tiebreak_on_ids(
    post_factory, in_memory_post_storage
) -> None:
    posts_count = 12
    # all posts with same created_at
    posts = [post_factory() for _ in range(posts_count)]

    for post in posts:
        in_memory_post_storage.save(post)

    expected_ids = [p.id for p in sorted(posts, key=lambda p: p.id, reverse=True)]

    # all posts are sorted by id desc
    all_posts = in_memory_post_storage.get_all(PostGetQuery(limit=posts_count, page=1))
    assert [p.id for p in all_posts] == expected_ids


def test_save_and_get_all_posts_with_draft_status(
    post_factory, in_memory_post_storage
) -> None:
    posts_count = 12
    statuses = [PostStatus.DRAFT, PostStatus.PUBLISHED]
    posts = [
        post_factory(status=statuses[i % len(statuses)]) for i in range(posts_count)
    ]

    for post in posts:
        in_memory_post_storage.save(post)

    # retrieve all posts with PostStatus.DRAFT
    query = PostGetQuery(limit=len(posts), page=1, statuses=[PostStatus.DRAFT])
    all_posts = in_memory_post_storage.get_all(query)

    expected_ids = {p.id for p in posts if p.status == PostStatus.DRAFT}
    assert {p.id for p in all_posts} == expected_ids


def test_save_and_get_all_posts_with_ai_origin(
    post_factory, in_memory_post_storage
) -> None:
    posts_count = 12
    origins = [PostOrigin.HUMAN, PostOrigin.AI_DRAFT, PostOrigin.AI_EDIT]
    posts = [post_factory(origin=origins[i % len(origins)]) for i in range(posts_count)]

    for post in posts:
        in_memory_post_storage.save(post)

    # retrieve all posts with PostOrigin.AI_DRAFT or PostOrigin.AI_EDIT
    query = PostGetQuery(
        limit=len(posts), page=1, origins=[PostOrigin.AI_DRAFT, PostOrigin.AI_EDIT]
    )
    all_posts = in_memory_post_storage.get_all(query)

    expected_ids = {
        p.id
        for p in posts
        if p.origin == PostOrigin.AI_DRAFT or p.origin == PostOrigin.AI_EDIT
    }
    assert {p.id for p in all_posts} == expected_ids


def test_word_count_is_persisted_and_backfilled_for_legacy_rows(
    tmp_path: Path, sample_post: Post
) -> None:
    import json

    db_path = tmp_path / "word_count.db"
    conn = create_sqlite_connection(PersistenceSettings(db_path=db_path))
    storage = SqlitePostStorage(conn)

    storage.save(sample_post)
    loaded = storage.get(sample_post.id)
    assert loaded is not None
    assert loaded.word_count == len(sample_post.body.split())

    raw_doc = json.loads(
        conn.execute(
            "SELECT doc FROM posts WHERE id = ?", (str(sample_post.id),)
        ).fetchone()["doc"]
    )
    assert raw_doc["word_count"] == loaded.word_count

    # Simulate a legacy row stored without word_count
    raw_doc.pop("word_count")
    conn.execute(
        "UPDATE posts SET doc = ? WHERE id = ?",
        (json.dumps(raw_doc), str(sample_post.id)),
    )
    legacy_loaded = storage.get(sample_post.id)
    assert legacy_loaded is not None
    assert legacy_loaded.word_count == len(sample_post.body.split())
    conn.close()


def test_sanitized_body_is_persisted_outside_doc_and_migrated_for_legacy_db(
    tmp_path: Path, post_factory
) -> None:
    import json
    import sqlite3

    formatted_post = post_factory(
        body="🚀 𝗞𝗮𝗳𝗸𝗮 𝗦𝘁𝗿𝗲𝗮𝗺𝘀\n\nBuilding 𝘳𝘦𝘴𝘪𝘭𝘪𝘦𝘯𝘵 pipelines",
        hashtags={"kafka"},
    )

    # 1. Fresh DB persists sanitized_body outside doc
    db_path = tmp_path / "fresh.db"
    conn = create_sqlite_connection(PersistenceSettings(db_path=db_path))
    storage = SqlitePostStorage(conn)
    storage.save(formatted_post)

    row = conn.execute(
        "SELECT doc, sanitized_body FROM posts WHERE id = ?",
        (str(formatted_post.id),),
    ).fetchone()
    assert row is not None
    doc_dict = json.loads(row["doc"])
    assert "sanitized_body" not in doc_dict
    assert doc_dict["body"] == formatted_post.body
    assert row["sanitized_body"] == "🚀 Kafka Streams\nBuilding resilient pipelines"
    conn.close()

    # 2. Legacy DB without sanitized_body column is migrated & FTS5 backfilled
    legacy_path = tmp_path / "legacy.db"
    legacy_conn = sqlite3.connect(legacy_path)
    legacy_conn.executescript(
        """
        CREATE TABLE posts (id TEXT PRIMARY KEY, doc TEXT NOT NULL);
        CREATE VIRTUAL TABLE posts_fts USING fts5(body, hashtags, content='', content_rowid='rowid');
        """
    )
    legacy_conn.execute(
        "INSERT INTO posts (id, doc) VALUES (?, ?)",
        (str(formatted_post.id), formatted_post.model_dump_json()),
    )
    legacy_conn.commit()
    legacy_conn.close()

    migrated_conn = create_sqlite_connection(PersistenceSettings(db_path=legacy_path))
    migrated_row = migrated_conn.execute(
        "SELECT sanitized_body FROM posts WHERE id = ?",
        (str(formatted_post.id),),
    ).fetchone()
    assert migrated_row["sanitized_body"] == (
        "🚀 Kafka Streams\nBuilding resilient pipelines"
    )
    fts_hits = migrated_conn.execute(
        "SELECT rowid FROM posts_fts WHERE posts_fts MATCH '\"kafka\"'"
    ).fetchall()
    assert len(fts_hits) == 1
    migrated_conn.close()
