import sqlite3

from linkedin_idea_to_post.config import PersistenceSettings
from linkedin_idea_to_post.domain.post import Post
from linkedin_idea_to_post.domain.post_helpers import sanitize_body

_TRIGGERS_SQL = """
    -- 3. Synchronization Triggers
    CREATE TRIGGER IF NOT EXISTS update_posts_fts_after_insert_on_posts AFTER INSERT ON posts
    BEGIN
        INSERT INTO posts_fts (rowid, body, hashtags)
        VALUES (
            NEW.rowid,
            NEW.sanitized_body,
            (SELECT group_concat(value, ' ') FROM json_each(NEW.doc, '$.hashtags'))
        );
    END;

    CREATE TRIGGER IF NOT EXISTS update_posts_fts_after_delete_on_posts AFTER DELETE ON posts
    BEGIN
        INSERT INTO posts_fts (posts_fts, rowid, body, hashtags)
        VALUES (
            'delete',
            OLD.rowid,
            OLD.sanitized_body,
            (SELECT group_concat(value, ' ') FROM json_each(OLD.doc, '$.hashtags'))
        );
    END;

    CREATE TRIGGER IF NOT EXISTS update_posts_fts_after_update_on_posts AFTER UPDATE ON posts
    BEGIN
        INSERT INTO posts_fts (posts_fts, rowid, body, hashtags)
        VALUES (
            'delete',
            OLD.rowid,
            OLD.sanitized_body,
            (SELECT group_concat(value, ' ') FROM json_each(OLD.doc, '$.hashtags'))
        );
        INSERT INTO posts_fts (rowid, body, hashtags)
        VALUES (
            NEW.rowid,
            NEW.sanitized_body,
            (SELECT group_concat(value, ' ') FROM json_each(NEW.doc, '$.hashtags'))
        );
    END;
"""

_FTS_TABLE_SQL = """
    -- 2. Derived FTS5 Search Index
    CREATE VIRTUAL TABLE IF NOT EXISTS posts_fts USING fts5(
        body,
        hashtags,
        content='',
        content_rowid='rowid'
    );
"""

_SCHEMA_SQL = (
    """
    -- 1. Primary Source of Truth
    CREATE TABLE IF NOT EXISTS posts (
        id TEXT PRIMARY KEY,
        doc TEXT NOT NULL,
        sanitized_body TEXT NOT NULL DEFAULT ''
    );
    """
    + _FTS_TABLE_SQL
    + _TRIGGERS_SQL
    + """
    -- 4. Post Embedding Vectors for Semantic Search Index
    CREATE TABLE IF NOT EXISTS post_embeddings (
        post_id TEXT PRIMARY KEY,
        model_name TEXT NOT NULL,
        dimensions INT NOT NULL,
        vector BLOB NOT NULL,
        created_at TIMESTAMP NOT NULL,
        updated_at TIMESTAMP NOT NULL,
        FOREIGN KEY (post_id) REFERENCES posts (id)
    );
"""
)


def _migrate_posts_sanitized_body(conn: sqlite3.Connection) -> bool:
    table_exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'posts'"
    ).fetchone()
    if not table_exists:
        return False

    columns = {
        row["name"] for row in conn.execute("PRAGMA table_info(posts)").fetchall()
    }
    if "sanitized_body" in columns:
        return False

    with conn:
        conn.executescript(
            """
            DROP TRIGGER IF EXISTS update_posts_fts_after_insert_on_posts;
            DROP TRIGGER IF EXISTS update_posts_fts_after_delete_on_posts;
            DROP TRIGGER IF EXISTS update_posts_fts_after_update_on_posts;
            DROP TABLE IF EXISTS posts_fts;
            """
        )
        conn.execute(
            "ALTER TABLE posts ADD COLUMN sanitized_body TEXT NOT NULL DEFAULT ''"
        )
        rows = conn.execute("SELECT id, doc FROM posts").fetchall()
        for row in rows:
            post = Post.model_validate_json(row["doc"])
            conn.execute(
                "UPDATE posts SET sanitized_body = ? WHERE id = ?",
                (sanitize_body(post.body), row["id"]),
            )
    return True


def create_sqlite_connection(settings: PersistenceSettings) -> sqlite3.Connection:
    conn = sqlite3.connect(settings.db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    migrated = _migrate_posts_sanitized_body(conn)
    conn.executescript(_SCHEMA_SQL)
    if migrated:
        with conn:
            conn.execute(
                """
                INSERT INTO posts_fts (rowid, body, hashtags)
                SELECT
                    rowid,
                    sanitized_body,
                    (SELECT group_concat(value, ' ') FROM json_each(doc, '$.hashtags'))
                FROM posts
                """
            )
    return conn
