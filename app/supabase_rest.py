"""PostgREST adapter for Supabase (over HTTPS via httpx).

Supports the SQL patterns used across `app/` so the backend runs identically on
local SQLite (dev/tests) and Supabase (production) without needing direct TCP
access to Postgres.
"""
from __future__ import annotations

import logging
import re
import threading
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator

import httpx

from .config import settings

log = logging.getLogger("db.supabase")

_client_lock = threading.Lock()
_http_client: httpx.Client | None = None

_PK: dict[str, str] = {
    "users": "id",
    "ledger": "id",
    "uploads": "id",
    "jobs": "id",
    "orders": "id",
    "password_resets": "token_hash",
    "site_settings": "key",
    "packs": "key",
    "prompt_overrides": "jewellery_type",
    "prompt_versions": "id",
    "refund_tickets": "id",
}


def _http() -> httpx.Client:
    global _http_client
    with _client_lock:
        if _http_client is None:
            key = settings.supabase_service_role_key or settings.supabase_anon_key
            base = f"{settings.supabase_url.rstrip('/')}/rest/v1"
            _http_client = httpx.Client(
                base_url=base,
                headers={
                    "apikey": key,
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                },
                timeout=20.0,
            )
        return _http_client


def reset_client() -> None:
    """Close and clear the cached httpx client (used by tests)."""
    global _http_client
    with _client_lock:
        if _http_client is not None:
            _http_client.close()
            _http_client = None


def _raise_for_status(resp: httpx.Response, context: str) -> None:
    if resp.status_code >= 400:
        raise RuntimeError(f"Supabase REST error ({resp.status_code}) on {context}: {resp.text[:300]}")


# -------------------------------------------------------------------- SQL parsing helpers

def _split_csv(text: str) -> list[str]:
    """Split comma-separated SQL items while respecting single quotes and parentheses."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    in_quote = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_quote:
            buf.append(ch)
            if ch == "'":
                if i + 1 < n and text[i + 1] == "'":
                    buf.append("'")
                    i += 1
                else:
                    in_quote = False
        else:
            if ch == "'":
                in_quote = True
                buf.append(ch)
            elif ch == "(":
                depth += 1
                buf.append(ch)
            elif ch == ")":
                depth = max(0, depth - 1)
                buf.append(ch)
            elif ch == "," and depth == 0:
                parts.append("".join(buf).strip())
                buf = []
            else:
                buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _split_and(where_text: str) -> list[str]:
    """Split `AND` conditions outside quotes and parentheses."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    in_quote = False
    i = 0
    n = len(where_text)
    upper = where_text.upper()
    while i < n:
        ch = where_text[i]
        if in_quote:
            buf.append(ch)
            if ch == "'":
                if i + 1 < n and where_text[i + 1] == "'":
                    buf.append("'")
                    i += 1
                else:
                    in_quote = False
            i += 1
            continue
        if ch == "'":
            in_quote = True
            buf.append(ch)
            i += 1
        elif ch == "(":
            depth += 1
            buf.append(ch)
            i += 1
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
            i += 1
        elif depth == 0 and upper[i:i + 5] == " AND " and (i == 0 or where_text[i - 1] != "'"):
            parts.append("".join(buf).strip())
            buf = []
            i += 5
        else:
            buf.append(ch)
            i += 1
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _parse_val(token: str, param_iter: Iterator[Any]) -> Any:
    tok = token.strip()
    if tok == "?":
        val = next(param_iter)
        return int(val) if isinstance(val, bool) else val
    if tok.upper() == "NULL":
        return None
    if len(tok) >= 2 and tok[0] == "'" and tok[-1] == "'":
        return tok[1:-1].replace("''", "'")
    if re.fullmatch(r"-?\d+", tok):
        return int(tok)
    if re.fullmatch(r"-?\d+\.\d+", tok):
        return float(tok)
    return tok


def _strip_alias(col: str) -> str:
    col = col.strip()
    if "." in col:
        col = col.split(".", 1)[1]
    return col


