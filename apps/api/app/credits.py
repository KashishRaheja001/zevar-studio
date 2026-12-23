"""Credit accounting. All balance changes run in atomic SQLAlchemy transactions mirrored in the ledger."""
from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import Job, Ledger, User, session_scope


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def grant(user_id: str, amount: int, reason: str, ref: str | None = None, *, purchased: bool = False) -> int:
    """Add credits and write a ledger entry atomically. Returns the new balance."""
    with session_scope() as session:
        if purchased:
            session.execute(
                update(User)
                .where(User.id == user_id)
                .values(credits=User.credits + amount, has_purchased=1)
            )
        else:
            session.execute(
                update(User)
                .where(User.id == user_id)
                .values(credits=User.credits + amount)
            )
        session.add(Ledger(user_id=user_id, delta=amount, reason=reason, ref=ref, created_at=now()))
        session.flush()
        bal = session.scalar(select(User.credits).where(User.id == user_id))
        return int(bal or 0)


def spend(user_id: str, amount: int, reason: str, ref: str | None = None, *, session: Session | None = None) -> bool:
    """Atomically deduct credits; False when balance is too low or account is suspended.

    Pass `session` to make the charge part of the caller's transaction.
    """
    with (nullcontext(session) if session is not None else session_scope()) as s:
        res = s.execute(
            update(User)
            .where(User.id == user_id, User.credits >= amount, User.suspended == 0)
            .values(credits=User.credits - amount)
        )
        if res.rowcount != 1:
            return False
        s.add(Ledger(user_id=user_id, delta=-amount, reason=reason, ref=ref, created_at=now()))
        return True


def keep_only(job_id: str, keep: int, *, session: Session) -> int:
    """Lower a job's charge to `keep` credits and give the rest back, once. Returns the amount returned."""
    job = session.get(Job, job_id)
    if job is None or job.refunded or job.credits_used <= keep:
        return 0
    returned = job.credits_used - keep
    res = session.execute(
        update(Job)
        .where(Job.id == job_id, Job.credits_used > keep, Job.refunded == 0)
        .values(credits_used=keep)
    )
    if res.rowcount != 1:
        return 0
    session.execute(update(User).where(User.id == job.user_id).values(credits=User.credits + returned))
    session.add(Ledger(user_id=job.user_id, delta=returned, reason="fallback_refund", ref=job_id, created_at=now()))
    return returned


def refund_job(job_id: str) -> bool:
    """Return a job's credits exactly once (atomic & idempotent under concurrency)."""
    try:
        with session_scope() as session:
            job = session.get(Job, job_id)
            if job is None:
                return False
            res = session.execute(
                update(Job)
                .where(Job.id == job_id, Job.refunded == 0)
                .values(refunded=1)
            )
            if res.rowcount != 1:
                return False
            session.execute(
                update(User)
                .where(User.id == job.user_id)
                .values(credits=User.credits + job.credits_used)
            )
            session.add(
                Ledger(user_id=job.user_id, delta=job.credits_used, reason="refund", ref=job_id, created_at=now())
            )
            return True
    except IntegrityError:
        return False
