"""Background job runner (thread pool). Jobs are durable in DB and resumed after a restart."""
from __future__ import annotations

import json
import logging
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select, update

from . import credits, storage
from .config import settings
from .db import Job, JobUpload, Upload, model_to_dict, session_scope
from .pipeline import PipelineError, generate

log = logging.getLogger("jobs")

_pool: ThreadPoolExecutor | None = None


def start() -> None:
    global _pool
    if _pool is None:
        _pool = ThreadPoolExecutor(max_workers=settings.workers, thread_name_prefix="job")
    with session_scope() as session:
        stuck = list(
            session.scalars(
                select(Job.id).where(Job.status.in_(("queued", "processing"))).order_by(Job.created_at)
            ).all()
        )
    for jid in stuck:
        submit(jid)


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


def process_job(job_id: str) -> None:
    with session_scope() as session:
        row = session.get(Job, job_id)
        if row is None or row.status in ("completed", "failed"):
            return
        job = model_to_dict(row)
        assert job is not None
        row.status = "processing"
        row.started_at = datetime.now(timezone.utc).isoformat()
        primary_upload = session.get(Upload, job["upload_id"])
        primary_path = primary_upload.path if primary_upload is not None else None
        extra_paths = list(
            session.scalars(
                select(Upload.path)
                .join(JobUpload, JobUpload.upload_id == Upload.id)
                .where(JobUpload.job_id == job_id)
                .order_by(JobUpload.position)
            ).all()
        )

    started = time.monotonic()
    try:
        if primary_path is None:
            raise PipelineError("The uploaded photo is no longer available. Please upload it again.")
        input_bytes = storage.download_bytes(primary_path)
        extra_inputs = [storage.download_bytes(p) for p in extra_paths[:2]]

        user_id = job["user_id"]
        date_prefix = job["created_at"][:10]
        prefix = f"outputs/{user_id}/{date_prefix}/{job_id}"

        # Working files only live until they are stored; keeping them doubled the disk used.
        work_root = settings.generated_dir / user_id
        work_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work_root, ignore_cleanup_errors=True) as work:
            result = generate(
                input_bytes,
                extra_inputs=extra_inputs or None,
                jewellery_type=job["jewellery_type"],
                style=job["style"],
                output_format=job["output_format"],
                quality=job["quality"],
                notes=job["notes"],
                out_dir=Path(work),
                base_name=job_id[:12],
                exact_piece=bool(job["exact_piece"]),
            )
            full_url = storage.upload_bytes(result.full_path.read_bytes(), f"{prefix}/full.webp", content_type="image/webp")
            thumb_url = storage.upload_bytes(result.thumb_path.read_bytes(), f"{prefix}/thumb.webp", content_type="image/webp")
            orig_url = storage.upload_bytes(result.original_path.read_bytes(), f"{prefix}/original.jpg")

        with session_scope() as session:
            session.execute(
                update(Job)
                .where(Job.id == job_id)
                .values(
                    status="completed",
                    provider=result.provider,
                    output_full_url=full_url,
                    output_thumb_url=thumb_url,
                    output_original_url=orig_url,
                    qa_json=json.dumps({**result.qa, "attempts": result.attempts, "warnings": result.warnings}),
                    duration_s=round(time.monotonic() - started, 2),
                    completed_at=datetime.now(timezone.utc).isoformat(),
                    error_message=None,
                    exact_fallback=int(result.exact_fallback),
                )
            )
            if result.exact_fallback:  # same transaction: a finished job is never left overcharged
                credits.keep_only(job_id, 1, session=session)
    except PipelineError as exc:
        _fail(job_id, str(exc), started)
    except Exception:  # noqa: BLE001
        log.exception("job %s crashed", job_id)
        _fail(job_id, "Something went wrong while creating this photo. Your credit has been returned.", started)


def _fail(job_id: str, message: str, started: float) -> None:
    with session_scope() as session:
        session.execute(
            update(Job)
            .where(Job.id == job_id)
            .values(
                status="failed",
                error_message=message,
                duration_s=round(time.monotonic() - started, 2),
                completed_at=datetime.now(timezone.utc).isoformat(),
            )
        )
    credits.refund_job(job_id)
