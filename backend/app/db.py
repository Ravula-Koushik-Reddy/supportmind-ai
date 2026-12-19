"""SQLite database connection and schema initialization."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS customers (
    id                TEXT PRIMARY KEY,
    name              TEXT NOT NULL,
    company           TEXT NOT NULL,
    email             TEXT NOT NULL UNIQUE,
    plan_tier         TEXT NOT NULL DEFAULT 'Pro',
    hindsight_bank_id TEXT NOT NULL UNIQUE,
    created_at        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tickets (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id         TEXT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    interaction_number  INTEGER NOT NULL,
    subject             TEXT NOT NULL,
    category            TEXT NOT NULL DEFAULT 'general',
    status              TEXT NOT NULL DEFAULT 'open'
                        CHECK (status IN ('open', 'resolved', 'escalated')),
    created_at          TEXT NOT NULL,
    updated_at          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id        INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    role             TEXT NOT NULL CHECK (role IN ('customer', 'agent', 'system')),
    content          TEXT NOT NULL,
    memory_mode      TEXT NOT NULL DEFAULT 'on' CHECK (memory_mode IN ('on', 'off')),
    model_used       TEXT,
    recalled_json    TEXT,
    retained_flag    INTEGER NOT NULL DEFAULT 0,
    redacted_flag    INTEGER NOT NULL DEFAULT 0,
    tool_calls_json  TEXT,
    created_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memory_activity_logs (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id      TEXT NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    ticket_id        INTEGER REFERENCES tickets(id) ON DELETE SET NULL,
    bank_id          TEXT NOT NULL,
    operation        TEXT NOT NULL
                     CHECK (operation IN ('retain', 'recall', 'reflect', 'list', 'delete')),
    status           TEXT NOT NULL CHECK (status IN ('ok', 'error', 'skipped')),
    latency_ms       INTEGER,
    item_count       INTEGER,
    payload_preview  TEXT,
    error_message    TEXT,
    created_at       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tickets_customer_id
    ON tickets(customer_id);
CREATE INDEX IF NOT EXISTS idx_messages_ticket_id
    ON messages(ticket_id);
CREATE INDEX IF NOT EXISTS idx_activity_customer_id
    ON memory_activity_logs(customer_id, created_at DESC);
"""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or settings.resolved_database_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path | None = None) -> None:
    conn = _connect(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def get_db_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = _connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def db_dependency() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency yielding a SQLite connection per request."""
    with get_db_connection() as conn:
        yield conn
