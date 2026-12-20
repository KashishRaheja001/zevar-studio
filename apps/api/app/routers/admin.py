from __future__ import annotations

import io
import time
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from PIL import Image, ImageDraw
from pydantic import BaseModel, Field
from sqlalchemy import case, delete, func, select, update

from .. import accounts, credits, prompts, site
from ..catalog import JEWELLERY_TYPES, STYLE_BY_KEY, STYLES, TYPE_BY_KEY
from ..db import Job, JobUpload, Ledger, Order, PromptOverride, RefundTicket, User, model_to_dict, session_scope
from ..deps import admin_user, safe_origin
from ..pipeline import PipelineError, engine, providers, qa
from ..prompts import build_prompt
from .auth import EMAIL_RE

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(admin_user)])


@router.get("/stats")
def stats():
    since7 = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    with session_scope() as session:
        by_provider = session.execute(
            select(func.coalesce(Job.provider, "-").label("provider"), func.count().label("n")).group_by(Job.provider)
        ).all()
        return {
            "users_total": int(session.scalar(select(func.count()).select_from(User)) or 0),
            "signups_7d": int(session.scalar(select(func.count()).select_from(User).where(User.created_at >= since7)) or 0),
            "jobs_total": int(session.scalar(select(func.count()).select_from(Job)) or 0),
            "jobs_7d": int(session.scalar(select(func.count()).select_from(Job).where(Job.created_at >= since7)) or 0),
            "failed_7d": int(
                session.scalar(select(func.count()).select_from(Job).where(Job.status == "failed", Job.created_at >= since7)) or 0
            ),
            "active_now": int(
                session.scalar(select(func.count()).select_from(Job).where(Job.status.in_(("queued", "processing")))) or 0
            ),
            "revenue_inr": float(
                session.scalar(select(func.coalesce(func.sum(Order.amount_inr), 0)).where(Order.status == "paid")) or 0
            ),
            "avg_duration_s": float(
                session.scalar(select(func.coalesce(func.avg(Job.duration_s), 0)).where(Job.status == "completed")) or 0
            ),
            "providers": [{"provider": p, "n": int(n)} for p, n in by_provider],
        }


