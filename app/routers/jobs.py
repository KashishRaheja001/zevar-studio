from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .. import accounts, credits, db, jobs, site
from ..catalog import FORMAT_BY_KEY, QUALITY, STYLE_BY_KEY, TYPE_BY_KEY
from ..config import settings
from ..deps import current_user
from ..pipeline import preprocess, providers
from ..security import limiter

router = APIRouter(prefix="/api", tags=["jobs"])


class CreateJob(BaseModel):
    upload_id: str = Field(max_length=64)
    jewellery_type: str
    style: str
    output_format: str = "catalogue"
    quality: str = "standard"
    notes: str | None = Field(default=None, max_length=300)


def _job_out(row) -> dict:
    d = dict(row)
    return {
        "id": d["id"],
        "status": d["status"],
        "jewellery_type": d["jewellery_type"],
        "style": d["style"],
        "output_format": d["output_format"],
        "quality": d["quality"],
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


@router.post("/uploads")
async def upload(file: UploadFile = File(...), user: dict = Depends(current_user)):
    if not limiter.allow(f"upload:{user['id']}", 60, 60):
        raise HTTPException(429, "Uploading too quickly. Wait a moment.")
    limit = settings.max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"That photo is larger than {settings.max_upload_mb} MB.")
    if not data:
        raise HTTPException(400, "The file is empty.")
    try:
        prepared = preprocess.prepare(data)
    except preprocess.InputRejected as exc:
        raise HTTPException(400, str(exc)) from exc

    upload_id = uuid.uuid4().hex
    rel_dir = Path("uploads") / user["id"] / credits.now()[:10]
    abs_dir = settings.data_dir / rel_dir
    abs_dir.mkdir(parents=True, exist_ok=True)
    rel_path = rel_dir / f"{upload_id}.jpg"
    (settings.data_dir / rel_path).write_bytes(prepared.jpeg_bytes)
    url = f"/media/{rel_path.as_posix()}"
    db.execute(
        "INSERT INTO uploads(id, user_id, path, url, width, height, blur_score, created_at) VALUES(?,?,?,?,?,?,?,?)",
        (upload_id, user["id"], rel_path.as_posix(), url, prepared.width, prepared.height, prepared.blur_score, credits.now()),
    )
    return {
        "upload_id": upload_id,
        "url": url,
        "width": prepared.width,
        "height": prepared.height,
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
    if not providers.supports_style(body.style):
        raise HTTPException(422, "That look needs the AI renderer, which is not switched on yet. Choose another look.")
    if body.output_format not in FORMAT_BY_KEY:
        raise HTTPException(422, "Choose an output format.")
    if body.quality not in QUALITY:
        raise HTTPException(422, "Choose Standard or Premium quality.")
    if not limiter.allow(f"jobs:{user['id']}", 40, 60):
        raise HTTPException(429, "Too many requests at once. Wait a moment.")

    upload_row = db.query_one("SELECT * FROM uploads WHERE id=? AND user_id=?", (body.upload_id, user["id"]))
    if upload_row is None:
        raise HTTPException(404, "That photo was not found. Upload it again.")

    cost = QUALITY[body.quality]["credits"]
    job_id = uuid.uuid4().hex
    if not credits.spend(user["id"], cost, "generation", job_id):
        raise HTTPException(402, f"You need {cost} credit{'s' if cost != 1 else ''} for this photo. Add credits to continue.")

    db.execute(
        "INSERT INTO jobs(id, user_id, upload_id, input_url, jewellery_type, style, output_format, quality, notes, "
        "status, credits_used, created_at) VALUES(?,?,?,?,?,?,?,?,?,'queued',?,?)",
        (job_id, user["id"], upload_row["id"], upload_row["url"], body.jewellery_type, body.style,
         body.output_format, body.quality, (body.notes or "").strip() or None, cost, credits.now()),
    )
    jobs.submit(job_id)
    return _job_out(db.query_one("SELECT * FROM jobs WHERE id=?", (job_id,)))


@router.get("/jobs")
def list_jobs(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0), user: dict = Depends(current_user)):
    rows = db.query(
        "SELECT * FROM jobs WHERE user_id=? ORDER BY created_at DESC LIMIT ? OFFSET ?", (user["id"], limit, offset)
    )
    total = db.query_one("SELECT COUNT(*) AS n FROM jobs WHERE user_id=?", (user["id"],))["n"]
    return {"jobs": [_job_out(r) for r in rows], "total": total}