def _fmt_filter_val(val: Any) -> str:
    if isinstance(val, bool):
        return str(int(val))
    return str(val)


def _eval_datetime_expr(expr: str) -> str | None:
    m = re.fullmatch(r"datetime\(\s*'now'\s*,\s*'(-?\d+)\s+days?'\s*\)", expr.strip(), re.IGNORECASE)
    if m:
        days = int(m.group(1))
        return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
    return None


def _parse_where_filters(where_text: str, param_iter: Iterator[Any]) -> tuple[list[tuple[str, str]], bool]:
    """Return (PostgREST query params, impossible_empty_in_list)."""
    filters: list[tuple[str, str]] = []
    for cond in _split_and(where_text):
        cond_u = cond.upper()
        if cond_u.endswith(" IS NULL"):
            col = _strip_alias(cond[:-8])
            filters.append((col, "is.null"))
            continue

        m_in = re.match(r"^([a-zA-Z0-9_.]+)\s+IN\s*\((.*)\)$", cond, re.IGNORECASE)
        if m_in:
            col = _strip_alias(m_in.group(1))
            raw_items = _split_csv(m_in.group(2))
            vals = [_fmt_filter_val(_parse_val(item, param_iter)) for item in raw_items]
            if not vals:
                return [], True
            filters.append((col, f"in.({','.join(vals)})"))
            continue

        m_like = re.match(r"^(?:lower\()?([a-zA-Z0-9_.]+)\)?\s+LIKE\s+(.+)$", cond, re.IGNORECASE)
        if m_like:
            col = _strip_alias(m_like.group(1))
            val = str(_parse_val(m_like.group(2), param_iter)).replace("%", "*")
            filters.append((col, f"ilike.{val}"))
            continue

        if "<>" in cond:
            lhs, rhs = cond.split("<>", 1)
            col = _strip_alias(lhs)
            val = _parse_val(rhs, param_iter)
            filters.append((col, f"neq.{_fmt_filter_val(val)}"))
            continue

        if ">=" in cond:
            lhs, rhs = cond.split(">=", 1)
            col = _strip_alias(lhs)
            dt_val = _eval_datetime_expr(rhs)
            val = dt_val if dt_val is not None else _parse_val(rhs, param_iter)
            filters.append((col, f"gte.{_fmt_filter_val(val)}"))
            continue

        if "=" in cond:
            lhs, rhs = cond.split("=", 1)
            col = _strip_alias(lhs)
            val = _parse_val(rhs, param_iter)
            filters.append((col, f"eq.{_fmt_filter_val(val)}"))
            continue

        raise ValueError(f"Unsupported WHERE condition for Supabase: {cond}")
    return filters, False


def _normalize_order_rows(table: str, rows: list[dict]) -> list[dict]:
    if table == "orders":
        for r in rows:
            r.setdefault("package_key", None)
            r.setdefault("kind", "razorpay")
    return rows


def _batch_user_emails(user_ids: list[str]) -> dict[str, str]:
    ids = [u for u in dict.fromkeys(user_ids) if u]
    if not ids:
        return {}
    resp = _http().get("/users", params=[("select", "id,email"), ("id", f"in.({','.join(ids)})")])
    _raise_for_status(resp, "GET /users emails")
    return {r["id"]: r["email"] for r in resp.json()}


# -------------------------------------------------------------------- Special admin/aggregate queries

