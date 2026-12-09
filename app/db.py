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

from supabase import create_client, Client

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

_anon_client: Client | None = None
_svc_client: Client | None = None


def _client() -> Client:
    """Anon-key client (reads + writes with RLS)."""
    global _anon_client
    if _anon_client is None:
        _anon_client = create_client(settings.supabase_url, settings.supabase_anon_key)
    return _anon_client


def _svc() -> Client:
    """Service-role client (bypasses RLS, used for backend writes)."""
    global _svc_client
    if _svc_client is None:
        _svc_client = create_client(settings.supabase_url, settings.supabase_service_role_key)
    return _svc_client


def _supabase_svc() -> Client:
    """Alias for _svc() — kept for call sites that reference it by name."""
    return _svc()


_USE_SUPABASE = bool(settings.supabase_url and settings.supabase_anon_key)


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
        return _supabase_run(sql, params, many=True)
    return _sqlite_conn().execute(sql, params).fetchall()


def query_one(sql: str, params: tuple | list = ()) -> dict | None:
    if _USE_SUPABASE:
        rows = _supabase_run(sql, params, many=False)
        return rows[0] if rows else None
    row = _sqlite_conn().execute(sql, params).fetchone()
    return dict(row) if row is not None else None


def execute(sql: str, params: tuple | list = ()) -> int:
    if _USE_SUPABASE:
        return _supabase_execute(sql, params)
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
        table = _guess_table(sql)
        for row in rows:
            cols = _extract_cols(sql)
            vals = list(row)
            _supabase_svc().table(table).insert(dict(zip(cols, vals))).execute()
        return len(rows)
    conn = _sqlite_conn()
    conn.executemany(sql, rows)
    return len(rows)


# -------------------------------------------------------------------- Supabase helpers

def _supabase_run(sql: str, params: tuple | list, many: bool) -> list[dict]:
    sql = sql.strip()
    upper = sql.upper()
    table = _guess_table(sql)

    if not upper.startswith("SELECT"):
        return []

    qb = _supabase_svc().table(table).select("*")

    where = _extract_where(sql, params)
    if where:
        for col, val in where:
            qb = qb.eq(col, val)

    if "ORDER BY created_at DESC" in upper:
        qb = qb.order("created_at", desc=True)

    if "LIMIT" in upper:
        limit_part = sql[sql.upper().find("LIMIT") :]
        parts = limit_part.split()
        try:
            limit_val = int(parts[1])
            qb = qb.limit(limit_val)
        except (ValueError, IndexError):
            pass
        if "OFFSET" in upper:
            offset_part = sql[sql.upper().find("OFFSET") :]
            oparts = offset_part.split()
            try:
                qb = qb.offset(int(oparts[1]))
            except (ValueError, IndexError):
                pass

    if "COUNT(*)" in upper:
        res = qb.execute()
        count = len(res.data) if res.data else 0
        return [{"n": count}]

    res = qb.execute()
    return res.data or []


def _supabase_execute(sql: str, params: tuple | list = ()) -> int:
    sql = sql.strip()
    upper = sql.upper()
    table = _guess_table(sql)

    if upper.startswith("INSERT"):
        cols = _extract_cols(sql)
        vals = _extract_vals(sql, params)
        row = dict(zip(cols, vals))
        _supabase_svc().table(table).insert(row).execute()
        return 1

    if upper.startswith("UPDATE"):
        sets = _extract_sets(sql, params)
        where = _extract_where(sql, params)
        _supabase_svc().table(table).update(sets).eq(where[0], where[1]).execute()
        return 1

    if upper.startswith("DELETE"):
        where = _extract_where(sql, params)
        _supabase_svc().table(table).delete().eq(where[0], where[1]).execute()
        return 1

    return 0


# ---------------------------------------------------------------- internal helpers

def _run(sql: str, params: tuple | list, many: bool) -> list[dict]:
    sql = sql.strip()
    upper = sql.upper()
    table = _guess_table(sql)

    if not upper.startswith("SELECT"):
        return []

    qb = _svc().table(table).select("*")

    where = _extract_where(sql, params)
    if where:
        for col, val in where:
            qb = qb.eq(col, val)

    if "ORDER BY created_at DESC" in upper:
        qb = qb.order("created_at", desc=True)

    if "LIMIT" in upper:
        limit_part = sql[sql.upper().find("LIMIT") :]
        parts = limit_part.split()
        try:
            limit_val = int(parts[1])
            qb = qb.limit(limit_val)
        except (ValueError, IndexError):
            pass
        if "OFFSET" in upper:
            offset_part = sql[sql.upper().find("OFFSET") :]
            oparts = offset_part.split()
            try:
                qb = qb.offset(int(oparts[1]))
            except (ValueError, IndexError):
                pass

    if "COUNT(*)" in upper:
        res = qb.execute()
        count = len(res.data) if res.data else 0
        return [{"n": count}]

    res = qb.execute()
    return res.data or []


def _guess_table(sql: str) -> str:
    for t in (
        "users", "ledger", "uploads", "jobs", "orders",
        "password_resets", "site_settings", "packs",
        "prompt_overrides", "prompt_versions", "refund_tickets",
    ):
        if t in sql.lower():
            return t
    raise ValueError(f"Could not guess table from SQL: {sql[:80]}")


def _extract_cols(sql: str) -> list[str]:
    start = sql.index("(") + 1
    end = sql.index(")", start)
    return [c.strip() for c in sql[start:end].split(",")]


def _extract_vals(sql: str, params: tuple | list) -> list[Any]:
    start = sql.index("VALUES(") + 7
    end = sql.index(")", start)
    placeholders = [p.strip() for p in sql[start:end].split(",")]
    return [params[i] if p == "?" else p.strip("'") for i, p in enumerate(placeholders)]


def _extract_sets(sql: str, params: tuple | list) -> dict:
    start = sql.index("SET ") + 4
    end = sql.index(" WHERE", start)
    sets = {}
    for part in sql[start:end].split(","):
        k, v = part.split("=", 1)
        k = k.strip()
        v = v.strip().strip("'")
        sets[k] = v
    return sets


def _extract_where(sql: str, params: tuple | list) -> list[tuple[str, str]] | None:
    """Extract all `col = val` conditions from a WHERE clause."""
    upper = sql.upper()
    if " WHERE " not in upper:
        return None
    where_part = sql[sql.upper().index(" WHERE ") + 7:]
    where_part = where_part.split(" ORDER BY")[0].split(" LIMIT")[0].split(";")[0]
    conditions = []
    param_idx = 0
    for part in where_part.split(" AND "):
        part = part.strip()
        if "=" not in part:
            continue
        col, _, val = part.partition("=")
        col = col.strip()
        val = val.strip().strip("'")
        if val == "?" and params:
            val = str(params[param_idx])
            param_idx += 1
        conditions.append((col, val))
    return conditions or None
