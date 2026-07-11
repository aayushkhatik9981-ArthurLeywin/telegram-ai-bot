"""
database.py
-----------
SQLite persistence layer. Handles users, chat history, and token usage.
Uses plain sqlite3 with parameterized queries (no ORM) for a lightweight,
dependency-free footprint suitable for small/medium deployments.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator, Optional

import config
from utils import logger


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row access by column name."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create all required tables if they do not already exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id     INTEGER PRIMARY KEY,
                username    TEXT,
                first_name  TEXT,
                join_date   TEXT NOT NULL,
                is_blocked  INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                message     TEXT NOT NULL,
                response    TEXT NOT NULL,
                timestamp   TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS token_usage (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id           INTEGER NOT NULL,
                prompt_tokens     INTEGER NOT NULL DEFAULT 0,
                completion_tokens INTEGER NOT NULL DEFAULT 0,
                total_tokens      INTEGER NOT NULL DEFAULT 0,
                timestamp         TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_chat_history_user_id ON chat_history (user_id)"
        )
    logger.info("Database initialized at %s", config.DB_PATH)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------


def upsert_user(user_id: int, username: Optional[str], first_name: Optional[str]) -> bool:
    """
    Insert a user if new, or update their username/first_name if they exist.
    Returns True if this was a brand-new user (used to log/welcome new sign-ups).
    """
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT user_id FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()

        if existing:
            conn.execute(
                "UPDATE users SET username = ?, first_name = ? WHERE user_id = ?",
                (username, first_name, user_id),
            )
            return False

        conn.execute(
            "INSERT INTO users (user_id, username, first_name, join_date) VALUES (?, ?, ?, ?)",
            (user_id, username, first_name, _now()),
        )
        return True


def get_user(user_id: int) -> Optional[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()


def get_total_user_count() -> int:
    with get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS count FROM users").fetchone()
        return row["count"] if row else 0


def get_active_user_count(hours: int = 24) -> int:
    """Count users who sent at least one message in the last `hours` hours."""
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT COUNT(DISTINCT user_id) AS count FROM chat_history
            WHERE timestamp >= datetime('now', ?)
            """,
            (f"-{hours} hours",),
        ).fetchone()
        return row["count"] if row else 0


# ---------------------------------------------------------------------------
# Chat history (conversation memory)
# ---------------------------------------------------------------------------


def save_message(user_id: int, message: str, response: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO chat_history (user_id, message, response, timestamp) VALUES (?, ?, ?, ?)",
            (user_id, message, response, _now()),
        )


def get_recent_history(user_id: int, limit: int = 10) -> list[sqlite3.Row]:
    """Return the most recent `limit` message/response pairs, oldest first."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT message, response FROM chat_history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return list(reversed(rows))


def clear_history(user_id: int) -> int:
    """Delete all chat history for a user. Returns number of rows deleted."""
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM chat_history WHERE user_id = ?", (user_id,))
        return cursor.rowcount


def get_message_count(user_id: int) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS count FROM chat_history WHERE user_id = ?", (user_id,)
        ).fetchone()
        return row["count"] if row else 0


# ---------------------------------------------------------------------------
# Token usage tracking
# ---------------------------------------------------------------------------


def log_token_usage(
    user_id: int, prompt_tokens: int, completion_tokens: int, total_tokens: int
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO token_usage (user_id, prompt_tokens, completion_tokens, total_tokens, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, prompt_tokens, completion_tokens, total_tokens, _now()),
        )


def get_total_tokens_used() -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(total_tokens), 0) AS total FROM token_usage"
        ).fetchone()
        return row["total"] if row else 0


def get_user_token_usage(user_id: int) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(total_tokens), 0) AS total FROM token_usage WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return row["total"] if row else 0
