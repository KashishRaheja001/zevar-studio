"""Credit accounting. All balance changes go through here and are mirrored in the ledger."""
from __future__ import annotations

from datetime import datetime, timezone

from . import db


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def grant(user_id: str, amount: int, reason: str, ref: str | None = None, *, purchased: bool = False) -> int:
    """Add credits. Returns the new balance."""
    with db.transaction() as conn:
        conn.execute(
            "UPDATE users SET credits = credits + ?, has_purchased = CASE WHEN ? THEN 1 ELSE has_purchased END WHERE id=?",
            (amount, 1 if purchased else 0, user_id),
        )
        conn.execute(
            "INSERT INTO ledger(user_id, delta, reason, ref, created_at) VALUES(?,?,?,?,?)",
            (user_id, amount, reason, ref, now()),
        )
        row = conn.execute("SELECT credits FROM users WHERE id=?", (user_id,)).fetchone()
    return int(row["credits"])


def spend(user_id: str, amount: int, reason: str, ref: str | None = None) -> bool:
    """Atomically deduct credits; False when the balance is too low."""
    with db.transaction() as conn:
        cur = conn.execute(
            "UPDATE users SET credits = credits - ? WHERE id=? AND credits >= ? AND suspended = 0",
            (amount, user_id, amount),
        )
        if cur.rowcount != 1:
            return False
        conn.execute(
            "INSERT INTO ledger(user_id, delta, reason, ref, created_at) VALUES(?,?,?,?,?)",
            (user_id, -amount, reason, ref, now()),
        )
    return True


def refund_job(job_id: str) -> bool:
    """Return a job's credits exactly once (idempotent)."""
    with db.transaction() as conn:
        job = conn.execute("SELECT user_id, credits_used, refunded FROM jobs WHERE id=?", (job_id,)).fetchone()
        if job is None or job["refunded"]:
            return False
        conn.execute("UPDATE jobs SET refunded=1 WHERE id=?", (job_id,))
        conn.execute("UPDATE users SET credits = credits + ? WHERE id=?", (job["credits_used"], job["user_id"]))
        conn.execute(
            "INSERT INTO ledger(user_id, delta, reason, ref, created_at) VALUES(?,?,?,?,?)",
            (job["user_id"], job["credits_used"], "refund", job_id, now()),
        )
    return True
