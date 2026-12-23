"""Partial refund when the cut-out replaces a failed AI picture."""
import uuid

from app import credits
from app.db import Job, Upload, session_scope


def _balance(client, user) -> int:
    return client.get("/api/users/me", headers=user["headers"]).json()["credits"]


def _charged_job(user, cost: int) -> str:
    job_id, upload_id = uuid.uuid4().hex, uuid.uuid4().hex
    with session_scope() as s:
        s.add(Upload(id=upload_id, user_id=user["id"], path="p", url="u", created_at=credits.now()))
        s.flush()
        assert credits.spend(user["id"], cost, "generation", job_id, session=s)
        s.add(Job(id=job_id, user_id=user["id"], upload_id=upload_id, input_url="u", jewellery_type="ring",
                  style="white", output_format="square", credits_used=cost, created_at=credits.now()))
    return job_id


def _keep(job_id: str, keep: int = 1) -> int:
    with session_scope() as s:
        return credits.keep_only(job_id, keep, session=s)


def test_premium_fallback_returns_one_credit_once(client, user):
    start = _balance(client, user)
    job_id = _charged_job(user, 2)
    assert _keep(job_id) == 1
    assert _keep(job_id) == 0
    assert _balance(client, user) == start - 1


def test_standard_job_returns_nothing(client, user):
    start = _balance(client, user)
    job_id = _charged_job(user, 1)
    assert _keep(job_id) == 0
    assert _balance(client, user) == start - 1


def test_later_full_refund_returns_only_what_was_kept(client, user):
    start = _balance(client, user)
    job_id = _charged_job(user, 2)
    _keep(job_id)
    assert credits.refund_job(job_id)
    assert _balance(client, user) == start
    with session_scope() as s:
        job = s.get(Job, job_id)
        assert (job.exact_piece, job.exact_fallback) == (0, 0)