def _handle_special_select(norm: str, params: tuple | list) -> list[dict] | None:
    upper = norm.upper()

    # 1. Provider breakdown in admin stats
    if "GROUP BY PROVIDER" in upper:
        resp = _http().get("/jobs", params=[("select", "provider")])
        _raise_for_status(resp, "GET /jobs providers")
        counts = Counter((r.get("provider") or "-") for r in resp.json())
        return [{"provider": p, "n": n} for p, n in counts.items()]

    # 2. Revenue sum in admin stats
    if "SUM(AMOUNT_INR)" in upper:
        resp = _http().get("/orders", params=[("select", "amount_inr"), ("status", "eq.paid")])
        _raise_for_status(resp, "GET /orders revenue")
        total = sum(float(r.get("amount_inr") or 0) for r in resp.json())
        return [{"n": total}]

    # 3. Average job duration in admin stats
    if "AVG(DURATION_S)" in upper:
        resp = _http().get("/jobs", params=[("select", "duration_s"), ("status", "eq.completed")])
        _raise_for_status(resp, "GET /jobs avg duration")
        vals = [float(r["duration_s"]) for r in resp.json() if r.get("duration_s") is not None]
        avg = (sum(vals) / len(vals)) if vals else 0.0
        return [{"n": avg}]

    # 4. Admin users search with per-user job count
    if "(SELECT COUNT(*) FROM JOBS J WHERE J.USER_ID=U.ID)" in upper:
        like_val, limit_val, offset_val = params[0], int(params[1]), int(params[2])
        qparams: list[tuple[str, str]] = [
            ("select", "id,email,name,credits,is_admin,suspended,has_purchased,created_at"),
            ("order", "created_at.desc"),
            ("limit", str(limit_val)),
            ("offset", str(offset_val)),
        ]
        term = str(like_val).strip("%")
        if term:
            qparams.append(("email", f"ilike.*{term}*"))
        resp = _http().get("/users", params=qparams)
        _raise_for_status(resp, "GET /users admin list")
        users = resp.json()
        if not users:
            return []
        uids = [u["id"] for u in users]
        jresp = _http().get("/jobs", params=[("select", "user_id"), ("user_id", f"in.({','.join(uids)})")])
        _raise_for_status(jresp, "GET /jobs counts")
        counts = Counter(j["user_id"] for j in jresp.json())
        for u in users:
            u["jobs"] = counts.get(u["id"], 0)
        return users

    # 5. Admin JOIN users (recent jobs, refund tickets, orders)
    if "JOIN USERS U ON U.ID=" in upper:
        m_from = re.search(r"\bFROM\s+([a-zA-Z0-9_]+)\s+[a-zA-Z0-9_]+\s+(?:LEFT\s+)?JOIN\s+USERS\b", norm, re.IGNORECASE)
        if not m_from:
            return None
        table = m_from.group(1).lower()
        param_iter = iter(params)
        qparams = [("select", "*")]

        m_where = re.search(r"\bWHERE\s+(.+?)(?=\s+ORDER BY|\s+LIMIT|;|$)", norm, re.IGNORECASE)
        if m_where:
            filters, empty = _parse_where_filters(m_where.group(1), param_iter)
            if empty:
                return []
            qparams.extend(filters)

        qparams.append(("order", "created_at.desc"))
        m_lim = re.search(r"\bLIMIT\s+(\?|\d+)", norm, re.IGNORECASE)
        if m_lim:
            lim = _parse_val(m_lim.group(1), param_iter)
            qparams.append(("limit", str(int(lim))))

        resp = _http().get(f"/{table}", params=qparams)
        _raise_for_status(resp, f"GET /{table} admin join")
        rows = _normalize_order_rows(table, resp.json())
        if table == "refund_tickets" and "STATUS='OPEN' DESC" in upper:
            rows.sort(key=lambda r: 0 if r.get("status") == "open" else 1)
        emails = _batch_user_emails([r.get("user_id", "") for r in rows])
        for r in rows:
            r["email"] = emails.get(r.get("user_id", ""), "")
        return rows

    return None


# -------------------------------------------------------------------- Public query / execute