@router.get("/jobs/status")
def jobs_status(ids: str = Query(..., max_length=4000), user: dict = Depends(current_user)):
    wanted = [i for i in ids.split(",") if i][:100]
    if not wanted:
        return {"jobs": [], "active": 0}
    marks = ",".join("?" * len(wanted))
    rows = db.query(f"SELECT * FROM jobs WHERE user_id=? AND id IN ({marks})", [user["id"], *wanted])
    active = db.query_one(
        "SELECT COUNT(*) AS n FROM jobs WHERE user_id=? AND status IN ('queued','processing')", (user["id"],)
    )["n"]
    return {"jobs": [_job_out(r) for r in rows], "active": active}


@router.get("/jobs/{job_id}")
def get_job(job_id: str, user: dict = Depends(current_user)):
    row = db.query_one("SELECT * FROM jobs WHERE id=? AND user_id=?", (job_id, user["id"]))
    if row is None:
        raise HTTPException(404, "Photo not found.")
    return _job_out(row)


@router.get("/jobs/{job_id}/download")
def download(job_id: str, kind: str = Query("original", pattern="^(original|full)$"), user: dict = Depends(current_user)):
    row = db.query_one("SELECT * FROM jobs WHERE id=? AND user_id=?", (job_id, user["id"]))
    if row is None or row["status"] != "completed":
        raise HTTPException(404, "This photo is not ready yet.")
    url = row["output_original_url"] if kind == "original" else row["output_full_url"]
    path = (settings.data_dir / url.removeprefix("/media/")).resolve()
    if settings.data_dir not in path.parents or not path.exists():
        raise HTTPException(404, "File not found.")
    name = f"{row['jewellery_type']}-{row['style']}-{job_id[:6]}{path.suffix}"
    return FileResponse(path, filename=name)


class ReportBody(BaseModel):
    message: str = Field(min_length=5, max_length=1000)


@router.post("/jobs/{job_id}/report")
def report_problem(job_id: str, body: ReportBody, user: dict = Depends(current_user)):
    row = db.query_one("SELECT id FROM jobs WHERE id=? AND user_id=?", (job_id, user["id"]))
    if row is None:
        raise HTTPException(404, "Photo not found.")
    if db.query_one("SELECT 1 FROM refund_tickets WHERE job_id=? AND status='open'", (job_id,)):
        raise HTTPException(409, "You already reported this photo. We will review it soon.")
    db.execute(
        "INSERT INTO refund_tickets(id, user_id, job_id, message, created_at) VALUES(?,?,?,?,?)",
        (uuid.uuid4().hex, user["id"], job_id, body.message.strip(), credits.now()),
    )
    return {"ok": True}


# ---------------------------------------------------------------- clean-up: delete your own photos and uploads

@router.delete("/jobs/{job_id}")
def delete_job(job_id: str, user: dict = Depends(current_user)):
    """Remove a finished photo (and its files). Credits are not refunded: use Report a problem for that."""
    row = db.query_one("SELECT * FROM jobs WHERE id=? AND user_id=?", (job_id, user["id"]))
    if row is None:
        raise HTTPException(404, "Photo not found.")
    if row["status"] in ("queued", "processing"):
        raise HTTPException(409, "This photo is still being made. Delete it when it finishes.")
    accounts.delete_job_files(dict(row))
    db.execute("DELETE FROM refund_tickets WHERE job_id=?", (job_id,))
    db.execute("DELETE FROM jobs WHERE id=?", (job_id,))
    return {"ok": True}


@router.get("/uploads")
def list_uploads(limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0), user: dict = Depends(current_user)):
    rows = db.query("SELECT id, url, width, height, created_at FROM uploads WHERE user_id=? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                    (user["id"], limit, offset))
    return [dict(r) for r in rows]


@router.delete("/uploads/{upload_id}")
def delete_upload(upload_id: str, user: dict = Depends(current_user)):
    row = db.query_one("SELECT * FROM uploads WHERE id=? AND user_id=?", (upload_id, user["id"]))
    if row is None:
        raise HTTPException(404, "Photo not found.")
    if db.query_one("SELECT 1 FROM jobs WHERE upload_id=?", (upload_id,)):
        raise HTTPException(409, "This photo is used by a finished photo. Delete that one first.")
    try:
        (settings.data_dir / row["path"]).unlink(missing_ok=True)
    except OSError:
        pass
    db.execute("DELETE FROM uploads WHERE id=?", (upload_id,))
    return {"ok": True}


@router.get("/tickets")
def my_tickets(user: dict = Depends(current_user)):
    rows = db.query("SELECT id, job_id, message, status, resolution, created_at, resolved_at FROM refund_tickets "
                    "WHERE user_id=? ORDER BY created_at DESC LIMIT 50", (user["id"],))
    return [dict(r) for r in rows]
