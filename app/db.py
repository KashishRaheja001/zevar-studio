"""Database access layer: SQLite locally (dev), Supabase in production.

When SUPABASE_URL is set, all reads/writes go to Supabase. Otherwise SQLite is used
for local development and testing. Tables must be created manually in Supabase SQL
Editor when using Supabase (see deployment schema).
"""
from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from typing import Any, Iterator

from . import supabase_rest
from .config import settings

# -------------------------------------------------------------------- SQLite (local/dev)

_sqlite_local = threading.local()

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    credits INTEGER NOT NULL DEFAULT 0,
    is_admin INTEGER NOT NULL DEFAULT 0,
    suspended INTEGER NOT NULL DEFAULT 0,
    has_purchased INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    delta INTEGER NOT NULL,
    reason TEXT NOT NULL,
    ref TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_ledger_user ON ledger(user_id, id DESC);
CREATE TABLE IF NOT EXISTS uploads (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    path TEXT NOT NULL,
    url TEXT NOT NULL,
    width INTEGER,
    height INTEGER,
    blur_score REAL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    upload_id TEXT NOT NULL,
    input_url TEXT NOT NULL,
    jewellery_type TEXT NOT NULL,
    style TEXT NOT NULL,
    output_format TEXT NOT NULL,
    quality TEXT NOT NULL DEFAULT 'standard',
    notes TEXT,
    status TEXT NOT NULL DEFAULT 'queued',
    credits_used INTEGER NOT NULL DEFAULT 1,
    refunded INTEGER NOT NULL DEFAULT 0,
    provider TEXT,
    output_full_url TEXT,
    output_thumb_url TEXT,
    output_original_url TEXT,
    error_message TEXT,
    qa_json TEXT,
    duration_s REAL,
    featured INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    started_at TEXT,
    completed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_jobs_user ON jobs(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    credits INTEGER NOT NULL,
    amount_inr REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'created',
    payment_id TEXT,
    created_at TEXT NOT NULL,
    paid_at TEXT
);
CREATE TABLE IF NOT EXISTS password_resets (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    used_at TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_resets_user ON password_resets(user_id);
CREATE TABLE IF NOT EXISTS site_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS packs (
    key TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    credits INTEGER NOT NULL,
    price_inr INTEGER NOT NULL,
    list_price_inr INTEGER,
    badge TEXT,
    intro INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    sort INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS prompt_overrides (
    jewellery_type TEXT NOT NULL,
    style TEXT NOT NULL,
    scene_text TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (jewellery_type, style)
);
CREATE TABLE IF NOT EXISTS prompt_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jewellery_type TEXT NOT NULL,
    style TEXT NOT NULL,
    version INTEGER NOT NULL,
    scene_text TEXT NOT NULL,
    note TEXT,
    created_by TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS refund_tickets (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    job_id TEXT,
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    resolution TEXT,
    created_at TEXT NOT NULL,
    resolved_at TEXT
);
"""


def _sqlite_conn() -> sqlite3.Connection:
    conn = getattr(_sqlite_local, "conn", None)
    if conn is None:
        conn = sqlite3.connect(settings.db_path, timeout=30, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=30000")
        _sqlite_local.conn = conn
    return conn


def _sqlite_init() -> None:
    conn = _sqlite_conn()
    conn.executescript(SQLITE_SCHEMA)
    for table, column, ddl in (
        ("users", "token_version", "INTEGER NOT NULL DEFAULT 0"),
        ("orders", "package_key", "TEXT"),
        ("orders", "kind", "TEXT NOT NULL DEFAULT 'razorpay'"),
    ):
        have = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}
        if column not in have:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")
    from . import site

    site.seed_packs()

_USE_SUPABASE = bool(
    settings.supabase_url and (settings.supabase_service_role_key or settings.supabase_anon_key)
)


def _supabase_init() -> None:
    """No-op on Supabase: tables are created via the dashboard SQL Editor."""
    from . import site

    site.seed_packs()


def init_db() -> None:
    if _USE_SUPABASE:
        _supabase_init()
    else:
        _sqlite_init()


def query(sql: str, params: tuple | list = ()) -> list[dict]:
    if _USE_SUPABASE:
        return supabase_rest.query(sql, params)
    return _sqlite_conn().execute(sql, params).fetchall()


def query_one(sql: str, params: tuple | list = ()) -> dict | None:
    if _USE_SUPABASE:
        rows = supabase_rest.query(sql, params)
        return rows[0] if rows else None
    row = _sqlite_conn().execute(sql, params).fetchone()
    return dict(row) if row is not None else None


def execute(sql: str, params: tuple | list = ()) -> int:
    if _USE_SUPABASE:
        return supabase_rest.execute(sql, params)
    return _sqlite_conn().execute(sql, params).rowcount


@contextmanager
def transaction() -> Iterator[Any]:
    if _USE_SUPABASE:
        # Supabase REST has no multi-statement transactions; yield None.
        yield None
    else:
        conn = _sqlite_conn()
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        else:
            conn.execute("COMMIT")


def row_to_dict(row: dict | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def executemany(sql: str, rows: list[tuple | list]) -> int:
    """Insert many rows at once."""
    if _USE_SUPABASE:
        return supabase_rest.executemany(sql, rows)
    conn = _sqlite_conn()
    conn.executemany(sql, rows)
    return len(rows)