def query(sql: str, params: tuple | list = ()) -> list[dict]:
    norm = " ".join(sql.strip().split())
    if not norm.upper().startswith("SELECT"):
        return []

    special = _handle_special_select(norm, params)
    if special is not None:
        return special

    m_from = re.search(r"\bFROM\s+([a-zA-Z0-9_]+)", norm, re.IGNORECASE)
    if not m_from:
        raise ValueError(f"Could not find table in SQL: {norm[:80]}")
    table = m_from.group(1).lower()

    select_part = norm[6:m_from.start()].strip()
    is_count = "COUNT(*)" in select_part.upper()

    tail = norm[m_from.end():].strip()
    where_text = ""
    order_text = ""
    limit_tok = None
    offset_tok = None

    m_where = re.search(r"\bWHERE\s+(.+?)(?=\s+ORDER BY|\s+LIMIT|\s+OFFSET|;|$)", tail, re.IGNORECASE)
    if m_where:
        where_text = m_where.group(1).strip()
    m_order = re.search(r"\bORDER BY\s+(.+?)(?=\s+LIMIT|\s+OFFSET|;|$)", tail, re.IGNORECASE)
    if m_order:
        order_text = m_order.group(1).strip()
    m_limit = re.search(r"\bLIMIT\s+(\?|\d+)", tail, re.IGNORECASE)
    if m_limit:
        limit_tok = m_limit.group(1)
    m_offset = re.search(r"\bOFFSET\s+(\?|\d+)", tail, re.IGNORECASE)
    if m_offset:
        offset_tok = m_offset.group(1)

    param_iter = iter(params)
    qparams: list[tuple[str, str]] = []

    if where_text:
        filters, empty = _parse_where_filters(where_text, param_iter)
        if empty:
            return [{"n": 0}] if is_count else []
        qparams.extend(filters)

    if is_count:
        pk = _PK.get(table, "id")
        qparams.extend([("select", pk), ("limit", "1")])
        resp = _http().get(f"/{table}", params=qparams, headers={"Prefer": "count=exact"})
        _raise_for_status(resp, f"COUNT /{table}")
        cr = resp.headers.get("content-range", "")
        if "/" in cr:
            try:
                return [{"n": int(cr.rsplit("/", 1)[1])}]
            except ValueError:
                pass
        # Fallback if Content-Range not returned
        resp_all = _http().get(f"/{table}", params=[p for p in qparams if p[0] != "limit"])
        _raise_for_status(resp_all, f"COUNT fallback /{table}")
        return [{"n": len(resp_all.json())}]

    qparams.append(("select", "*"))

    if order_text:
        order_clauses: list[str] = []
        for item in _split_csv(order_text):
            tokens = item.split()
            col = _strip_alias(tokens[0])
            direction = "desc" if len(tokens) > 1 and tokens[1].upper() == "DESC" else "asc"
            order_clauses.append(f"{col}.{direction}")
        if order_clauses:
            qparams.append(("order", ",".join(order_clauses)))

    if limit_tok is not None:
        qparams.append(("limit", str(int(_parse_val(limit_tok, param_iter)))))
    if offset_tok is not None:
        qparams.append(("offset", str(int(_parse_val(offset_tok, param_iter)))))

    resp = _http().get(f"/{table}", params=qparams)
    _raise_for_status(resp, f"SELECT /{table}")
    return _normalize_order_rows(table, resp.json())


