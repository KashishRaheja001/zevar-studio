from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select

from .. import accounts, credits, jobs, site, storage
from ..catalog import FORMAT_BY_KEY, QUALITY, STYLE_BY_KEY, TYPE_BY_KEY
from ..config import settings
from ..db import Job, JobUpload, RefundTicket, Upload, model_to_dict, session_scope
from ..deps import current_user
from ..pipeline import preprocess, providers
from ..security import limiter

router = APIRouter(prefix="/api", tags=["jobs"])


class CreateJob(BaseModel):
    upload_id: str = Field(max_length=64)
    extra_upload_ids: list[str] = Field(default_factory=list, max_length=2)
    jewellery_type: str
    style: str
    output_format: str = "catalogue"
    quality: str = "standard"
    notes: str | None = Field(default=None, max_length=300)
    exact_piece: bool = False


def _job_out(d: dict, extra_ids: list[str] | None = None) -> dict:
    return {
        "id": d["id"],
        "status": d["status"],
        "jewellery_type": d["jewellery_type"],
        "style": d["style"],
        "output_format": d["output_format"],
        "quality": d["quality"],
        "exact_piece": bool(d["exact_piece"]),
        "exact_fallback": bool(d["exact_fallback"]),
        "extra_upload_ids": extra_ids if extra_ids is not None else [],
        "input_url": d["input_url"],
        "output_full_url": d["output_full_url"],
        "output_thumb_url": d["output_thumb_url"],
        "credits_used": d["credits_used"],
        "refunded": bool(d["refunded"]),
        "error_message": d["error_message"],
        "created_at": d["created_at"],
        "completed_at": d["completed_at"],
        "duration_s": d["duration_s"],
    }


def _extra_map(session, job_ids: list[str]) -> dict[str, list[str]]:
    if not job_ids:
        return {}
    rows = session.execute(
        select(JobUpload.job_id, JobUpload.upload_id)
        .where(JobUpload.job_id.in_(job_ids))
        .order_by(JobUpload.job_id, JobUpload.position)
    ).all()
    out: dict[str, list[str]] = {}
    for jid, uid in rows:
        out.setdefault(jid, []).append(uid)
    return out


@router.post("/uploads")
def upload(file: UploadFile = File(...), user: dict = Depends(current_user)):
    if not limiter.allow(f"upload:{user['id']}", 60, 60):
        raise HTTPException(429, "Uploading too quickly. Wait a moment.")
    limit = settings.max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"That photo is larger than {settings.max_upload_mb} MB.")
    if not data:
        raise HTTPException(400, "The file is empty.")
    try:
        prepared = preprocess.prepare(data)
    except preprocess.InputRejected as exc:
        raise HTTPException(400, str(exc)) from exc

    upload_id = uuid.uuid4().hex
    key = f"uploads/{user['id']}/{credits.now()[:10]}/{upload_id}.jpg"
    url = storage.upload_bytes(prepared.source_jpeg_bytes, key)
    with session_scope() as session:
        session.add(
            Upload(
                id=upload_id, user_id=user["id"], path=key, url=url,
                width=prepared.width, height=prepared.height,
                blur_score=prepared.blur_score, created_at=credits.now(),
            )
        )
    return {
        "upload_id": upload_id,
        "url": url,
        "width": prepared.width,
        "height": prepared.height,
        "quality_score": prepared.quality_score,
        "subject_coverage": prepared.subject_coverage,
        "warnings": prepared.warnings,
    }


