"""Tests for app/supabase_rest.py using an in-memory PostgREST MockTransport."""
from __future__ import annotations

import json
import urllib.parse
from collections import defaultdict

import httpx
import pytest

from app import supabase_rest


class FakePostgREST:
    """Minimal in-memory PostgREST simulator covering the filters/prefers used by supabase_rest."""

    def __init__(self) -> None:
        self.tables: dict[str, list[dict]] = defaultdict(list)
        self._seq = 0

    def _match(self, row: dict, params: list[tuple[str, str]]) -> bool:
        for k, v in params:
            if k in ("select", "order", "limit", "offset", "on_conflict"):
                continue
            rv = row.get(k)
            if v == "is.null":
                if rv is not None:
                    return False
            elif v == "not.is.null":
                if rv is None:
                    return False
            elif v.startswith("eq."):
                if str(rv) != v[3:]:
                    return False
            elif v.startswith("neq."):
                if str(rv) == v[4:]:
                    return False
            elif v.startswith("gte."):
                if rv is None or str(rv) < v[4:]:
                    return False
            elif v.startswith("in.(") and v.endswith(")"):
                items = [x for x in v[4:-1].split(",") if x]
                if str(rv) not in items:
                    return False
            elif v.startswith("ilike."):
                needle = v[6:].strip("*").lower()
                if needle not in str(rv or "").lower():
                    return False
        return True

    def handle(self, request: httpx.Request) -> httpx.Response:
        table = request.url.path.rsplit("/", 1)[-1]
        params = list(urllib.parse.parse_qsl(request.url.query.decode(), keep_blank_values=True))
        qdict = dict(params)
        prefer = request.headers.get("prefer", "")

        if request.method == "GET":
            rows = [dict(r) for r in self.tables[table] if self._match(r, params)]
            if "order" in qdict:
                for clause in reversed(qdict["order"].split(",")):
                    col, _, d = clause.partition(".")
                    rows.sort(key=lambda r: (r.get(col) is None, str(r.get(col) or "")), reverse=(d == "desc"))
            total = len(rows)
            offset = int(qdict.get("offset", 0))
            rows = rows[offset:]
            if "limit" in qdict:
                rows = rows[: int(qdict["limit"])]
            headers = {}
            if "count=exact" in prefer:
                headers["content-range"] = f"0-0/{total}" if total else "*/0"
            return httpx.Response(200, json=rows, headers=headers)

        if request.method == "POST":
            payload = json.loads(request.content.decode())
            items = payload if isinstance(payload, list) else [payload]
            inserted = []
            conflict_cols = [c for c in qdict.get("on_conflict", "").split(",") if c]
            for item in items:
                row = dict(item)
                if table == "users":
                    row.setdefault("suspended", 0)
                    row.setdefault("has_purchased", 0)
                    row.setdefault("token_version", 0)
                if table in ("ledger", "prompt_versions") and "id" not in row:
                    self._seq += 1
                    row["id"] = self._seq
                if conflict_cols and "resolution=merge-duplicates" in prefer:
                    existing = next(
                        (r for r in self.tables[table] if all(r.get(c) == row.get(c) for c in conflict_cols)),
                        None,
                    )
                    if existing is not None:
                        existing.update(row)
                        inserted.append(dict(existing))
                        continue
                self.tables[table].append(row)
                inserted.append(dict(row))
            return httpx.Response(201, json=inserted)

        if request.method == "PATCH":
            patch = json.loads(request.content.decode())
            updated = []
            for r in self.tables[table]:
                if self._match(r, params):
                    r.update(patch)
                    updated.append(dict(r))
            return httpx.Response(200, json=updated)

        if request.method == "DELETE":
            kept, deleted = [], []
            for r in self.tables[table]:
                if self._match(r, params):
                    deleted.append(dict(r))
                else:
                    kept.append(r)
            self.tables[table] = kept
            return httpx.Response(200, json=deleted)

        return httpx.Response(405)


@pytest.fixture()
def supa(monkeypatch) -> FakePostgREST:
    fake = FakePostgREST()
    client = httpx.Client(base_url="https://example.supabase.co/rest/v1", transport=httpx.MockTransport(fake.handle))
    monkeypatch.setattr(supabase_rest, "_http", lambda: client)
    yield fake
    client.close()