def _handle_arithmetic_user_update(norm: str, params: tuple | list) -> int | None:
    upper = norm.upper()

    # 1. bump_sessions: token_version = token_version + 1
    if "TOKEN_VERSION = TOKEN_VERSION + 1" in upper:
        user_id = str(params[0])
        for _ in range(3):
            r = _http().get("/users", params=[("select", "token_version"), ("id", f"eq.{user_id}")])
            _raise_for_status(r, "GET user token_version")
            rows = r.json()
            if not rows:
                return 0
            cur = int(rows[0].get("token_version") or 0)
            p = _http().patch(
                "/users",
                params=[("id", f"eq.{user_id}"), ("token_version", f"eq.{cur}")],
                json={"token_version": cur + 1},
                headers={"Prefer": "return=representation"},
            )
            _raise_for_status(p, "PATCH user token_version")
            if p.json():
                return len(p.json())
        return 0

    # 2. credits.grant: credits = credits + ?, has_purchased = CASE WHEN ? THEN 1 ELSE has_purchased END WHERE id=?
    if "HAS_PURCHASED = CASE WHEN" in upper:
        amount, purchased_flag, user_id = int(params[0]), bool(params[1]), str(params[2])
        for _ in range(3):
            r = _http().get("/users", params=[("select", "credits,has_purchased"), ("id", f"eq.{user_id}")])
            _raise_for_status(r, "GET user credits")
            rows = r.json()
            if not rows:
                return 0
            cur_credits = int(rows[0].get("credits") or 0)
            cur_hp = int(rows[0].get("has_purchased") or 0)
            body = {
                "credits": cur_credits + amount,
                "has_purchased": 1 if purchased_flag else cur_hp,
            }
            p = _http().patch(
                "/users",
                params=[("id", f"eq.{user_id}"), ("credits", f"eq.{cur_credits}")],
                json=body,
                headers={"Prefer": "return=representation"},
            )
            _raise_for_status(p, "PATCH grant credits")
            if p.json():
                return len(p.json())
        return 0

    # 3. credits.spend: credits = credits - ? WHERE id=? AND credits >= ? AND suspended = 0
    if "CREDITS = CREDITS - ?" in upper and "SUSPENDED = 0" in upper:
        amount, user_id, min_credits = int(params[0]), str(params[1]), int(params[2])
        for _ in range(3):
            r = _http().get("/users", params=[("select", "credits,suspended"), ("id", f"eq.{user_id}")])
            _raise_for_status(r, "GET user spend credits")
            rows = r.json()
            if not rows:
                return 0
            cur_credits = int(rows[0].get("credits") or 0)
            suspended = int(rows[0].get("suspended") or 0)
            if suspended != 0 or cur_credits < min_credits:
                return 0
            p = _http().patch(
                "/users",
                params=[("id", f"eq.{user_id}"), ("credits", f"eq.{cur_credits}"), ("suspended", "eq.0")],
                json={"credits": cur_credits - amount},
                headers={"Prefer": "return=representation"},
            )
            _raise_for_status(p, "PATCH spend credits")
            if p.json():
                return len(p.json())
        return 0

    # 4. credits.refund_job: credits = credits + ? WHERE id=?
    if "CREDITS = CREDITS + ?" in upper:
        amount, user_id = int(params[0]), str(params[1])
        for _ in range(3):
            r = _http().get("/users", params=[("select", "credits"), ("id", f"eq.{user_id}")])
            _raise_for_status(r, "GET user refund credits")
            rows = r.json()
            if not rows:
                return 0
            cur_credits = int(rows[0].get("credits") or 0)
            p = _http().patch(
                "/users",
                params=[("id", f"eq.{user_id}"), ("credits", f"eq.{cur_credits}")],
                json={"credits": cur_credits + amount},
                headers={"Prefer": "return=representation"},
            )
            _raise_for_status(p, "PATCH refund credits")
            if p.json():
                return len(p.json())
        return 0

    return None


def _parse_insert(norm: str, params: tuple | list) -> tuple[str, dict[str, Any], str | None]:
    m = re.match(
        r"^INSERT\s+INTO\s+([a-zA-Z0-9_]+)\s*\(([^)]+)\)\s*VALUES\s*\(",
        norm,
        re.IGNORECASE,
    )
    if not m:
        raise ValueError(f"Unsupported INSERT SQL: {norm[:120]}")
    table = m.group(1).lower()
    cols = [c.strip() for c in m.group(2).split(",")]

    # Walk from after `VALUES (` to the matching closing paren, respecting quotes.
    pos = m.end()
    depth = 1
    in_quote = False
    n = len(norm)
    end_idx = -1
    while pos < n:
        ch = norm[pos]
        if in_quote:
            if ch == "'":
                if pos + 1 < n and norm[pos + 1] == "'":
                    pos += 1
                else:
                    in_quote = False
        else:
            if ch == "'":
                in_quote = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    end_idx = pos
                    break
        pos += 1
    if end_idx < 0:
        raise ValueError(f"Unbalanced VALUES(...) in INSERT SQL: {norm[:120]}")

    vals_text = norm[m.end():end_idx]
    rest = norm[end_idx + 1:].strip()
    on_conflict: str | None = None
    if rest:
        m_conf = re.match(r"^ON\s+CONFLICT\s*\(([^)]+)\)\s*DO\s+UPDATE\s+SET\s+.+$", rest, re.IGNORECASE)
        if not m_conf:
            raise ValueError(f"Unsupported INSERT suffix: {rest[:120]}")
        on_conflict = ",".join(c.strip() for c in m_conf.group(1).split(","))

    param_iter = iter(params)
    raw_vals = _split_csv(vals_text)
    vals = [_parse_val(v, param_iter) for v in raw_vals]
    return table, dict(zip(cols, vals)), on_conflict