@router.post("/jobs")
def create_job(body: CreateJob, user: dict = Depends(current_user)):
    if body.jewellery_type not in TYPE_BY_KEY:
        raise HTTPException(422, "Choose a jewellery type.")
    if body.style not in STYLE_BY_KEY:
        raise HTTPException(422, "Choose a look.")
    state = site.get_all()
    if state["maintenance"]:
        raise HTTPException(503, state["maintenance_message"] or "New photos are paused for a moment. Try again shortly.")
    if body.style in state["disabled_styles"]:
        raise HTTPException(422, "That look is not available right now. Choose another look.")
    if body.exact_piece:
        if STYLE_BY_KEY[body.style]["needs_model"]:
            raise HTTPException(422, "Exact piece works only for looks without a person.")
        if not providers.exact_available(body.style):
            raise HTTPException(422, "Exact piece is not available for this look right now.")
    elif not providers.supports_style(body.style):
        raise HTTPException(422, "That look needs the AI renderer, which is not switched on yet. Choose another look.")
    if body.output_format not in FORMAT_BY_KEY:
        raise HTTPException(422, "Choose an output format.")
    if body.quality not in QUALITY:
        raise HTTPException(422, "Choose Standard or Premium quality.")
    if not limiter.allow(f"jobs:{user['id']}", 40, 60):
        raise HTTPException(429, "Too many requests at once. Wait a moment.")

    with session_scope() as session:
        upload_row = session.scalar(select(Upload).where(Upload.id == body.upload_id, Upload.user_id == user["id"]))
        if upload_row is None:
            raise HTTPException(404, "That photo was not found. Upload it again.")
        primary_id, primary_url = upload_row.id, upload_row.url

        extra_ids: list[str] = []
        for eid in body.extra_upload_ids:
            if not eid or eid == body.upload_id or eid in extra_ids:
                continue
            if len(eid) > 64 or session.scalar(select(Upload.id).where(Upload.id == eid, Upload.user_id == user["id"])) is None:
                raise HTTPException(404, "One of the reference photos was not found. Upload it again.")
            extra_ids.append(eid)

    cost = QUALITY[body.quality]["credits"]
    job_id = uuid.uuid4().hex
    with session_scope() as session:
        if not credits.spend(user["id"], cost, "generation", job_id, session=session):
            raise HTTPException(402, f"You need {cost} credit{'s' if cost != 1 else ''} for this photo. Add credits to continue.")
        job = Job(
            id=job_id,
            user_id=user["id"],
            upload_id=primary_id,
            input_url=primary_url,
            jewellery_type=body.jewellery_type,
            style=body.style,
            output_format=body.output_format,
            quality=body.quality,
            exact_piece=int(body.exact_piece),
            notes=(body.notes or "").strip() or None,
            status="queued",
            credits_used=cost,
            created_at=credits.now(),
        )
        session.add(job)
        for pos, eid in enumerate(extra_ids, start=1):
            session.add(JobUpload(job_id=job_id, upload_id=eid, position=pos))
        session.flush()
        out = _job_out(model_to_dict(job), extra_ids)  # type: ignore[arg-type]

    jobs.submit(job_id)
    return out


@router.get("/jobs")
def list_jobs(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), user: dict = Depends(current_user)):
    with session_scope() as session:
        rows = session.scalars(
            select(Job).where(Job.user_id == user["id"]).order_by(Job.created_at.desc()).limit(limit).offset(offset)
        ).all()
        total = int(session.scalar(select(func.count()).select_from(Job).where(Job.user_id == user["id"])) or 0)
        emap = _extra_map(session, [r.id for r in rows])
        return {"jobs": [_job_out(model_to_dict(r), emap.get(r.id, [])) for r in rows], "total": total}  # type: ignore[arg-type]


@router.get("/jobs/status")
def jobs_status(ids: str = Query(..., max_length=4000), user: dict = Depends(current_user)):
    wanted = [i for i in ids.split(",") if i][:100]
    if not wanted:
        return {"jobs": [], "active": 0}
    with session_scope() as session:
        rows = session.scalars(select(Job).where(Job.user_id == user["id"], Job.id.in_(wanted))).all()
        active = int(
            session.scalar(
                select(func.count()).select_from(Job).where(Job.user_id == user["id"], Job.status.in_(("queued", "processing")))
            ) or 0
        )
        emap = _extra_map(session, [r.id for r in rows])
        return {"jobs": [_job_out(model_to_dict(r), emap.get(r.id, [])) for r in rows], "active": active}  # type: ignore[arg-type]


@router.get("/jobs/{job_id}")
def get_job(job_id: str, user: dict = Depends(current_user)):
    with session_scope() as session:
        row = session.scalar(select(Job).where(Job.id == job_id, Job.user_id == user["id"]))
        if row is None:
            raise HTTPException(404, "Photo not found.")
        emap = _extra_map(session, [row.id])
        return _job_out(model_to_dict(row), emap.get(row.id, []))  # type: ignore[arg-type]