def test_signup_credits_jobs_and_admin_queries(supa: FakePostgREST):
    # 1. Insert user + grant signup credits (CASE WHEN)
    n = supabase_rest.execute(
        "INSERT INTO users(id, email, name, password_hash, credits, is_admin, created_at) VALUES(?,?,?,?,?,?,?)",
        ("u1", "a@example.com", "A", "hash1", 0, 1, "2026-12-12T10:00:00+00:00"),
    )
    assert n == 1
    assert supabase_rest.execute(
        "UPDATE users SET credits = credits + ?, has_purchased = CASE WHEN ? THEN 1 ELSE has_purchased END WHERE id=?",
        (3, 0, "u1"),
    ) == 1
    u = supabase_rest.query("SELECT * FROM users WHERE id=?", ("u1",))[0]
    assert u["credits"] == 3 and u["has_purchased"] == 0

    # 2. Spend credits atomically (succeeds then fails when insufficient)
    assert supabase_rest.execute(
        "UPDATE users SET credits = credits - ? WHERE id=? AND credits >= ? AND suspended = 0",
        (2, "u1", 2),
    ) == 1
    assert supabase_rest.execute(
        "UPDATE users SET credits = credits - ? WHERE id=? AND credits >= ? AND suspended = 0",
        (2, "u1", 2),
    ) == 0

    # 3. Insert job with mixed literal 'queued' and ? params
    assert supabase_rest.execute(
        "INSERT INTO jobs(id, user_id, upload_id, input_url, jewellery_type, style, output_format, quality, notes, "
        "status, credits_used, created_at) VALUES(?,?,?,?,?,?,?,?,?,'queued',?,?)",
        ("j1", "u1", "up1", "/media/in.jpg", "ring", "white", "catalogue", "standard", None, 1, "2026-12-12T10:01:00+00:00"),
    ) == 1
    assert supabase_rest.execute(
        "UPDATE jobs SET status='completed', provider=?, output_full_url=?, duration_s=?, error_message=NULL WHERE id=?",
        ("cutout", "/media/out.jpg", 1.5, "j1"),
    ) == 1
    assert supabase_rest.query("SELECT * FROM jobs WHERE user_id=? AND id IN (?)", ["u1", "j1"])[0]["provider"] == "cutout"

    # 4. Admin stats (COUNT, SUM, AVG, GROUP BY)
    assert supabase_rest.query("SELECT COUNT(*) AS n FROM users")[0]["n"] == 1
    assert supabase_rest.query("SELECT COUNT(*) AS n FROM users WHERE created_at >= datetime('now','-7 days')")[0]["n"] == 1
    assert supabase_rest.query("SELECT COALESCE(SUM(amount_inr),0) AS n FROM orders WHERE status='paid'")[0]["n"] == 0.0
    assert supabase_rest.query("SELECT COALESCE(AVG(duration_s),0) AS n FROM jobs WHERE status='completed'")[0]["n"] == 1.5
    assert supabase_rest.query("SELECT COALESCE(provider,'-') AS provider, COUNT(*) AS n FROM jobs GROUP BY provider") == [{"provider": "cutout", "n": 1}]

    # 5. Admin users search + job count + JOIN queries
    users = supabase_rest.query(
        "SELECT u.id, u.email, u.name, u.credits, u.is_admin, u.suspended, u.has_purchased, u.created_at, "
        "(SELECT COUNT(*) FROM jobs j WHERE j.user_id=u.id) AS jobs "
        "FROM users u WHERE lower(u.email) LIKE ? ORDER BY u.created_at DESC LIMIT ? OFFSET ?",
        ("%a@%", 50, 0),
    )
    assert len(users) == 1 and users[0]["jobs"] == 1

    joined_jobs = supabase_rest.query(
        "SELECT j.*, u.email FROM jobs j JOIN users u ON u.id=j.user_id ORDER BY j.created_at DESC LIMIT ?", (50,)
    )
    assert joined_jobs[0]["email"] == "a@example.com"

    # 6. ON CONFLICT upsert & DELETE without WHERE & executemany
    supabase_rest.execute(
        "INSERT INTO site_settings(key, value, updated_at) VALUES(?,?,?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
        ("brand_name", "First", "2026-12-12T10:00:00Z"),
    )
    supabase_rest.execute(
        "INSERT INTO site_settings(key, value, updated_at) VALUES(?,?,?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
        ("brand_name", "Second", "2026-12-12T10:02:00Z"),
    )
    assert supabase_rest.query("SELECT key, value FROM site_settings") == [
        {"key": "brand_name", "value": "Second", "updated_at": "2026-12-12T10:02:00Z"}
    ]
    assert supabase_rest.execute("DELETE FROM site_settings") == 1
    assert supabase_rest.query("SELECT key, value FROM site_settings") == []

    assert supabase_rest.executemany(
        "INSERT INTO packs(key, name, credits, price_inr, list_price_inr, badge, intro, active, sort) VALUES(?,?,?,?,?,?,?,?,?)",
        [("starter", "Starter", 10, 499, None, "Popular", 1, 1, 0)],
    ) == 1
    assert supabase_rest.query("SELECT * FROM packs WHERE active=1 ORDER BY sort, key")[0]["name"] == "Starter"

    # 7. Token version bump & DELETE IS NULL
    assert supabase_rest.execute("UPDATE users SET token_version = token_version + 1 WHERE id=?", ("u1",)) == 1
    assert supabase_rest.query("SELECT token_version FROM users WHERE id=?", ("u1",))[0]["token_version"] == 1
    supabase_rest.execute(
        "INSERT INTO password_resets(token_hash, user_id, expires_at, created_at) VALUES(?,?,?,?)",
        ("th1", "u1", "2026-12-12T11:00:00Z", "2026-12-12T10:00:00Z"),
    )
    assert supabase_rest.execute("DELETE FROM password_resets WHERE user_id=? AND used_at IS NULL", ("u1",)) == 1