def execute(sql: str, params: tuple | list = ()) -> int:
    norm = " ".join(sql.strip().split())
    upper = norm.upper()

    if upper.startswith("INSERT"):
        table, row, on_conflict = _parse_insert(norm, params)
        headers = {"Prefer": "resolution=merge-duplicates,return=representation" if on_conflict else "return=representation"}
        qparams = [("on_conflict", on_conflict)] if on_conflict else []
        resp = _http().post(f"/{table}", params=qparams, json=row, headers=headers)
        _raise_for_status(resp, f"INSERT /{table}")
        data = resp.json()
        return len(data) if isinstance(data, list) else 1

    if upper.startswith("UPDATE"):
        handled = _handle_arithmetic_user_update(norm, params)
        if handled is not None:
            return handled

        m = re.match(r"^UPDATE\s+([a-zA-Z0-9_]+)\s+SET\s+(.+?)\s+WHERE\s+(.+)$", norm, re.IGNORECASE)
        if not m:
            raise ValueError(f"Unsupported UPDATE SQL: {norm[:120]}")
        table = m.group(1).lower()
        set_text, where_text = m.group(2), m.group(3)
        param_iter = iter(params)
        sets: dict[str, Any] = {}
        for assign in _split_csv(set_text):
            k, v = assign.split("=", 1)
            sets[k.strip()] = _parse_val(v, param_iter)
        filters, empty = _parse_where_filters(where_text, param_iter)
        if empty:
            return 0
        resp = _http().patch(
            f"/{table}",
            params=filters,
            json=sets,
            headers={"Prefer": "return=representation"},
        )
        _raise_for_status(resp, f"UPDATE /{table}")
        data = resp.json()
        return len(data) if isinstance(data, list) else 1

    if upper.startswith("DELETE"):
        m = re.match(r"^DELETE\s+FROM\s+([a-zA-Z0-9_]+)(?:\s+WHERE\s+(.+))?$", norm, re.IGNORECASE)
        if not m:
            raise ValueError(f"Unsupported DELETE SQL: {norm[:120]}")
        table = m.group(1).lower()
        where_text = m.group(2)
        if where_text:
            filters, empty = _parse_where_filters(where_text, iter(params))
            if empty:
                return 0
        else:
            filters = [(_PK.get(table, "id"), "not.is.null")]
        resp = _http().delete(f"/{table}", params=filters, headers={"Prefer": "return=representation"})
        _raise_for_status(resp, f"DELETE /{table}")
        data = resp.json()
        return len(data) if isinstance(data, list) else 1

    return 0


def executemany(sql: str, rows: list[tuple | list]) -> int:
    if not rows:
        return 0
    norm = " ".join(sql.strip().split())
    payload: list[dict[str, Any]] = []
    table = ""
    on_conflict: str | None = None
    for params in rows:
        table, row, on_conflict = _parse_insert(norm, params)
        payload.append(row)
    headers = {"Prefer": "resolution=merge-duplicates,return=representation" if on_conflict else "return=representation"}
    qparams = [("on_conflict", on_conflict)] if on_conflict else []
    resp = _http().post(f"/{table}", params=qparams, json=payload, headers=headers)
    _raise_for_status(resp, f"INSERT MANY /{table}")
    data = resp.json()
    return len(data) if isinstance(data, list) else len(payload)
