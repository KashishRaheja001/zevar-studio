"""Background job runner (thread pool). Jobs are durable in SQLite and resumed after a restart.

To scale out later, replace `submit` with a push to Redis/SQS and run `process_job` in separate worker processes.
"""
from __future__ import annotations

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from . import credits, db, storage
from .config import settings
from .pipeline import PipelineError, generate

log = logging.getLogger("jobs")

_pool: ThreadPoolExecutor | None = None


def start() -> None:
    global _pool
    if _pool is None:
        _pool = ThreadPoolExecutor(max_workers=settings.workers, thread_name_prefix="job")
    # resume anything interrupted by a restart
    stuck = db.query("SELECT id FROM jobs WHERE status IN ('queued','processing') ORDER BY created_at")
    for row in stuck:
        submit(row["id"])


def stop() -> None:
    global _pool
    if _pool is not None:
        _pool.shutdown(wait=False, cancel_futures=True)
        _pool = None


def submit(job_id: str) -> None:
    if _pool is None:
        start()
    assert _pool is not None
    _pool.submit(process_job, job_id)


def _r2_url(key: str) -> str:
    return storage.public_url(key)


def process_job(job_id: str) -> None:
    job = db.query_one("SELECT * FROM jobs WHERE id=?", (job_id,))
    if job is None or job["status"] in ("completed", "failed"):
        return
    started = time.monotonic()
    db.execute(
        "UPDATE jobs SET status='processing', started_at=? WHERE id=?",
        (datetime.now(timezone.utc).isoformat(), job_id),
    )
    try:
        upload = db.query_one("SELECT path FROM uploads WHERE id=?", (job["upload_id"],))
        if upload is None:
            raise PipelineError("The uploaded photo is no longer available. Please upload it again.")
        input_bytes = storage.download_bytes(upload["path"])

        out_dir = settings.generated_dir / job["user_id"] / job["created_at"][:10] / job_id
        result = generate(
            input_bytes,
            jewellery_type=job["jewellery_type"],
            style=job["style"],
            output_format=job["output_format"],
            quality=job["quality"],
            notes=job["notes"],
            out_dir=out_dir,
            base_name=job_id[:12],
        )
        # Upload all three outputs to R2
        user_id = job["user_id"]
        date_prefix = job["created_at"][:10]
        full_key = f"outputs/{user_id}/{date_prefix}/{job_id}/full.jpg"
        thumb_key = f"outputs/{user_id}/{date_prefix}/{job_id}/thumb.jpg"
        orig_key = f"outputs/{user_id}/{date_prefix}/{job_id}/original.jpg"

        with open(result.full_path, "rb") as f:
            full_data = f.read()
        with open(result.thumb_path, "rb") as f:
            thumb_data = f.read()
        with open(result.original_path, "rb") as f:
            orig_data = f.read()

        full_url = storage.upload_bytes(full_data, full_key)
        thumb_url = storage.upload_bytes(thumb_data, thumb_key)
        orig_url = storage.upload_bytes(orig_data, orig_key)

        db.execute(
            "UPDATE jobs SET status='completed', provider=?, output_full_url=?, output_thumb_url=?, "
            "output_original_url=?, qa_json=?, duration_s=?, completed_at=?, error_message=NULL WHERE id=?",
            (
                result.provider,
                full_url,
                thumb_url,
                orig_url,
                json.dumps({**result.qa, "attempts": result.attempts, "warnings": result.warnings}),
                round(time.monotonic() - started, 2),
                datetime.now(timezone.utc).isoformat(),
                job_id,
            ),
        )
    except PipelineError as exc:
        _fail(job_id, str(exc), started)
    except Exception:  # noqa: BLE001
        log.exception("job %s crashed", job_id)
        _fail(job_id, "Something went wrong while creating this photo. Your credit has been returned.", started)


def _fail(job_id: str, message: str, started: float) -> None:
    db.execute(
        "UPDATE jobs SET status='failed', error_message=?, duration_s=?, completed_at=? WHERE id=?",
        (message, round(time.monotonic() - started, 2), datetime.now(timezone.utc).isoformat(), job_id),
    )
    credits.refund_job(job_id)
