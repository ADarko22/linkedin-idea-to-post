from __future__ import annotations

import sqlite3
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from linkedin_idea_to_post.adapters.persistence.database import close_sqlite_connection
from linkedin_idea_to_post.app_context import AppContext
from linkedin_idea_to_post.config import (
    AppConfig,
    EmbeddingSettings,
    PersistenceSettings,
)


def _make_config(tmp_path: Path, name: str, page_size: int) -> AppConfig:
    return AppConfig(
        storage=PersistenceSettings(
            db_path=tmp_path / f"{name}.db",
            post_get_all_page_size=page_size,
        ),
        embedding=EmbeddingSettings(
            local_model_path=tmp_path / "models" / "all-MiniLM-L6-v2",
        ),
    )


def test_app_context_close_and_reload_config_invalidate_cached_services_and_close_db(
    tmp_path: Path,
) -> None:
    cfg1 = _make_config(tmp_path, "first", page_size=15)
    ctx = AppContext(config=cfg1, offline=True)

    uow1 = ctx.unit_of_work
    storage1 = ctx.post_storage
    emb_storage1 = ctx.embedding_storage
    retriever1 = ctx.retriever
    conn1 = ctx._db_connection
    assert conn1 is not None
    assert (tmp_path / "first.db").exists()

    cfg2 = _make_config(tmp_path, "second", page_size=30)
    ctx.reload_config(cfg2)

    assert ctx.config == cfg2
    assert ctx._db_connection is None
    with pytest.raises(sqlite3.ProgrammingError):
        conn1.execute("SELECT 1")

    assert ctx.unit_of_work is not uow1
    assert ctx.post_storage is not storage1
    assert ctx.embedding_storage is not emb_storage1
    assert ctx.retriever is not retriever1
    conn2 = ctx._db_connection
    assert conn2 is not None
    assert (tmp_path / "second.db").exists()

    # close() closes the active connection, invalidates cached services, and is idempotent
    storage2 = ctx.post_storage
    ctx.close()
    assert ctx._db_connection is None
    with pytest.raises(sqlite3.ProgrammingError):
        conn2.execute("SELECT 1")
    assert ctx.post_storage is not storage2

    ctx.close()
    assert ctx._db_connection is None


def test_close_sqlite_connection_ignores_cross_thread_programming_error() -> None:
    conn = MagicMock(spec=sqlite3.Connection)
    conn.close.side_effect = sqlite3.ProgrammingError("wrong thread")

    close_sqlite_connection(conn)

    conn.close.assert_called_once_with()