@router.get("/jobs/{job_id}/download")
def download(job_id: str, kind: str = Query("original", pattern="^(original|full)$"), user: dict = Depends(current_user)):
    with session_scope() as session:
        row = session.scalar(select(Job).where(Job.id == job_id, Job.user_id == user["id"]))
        if row is None or row.status != "completed":
            raise HTTPException(404, "This photo is not ready yet.")
        url = row.output_original_url if kind == "original" else row.output_full_url
    return RedirectResponse(url, status_code=302)


class ReportBody(BaseModel):
    message: str = Field(min_length=5, max_length=1000)


@router.post("/jobs/{job_id}/report")
def report_problem(job_id: str, body: ReportBody, user: dict = Depends(current_user)):
    with session_scope() as session:
        if session.scalar(select(Job.id).where(Job.id == job_id, Job.user_id == user["id"])) is None:
            raise HTTPException(404, "Photo not found.")
        if session.scalar(select(RefundTicket.id).where(RefundTicket.job_id == job_id, RefundTicket.status == "open")) is not None:
            raise HTTPException(409, "You already reported this photo. We will review it soon.")
        session.add(
            RefundTicket(
                id=uuid.uuid4().hex, user_id=user["id"], job_id=job_id,
                message=body.message.strip(), created_at=credits.now(),
            )
        )
    return {"ok": True}


@router.delete("/jobs/{job_id}")
def delete_job(job_id: str, user: dict = Depends(current_user)):
    with session_scope() as session:
        row = session.scalar(select(Job).where(Job.id == job_id, Job.user_id == user["id"]))
        if row is None:
            raise HTTPException(404, "Photo not found.")
        if row.status in ("queued", "processing"):
            raise HTTPException(409, "This photo is still being made. Delete it when it finishes.")
        job_dict = model_to_dict(row)
        session.execute(delete(RefundTicket).where(RefundTicket.job_id == job_id))
        session.execute(delete(JobUpload).where(JobUpload.job_id == job_id))
        session.execute(delete(Job).where(Job.id == job_id))
    assert job_dict is not None
    accounts.delete_job_files(job_dict)
    return {"ok": True}


@router.get("/uploads")
def list_uploads(limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0), user: dict = Depends(current_user)):
    with session_scope() as session:
        rows = session.scalars(
            select(Upload).where(Upload.user_id == user["id"]).order_by(Upload.created_at.desc()).limit(limit).offset(offset)
        ).all()
        return [
            {"id": r.id, "url": r.url, "width": r.width, "height": r.height, "created_at": r.created_at}
            for r in rows
        ]


@router.delete("/uploads/{upload_id}")
def delete_upload(upload_id: str, user: dict = Depends(current_user)):
    with session_scope() as session:
        row = session.scalar(select(Upload).where(Upload.id == upload_id, Upload.user_id == user["id"]))
        if row is None:
            raise HTTPException(404, "Photo not found.")
        # Prevent deleting uploads referenced as either primary or secondary multi-angle reference.
        used_primary = session.scalar(select(Job.id).where(Job.upload_id == upload_id).limit(1)) is not None
        used_extra = session.scalar(select(JobUpload.job_id).where(JobUpload.upload_id == upload_id).limit(1)) is not None
        if used_primary or used_extra:
            raise HTTPException(409, "This photo is used by a finished photo. Delete that one first.")
        path = row.path
        session.delete(row)
    try:
        storage.delete_key(path)
    except Exception:
        pass
    return {"ok": True}


@router.get("/tickets")
def my_tickets(user: dict = Depends(current_user)):
    with session_scope() as session:
        rows = session.scalars(
            select(RefundTicket).where(RefundTicket.user_id == user["id"]).order_by(RefundTicket.created_at.desc()).limit(50)
        ).all()
        return [
            {
                "id": r.id, "job_id": r.job_id, "message": r.message, "status": r.status,
                "resolution": r.resolution, "created_at": r.created_at, "resolved_at": r.resolved_at,
            }
            for r in rows
        ]