@router.get("/users")
def users(q: str = Query("", max_length=100), limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    like = f"%{q.strip().lower()}%"
    job_counts = select(Job.user_id, func.count().label("jobs")).group_by(Job.user_id).subquery()
    with session_scope() as session:
        rows = session.execute(
            select(User, func.coalesce(job_counts.c.jobs, 0).label("jobs"))
            .outerjoin(job_counts, job_counts.c.user_id == User.id)
            .where(func.lower(User.email).like(like))
            .order_by(User.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
        return [
            {
                "id": u.id, "email": u.email, "name": u.name, "credits": u.credits,
                "is_admin": u.is_admin, "suspended": u.suspended, "has_purchased": u.has_purchased,
                "created_at": u.created_at, "jobs": int(n),
            }
            for u, n in rows
        ]


class GrantBody(BaseModel):
    user_id: str
    amount: int = Field(ge=-1000, le=100000)
    note: str = Field(default="", max_length=200)


@router.post("/users/credits")
def grant(body: GrantBody, admin: dict = Depends(admin_user)):
    with session_scope() as session:
        if session.get(User, body.user_id) is None:
            raise HTTPException(404, "User not found.")
    if body.amount == 0:
        raise HTTPException(422, "Amount must not be zero.")
    if body.amount < 0:
        if not credits.spend(body.user_id, -body.amount, "admin_adjust", admin["email"]):
            raise HTTPException(409, "The user does not have that many credits.")
        with session_scope() as session:
            balance = int(session.scalar(select(User.credits).where(User.id == body.user_id)) or 0)
    else:
        balance = credits.grant(body.user_id, body.amount, "admin_grant", body.note or admin["email"])
    return {"credits": balance}


class SuspendBody(BaseModel):
    user_id: str
    suspended: bool


@router.post("/users/suspend")
def suspend(body: SuspendBody):
    with session_scope() as session:
        session.execute(update(User).where(User.id == body.user_id).values(suspended=1 if body.suspended else 0))
    return {"ok": True}


@router.get("/jobs")
def recent_jobs(limit: int = Query(50, ge=1, le=200), status: str = Query("", max_length=20)):
    stmt = select(Job, User.email).join(User, User.id == Job.user_id)
    if status:
        stmt = stmt.where(Job.status == status)
    stmt = stmt.order_by(Job.created_at.desc()).limit(limit)
    with session_scope() as session:
        rows = session.execute(stmt).all()
        return [
            {
                "id": j.id, "email": email, "status": j.status, "jewellery_type": j.jewellery_type,
                "style": j.style, "output_format": j.output_format, "quality": j.quality,
                "provider": j.provider, "duration_s": j.duration_s, "error_message": j.error_message,
                "created_at": j.created_at, "featured": j.featured, "input_url": j.input_url,
                "output_thumb_url": j.output_thumb_url, "qa_json": j.qa_json,
            }
            for j, email in rows
        ]


class FeatureBody(BaseModel):
    featured: bool


@router.post("/jobs/{job_id}/feature")
def feature(job_id: str, body: FeatureBody):
    with session_scope() as session:
        session.execute(update(Job).where(Job.id == job_id).values(featured=1 if body.featured else 0))
    return {"ok": True}


@router.get("/provider")
def provider_status():
    return providers.status()


@router.post("/provider/test")
def provider_test():
    img = Image.new("RGB", (900, 1200), (214, 210, 202))
    d = ImageDraw.Draw(img)
    d.polygon([(220, 1200), (260, 820), (450, 720), (640, 820), (680, 1200)], fill=(53, 80, 74))
    d.arc((260, 560, 640, 1000), 15, 165, fill=(190, 148, 55), width=18)
    d.ellipse((380, 900, 520, 1040), fill=(190, 148, 55))
    d.ellipse((425, 945, 475, 995), fill=(163, 18, 60))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    jpeg = buf.getvalue()

    prompt = build_prompt("necklace", "studio", "square", palette_names=["antique gold", "ruby red"])
    started = time.monotonic()
    try:
        data, name = engine._render_once(prompt, jpeg, "1:1", "studio", "necklace")
    except PipelineError as exc:
        cause = str(exc.__cause__ or exc)
        raise HTTPException(502, f"The provider call failed: {cause}") from exc
    seconds = round(time.monotonic() - started, 1)
    check = qa.inspect(jpeg, data)

    from .. import storage

    out_buf = io.BytesIO()
    Image.open(io.BytesIO(data)).convert("RGB").save(out_buf, format="WEBP", quality=88)
    url = storage.upload_bytes(out_buf.getvalue(), f"generated/admin-test/test-{uuid.uuid4().hex[:8]}.webp", content_type="image/webp")
    return {"provider": name, "seconds": seconds, "qa": check.as_dict(), "url": url}


@router.get("/prompts")
def list_prompts():
    with session_scope() as session:
        overrides = {(r.jewellery_type, r.style): r for r in session.scalars(select(PromptOverride)).all()}
    out = []
    for t in JEWELLERY_TYPES:
        for s in STYLES:
            ov = overrides.get((t["key"], s["key"]))
            out.append({
                "jewellery_type": t["key"], "style": s["key"],
                "scene_text": ov.scene_text if ov else s["scene"],
                "overridden": ov is not None, "version": ov.version if ov else 0,
            })
    return out


class PromptBody(BaseModel):
    jewellery_type: str
    style: str
    scene_text: str = Field(min_length=20, max_length=4000)
    note: str = Field(default="", max_length=300)


def _validate_pair(jewellery_type: str, style: str) -> None:
    if jewellery_type not in TYPE_BY_KEY or style not in STYLE_BY_KEY:
        raise HTTPException(422, "Unknown jewellery type or look.")


@router.put("/prompts")
def save_prompt(body: PromptBody, admin: dict = Depends(admin_user)):
    _validate_pair(body.jewellery_type, body.style)
    version = prompts.set_scene_override(body.jewellery_type, body.style, body.scene_text.strip(), body.note, admin["email"])
    return {"version": version}


@router.delete("/prompts")
def reset_prompt(jewellery_type: str, style: str):
    _validate_pair(jewellery_type, style)
    prompts.clear_scene_override(jewellery_type, style)
    return {"ok": True}


@router.get("/prompts/preview")
def preview_prompt(jewellery_type: str, style: str, output_format: str = "catalogue"):
    _validate_pair(jewellery_type, style)
    return {"prompt": prompts.build_prompt(jewellery_type, style, output_format, palette_names=["antique gold", "ruby red"])}


@router.get("/tickets")
def tickets():
    with session_scope() as session:
        open_first = case((RefundTicket.status == "open", 0), else_=1)
        rows = session.execute(
            select(RefundTicket, User.email)
            .join(User, User.id == RefundTicket.user_id)
            .order_by(open_first, RefundTicket.created_at.desc())
            .limit(100)
        ).all()
        return [{**(model_to_dict(t) or {}), "email": email} for t, email in rows]


class ResolveBody(BaseModel):
    refund: bool
    resolution: str = Field(default="", max_length=500)


@router.post("/tickets/{ticket_id}/resolve")
def resolve(ticket_id: str, body: ResolveBody):
    with session_scope() as session:
        ticket = session.get(RefundTicket, ticket_id)
        if ticket is None or ticket.status != "open":
            raise HTTPException(404, "Open ticket not found.")
        job_id = ticket.job_id
    refunded = False
    if body.refund and job_id:
        refunded = credits.refund_job(job_id)
    with session_scope() as session:
        session.execute(
            update(RefundTicket)
            .where(RefundTicket.id == ticket_id)
            .values(
                status="resolved",
                resolution=body.resolution or ("Credit returned" if refunded else "Reviewed"),
                resolved_at=credits.now(),
            )
        )
    return {"refunded": refunded}


class SettingsBody(BaseModel):
    values: dict


class PacksBody(BaseModel):
    packs: list[dict] = Field(max_length=12)


def _site_view() -> dict:
    return {
        "settings": site.get_all(),
        "defaults": site.defaults(),
        "packs": site.packs(active_only=False),
        "themes": [{"key": k} for k in site.THEMES],
        "styles": [{"key": s["key"], "label": s["label"], "supported": providers.supports_style(s["key"])} for s in STYLES],
        "payments": site.payments_mode(),
    }


@router.get("/site")
def site_get():
    return _site_view()


@router.put("/site")
def site_save(body: SettingsBody):
    try:
        site.save(body.values, set(STYLE_BY_KEY))
    except site.SettingError as exc:
        raise HTTPException(422, str(exc)) from exc
    return _site_view()


@router.post("/site/reset")
def site_reset():
    site.reset()
    return _site_view()


@router.put("/packs")
def packs_save(body: PacksBody):
    try:
        site.save_packs(body.packs)
    except site.SettingError as exc:
        raise HTTPException(422, str(exc)) from exc
    return _site_view()


@router.post("/packs/reset")
def packs_reset():
    site.reset_packs()
    return _site_view()


class NewUserBody(BaseModel):
    email: str = Field(max_length=254)
    name: str = Field(default="", max_length=80)
    credits: int = Field(default=0, ge=0, le=100000)
    is_admin: bool = False


def _origin(request: Request) -> str:
    return safe_origin(request)


@router.post("/users")
def user_create(body: NewUserBody, request: Request, admin: dict = Depends(admin_user)):
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "Enter a valid email address.")
    with session_scope() as session:
        if session.scalar(select(User.id).where(User.email == email)) is not None:
            raise HTTPException(409, "An account with this email already exists.")
        user_id = uuid.uuid4().hex
        session.add(
            User(
                id=user_id, email=email, name=body.name.strip(),
                password_hash="locked$", credits=0, is_admin=1 if body.is_admin else 0,
                created_at=credits.now(),
            )
        )
    if body.credits:
        credits.grant(user_id, body.credits, "admin_grant", admin["email"])
    link = accounts.make_reset_link(user_id, _origin(request))
    emailed = accounts.send_reset_email(email, link)
    return {"id": user_id, "email": email, "reset_link": link, "emailed": emailed}


@router.get("/users/{user_id}")
def user_detail(user_id: str):
    with session_scope() as session:
        u = session.get(User, user_id)
        if u is None:
            raise HTTPException(404, "User not found.")
        ledger = session.scalars(
            select(Ledger).where(Ledger.user_id == user_id).order_by(Ledger.id.desc()).limit(50)
        ).all()
        user_orders = session.scalars(
            select(Order).where(Order.user_id == user_id).order_by(Order.created_at.desc()).limit(50)
        ).all()
        n_jobs = int(session.scalar(select(func.count()).select_from(Job).where(Job.user_id == user_id)) or 0)
        return {
            "id": u.id, "email": u.email, "name": u.name, "credits": u.credits,
            "is_admin": u.is_admin, "suspended": u.suspended, "has_purchased": u.has_purchased,
            "created_at": u.created_at,
            "ledger": [{"delta": r.delta, "reason": r.reason, "ref": r.ref, "created_at": r.created_at} for r in ledger],
            "orders": [
                {
                    "id": o.id, "package_key": o.package_key, "credits": o.credits, "amount_inr": o.amount_inr,
                    "status": o.status, "kind": o.kind, "created_at": o.created_at, "paid_at": o.paid_at,
                }
                for o in user_orders
            ],
            "jobs": n_jobs,
        }


class UserPatch(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    email: str | None = Field(default=None, max_length=254)
    is_admin: bool | None = None


@router.patch("/users/{user_id}")
def user_update(user_id: str, body: UserPatch, admin: dict = Depends(admin_user)):
    with session_scope() as session:
        u = session.get(User, user_id)
        if u is None:
            raise HTTPException(404, "User not found.")
        if body.name is not None:
            u.name = body.name.strip()
        if body.email is not None:
            email = body.email.strip().lower()
            if not EMAIL_RE.match(email):
                raise HTTPException(422, "Enter a valid email address.")
            if session.scalar(select(User.id).where(User.email == email, User.id != user_id)) is not None:
                raise HTTPException(409, "Another account already uses this email.")
            u.email = email
        if body.is_admin is not None:
            if user_id == admin["id"] and not body.is_admin:
                raise HTTPException(409, "You cannot remove your own admin access.")
            u.is_admin = 1 if body.is_admin else 0
    return user_detail(user_id)


@router.delete("/users/{user_id}")
def user_delete(user_id: str, admin: dict = Depends(admin_user)):
    if user_id == admin["id"]:
        raise HTTPException(409, "You cannot delete your own account here.")
    with session_scope() as session:
        if session.get(User, user_id) is None:
            raise HTTPException(404, "User not found.")
    accounts.delete_user(user_id)
    return {"ok": True}


@router.post("/users/{user_id}/reset-link")
def user_reset_link(user_id: str, request: Request):
    with session_scope() as session:
        u = session.get(User, user_id)
        if u is None:
            raise HTTPException(404, "User not found.")
        email = u.email
    link = accounts.make_reset_link(user_id, _origin(request))
    return {"reset_link": link, "emailed": accounts.send_reset_email(email, link)}


@router.delete("/jobs/{job_id}")
def job_delete(job_id: str):
    with session_scope() as session:
        row = session.get(Job, job_id)
        if row is None:
            raise HTTPException(404, "Photo not found.")
        if row.status in ("queued", "processing"):
            raise HTTPException(409, "This photo is still being made.")
        job_dict = model_to_dict(row)
        session.execute(delete(RefundTicket).where(RefundTicket.job_id == job_id))
        session.execute(delete(JobUpload).where(JobUpload.job_id == job_id))
        session.execute(delete(Job).where(Job.id == job_id))
    assert job_dict is not None
    accounts.delete_job_files(job_dict)
    return {"ok": True}


@router.get("/orders")
def orders(status: str = Query("", max_length=20), limit: int = Query(100, ge=1, le=300)):
    stmt = select(Order, User.email).outerjoin(User, User.id == Order.user_id)
    if status:
        stmt = stmt.where(Order.status == status)
    stmt = stmt.order_by(Order.created_at.desc()).limit(limit)
    with session_scope() as session:
        rows = session.execute(stmt).all()
        return [
            {
                "id": o.id, "user_id": o.user_id, "email": email, "package_key": o.package_key,
                "credits": o.credits, "amount_inr": o.amount_inr, "status": o.status,
                "kind": o.kind, "payment_id": o.payment_id, "created_at": o.created_at, "paid_at": o.paid_at,
            }
            for o, email in rows
        ]


@router.post("/orders/{order_id}/approve")
def order_approve(order_id: str, admin: dict = Depends(admin_user)):
    with session_scope() as session:
        o = session.get(Order, order_id)
        if o is None:
            raise HTTPException(404, "Order not found.")
        if o.status == "paid":
            raise HTTPException(409, "This order is already approved.")
        if o.status == "rejected":
            raise HTTPException(409, "This order was rejected.")
    from .credits import _fulfil

    _fulfil(order_id, f"manual:{admin['email']}")
    return {"ok": True}


@router.post("/orders/{order_id}/reject")
def order_reject(order_id: str):
    with session_scope() as session:
        res = session.execute(
            update(Order)
            .where(Order.id == order_id, Order.status == "awaiting_payment")
            .values(status="rejected")
        )
        if res.rowcount != 1:
            raise HTTPException(409, "Only an order that is waiting for payment can be rejected.")
    return {"ok": True}
