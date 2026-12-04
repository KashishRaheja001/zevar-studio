from __future__ import annotations

import io
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from PIL import Image, ImageDraw
from pydantic import BaseModel, Field

from .. import accounts, credits, db, prompts, site
from ..catalog import STYLE_BY_KEY, STYLES, TYPE_BY_KEY, JEWELLERY_TYPES
from ..config import settings
from ..deps import admin_user
from .auth import EMAIL_RE
from ..pipeline import PipelineError, engine, providers, qa
from ..prompts import build_prompt

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(admin_user)])


@router.get("/stats")
def stats():
    def one(sql: str, params: tuple = ()) -> int:
        return int(db.query_one(sql, params)["n"])

    since7 = "datetime('now','-7 days')"
    by_provider = db.query("SELECT COALESCE(provider,'-') AS provider, COUNT(*) AS n FROM jobs GROUP BY provider")
    return {
        "users_total": one("SELECT COUNT(*) AS n FROM users"),
        "signups_7d": one(f"SELECT COUNT(*) AS n FROM users WHERE created_at >= {since7}"),
        "jobs_total": one("SELECT COUNT(*) AS n FROM jobs"),
        "jobs_7d": one(f"SELECT COUNT(*) AS n FROM jobs WHERE created_at >= {since7}"),
        "failed_7d": one(f"SELECT COUNT(*) AS n FROM jobs WHERE status='failed' AND created_at >= {since7}"),
        "active_now": one("SELECT COUNT(*) AS n FROM jobs WHERE status IN ('queued','processing')"),
        "revenue_inr": float(db.query_one("SELECT COALESCE(SUM(amount_inr),0) AS n FROM orders WHERE status='paid'")["n"]),
        "avg_duration_s": float(db.query_one("SELECT COALESCE(AVG(duration_s),0) AS n FROM jobs WHERE status='completed'")["n"]),
        "providers": [dict(r) for r in by_provider],
    }


@router.get("/users")
def users(q: str = Query("", max_length=100), limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)):
    like = f"%{q.strip().lower()}%"
    rows = db.query(
        "SELECT u.id, u.email, u.name, u.credits, u.is_admin, u.suspended, u.has_purchased, u.created_at, "
        "(SELECT COUNT(*) FROM jobs j WHERE j.user_id=u.id) AS jobs "
        "FROM users u WHERE lower(u.email) LIKE ? ORDER BY u.created_at DESC LIMIT ? OFFSET ?",
        (like, limit, offset),
    )
    return [dict(r) for r in rows]


class GrantBody(BaseModel):
    user_id: str
    amount: int = Field(ge=-1000, le=100000)
    note: str = Field(default="", max_length=200)


@router.post("/users/credits")
def grant(body: GrantBody, admin: dict = Depends(admin_user)):
    if not db.query_one("SELECT 1 FROM users WHERE id=?", (body.user_id,)):
        raise HTTPException(404, "User not found.")
    if body.amount == 0:
        raise HTTPException(422, "Amount must not be zero.")
    if body.amount < 0:
        if not credits.spend(body.user_id, -body.amount, "admin_adjust", admin["email"]):
            raise HTTPException(409, "The user does not have that many credits.")
        balance = db.query_one("SELECT credits FROM users WHERE id=?", (body.user_id,))["credits"]
    else:
        balance = credits.grant(body.user_id, body.amount, "admin_grant", body.note or admin["email"])
    return {"credits": balance}


class SuspendBody(BaseModel):
    user_id: str
    suspended: bool


@router.post("/users/suspend")
def suspend(body: SuspendBody):
    db.execute("UPDATE users SET suspended=? WHERE id=?", (1 if body.suspended else 0, body.user_id))
    return {"ok": True}


@router.get("/jobs")
def recent_jobs(limit: int = Query(50, ge=1, le=200), status: str = Query("", max_length=20)):
    if status:
        rows = db.query(
            "SELECT j.*, u.email FROM jobs j JOIN users u ON u.id=j.user_id WHERE j.status=? ORDER BY j.created_at DESC LIMIT ?",
            (status, limit),
        )
    else:
        rows = db.query(
            "SELECT j.*, u.email FROM jobs j JOIN users u ON u.id=j.user_id ORDER BY j.created_at DESC LIMIT ?", (limit,)
        )
    return [
        {k: r[k] for k in ("id", "email", "status", "jewellery_type", "style", "output_format", "quality", "provider",
                           "duration_s", "error_message", "created_at", "featured", "input_url", "output_thumb_url", "qa_json")}
        for r in rows
    ]


class FeatureBody(BaseModel):
    featured: bool


@router.post("/jobs/{job_id}/feature")
def feature(job_id: str, body: FeatureBody):
    db.execute("UPDATE jobs SET featured=? WHERE id=?", (1 if body.featured else 0, job_id))
    return {"ok": True}


# ---- image provider -------------------------------------------------------------------------------------------

@router.get("/provider")
def provider_status():
    return providers.status()


@router.post("/provider/test")
def provider_test():
    """Run one small render through the live provider chain to prove keys, model name and QA work.

    Uses a synthetic placeholder image, so judge plumbing here, not photo quality (use scripts/try_provider.py for that).
    It costs one provider call.
    """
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

    out_dir = settings.generated_dir / "admin-test"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"test-{uuid.uuid4().hex[:8]}.webp"
    Image.open(io.BytesIO(data)).convert("RGB").save(out_path, format="WEBP", quality=88)
    return {
        "provider": name, "seconds": seconds, "qa": check.as_dict(),
        "url": f"/media/{out_path.relative_to(settings.data_dir).as_posix()}",
    }


# ---- prompt library -------------------------------------------------------------------------------------------

@router.get("/prompts")
def list_prompts():
    overrides = {(r["jewellery_type"], r["style"]): r for r in db.query("SELECT * FROM prompt_overrides")}
    out = []
    for t in JEWELLERY_TYPES:
        for s in STYLES:
            ov = overrides.get((t["key"], s["key"]))
            out.append({
                "jewellery_type": t["key"], "style": s["key"],
                "scene_text": ov["scene_text"] if ov else s["scene"],
                "overridden": ov is not None, "version": ov["version"] if ov else 0,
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


# ---- refund tickets -------------------------------------------------------------------------------------------

@router.get("/tickets")
def tickets():
    rows = db.query(
        "SELECT t.*, u.email FROM refund_tickets t JOIN users u ON u.id=t.user_id ORDER BY t.status='open' DESC, t.created_at DESC LIMIT 100"
    )
    return [dict(r) for r in rows]


class ResolveBody(BaseModel):
    refund: bool
    resolution: str = Field(default="", max_length=500)


@router.post("/tickets/{ticket_id}/resolve")
def resolve(ticket_id: str, body: ResolveBody):
    ticket = db.query_one("SELECT * FROM refund_tickets WHERE id=?", (ticket_id,))
    if ticket is None or ticket["status"] != "open":
        raise HTTPException(404, "Open ticket not found.")
    refunded = False
    if body.refund and ticket["job_id"]:
        refunded = credits.refund_job(ticket["job_id"])
    db.execute(
        "UPDATE refund_tickets SET status='resolved', resolution=?, resolved_at=? WHERE id=?",
        (body.resolution or ("Credit returned" if refunded else "Reviewed"), credits.now(), ticket_id),
    )
    return {"refunded": refunded}


# ---------------------------------------------------------------- site settings and pricing (no redeploy needed)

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


# ---------------------------------------------------------------- people: create, read, update, delete, reset password

class NewUserBody(BaseModel):
    email: str = Field(max_length=254)
    name: str = Field(default="", max_length=80)
    credits: int = Field(default=0, ge=0, le=100000)
    is_admin: bool = False


def _origin(request: Request) -> str:
    return request.headers.get("origin") or str(request.base_url)


@router.post("/users")
def user_create(body: NewUserBody, request: Request, admin: dict = Depends(admin_user)):
    """Make an account for someone (for example after they pay on WhatsApp). They get a link to choose their own password."""
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "Enter a valid email address.")
    if db.query_one("SELECT 1 FROM users WHERE email=?", (email,)):
        raise HTTPException(409, "An account with this email already exists.")
    user_id = uuid.uuid4().hex
    db.execute("INSERT INTO users(id, email, name, password_hash, credits, is_admin, created_at) VALUES(?,?,?,?,?,?,?)",
               (user_id, email, body.name.strip(), "locked$", 0, 1 if body.is_admin else 0, credits.now()))
    if body.credits:
        credits.grant(user_id, body.credits, "admin_grant", admin["email"])
    link = accounts.make_reset_link(user_id, _origin(request))
    emailed = accounts.send_reset_email(email, link)
    return {"id": user_id, "email": email, "reset_link": link, "emailed": emailed}


@router.get("/users/{user_id}")
def user_detail(user_id: str):
    u = db.query_one("SELECT id, email, name, credits, is_admin, suspended, has_purchased, created_at FROM users WHERE id=?", (user_id,))
    if u is None:
        raise HTTPException(404, "User not found.")
    return {
        **dict(u),
        "ledger": [dict(r) for r in db.query("SELECT delta, reason, ref, created_at FROM ledger WHERE user_id=? ORDER BY id DESC LIMIT 50", (user_id,))],
        "orders": [dict(r) for r in db.query("SELECT id, package_key, credits, amount_inr, status, kind, created_at, paid_at FROM orders "
                                             "WHERE user_id=? ORDER BY created_at DESC LIMIT 50", (user_id,))],
        "jobs": int(db.query_one("SELECT COUNT(*) AS n FROM jobs WHERE user_id=?", (user_id,))["n"]),
    }


class UserPatch(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    email: str | None = Field(default=None, max_length=254)
    is_admin: bool | None = None


@router.patch("/users/{user_id}")
def user_update(user_id: str, body: UserPatch, admin: dict = Depends(admin_user)):
    if db.query_one("SELECT 1 FROM users WHERE id=?", (user_id,)) is None:
        raise HTTPException(404, "User not found.")
    if body.name is not None:
        db.execute("UPDATE users SET name=? WHERE id=?", (body.name.strip(), user_id))
    if body.email is not None:
        email = body.email.strip().lower()
        if not EMAIL_RE.match(email):
            raise HTTPException(422, "Enter a valid email address.")
        if db.query_one("SELECT 1 FROM users WHERE email=? AND id<>?", (email, user_id)):
            raise HTTPException(409, "Another account already uses this email.")
        db.execute("UPDATE users SET email=? WHERE id=?", (email, user_id))
    if body.is_admin is not None:
        if user_id == admin["id"] and not body.is_admin:
            raise HTTPException(409, "You cannot remove your own admin access.")
        db.execute("UPDATE users SET is_admin=? WHERE id=?", (1 if body.is_admin else 0, user_id))
    return user_detail(user_id)


@router.delete("/users/{user_id}")
def user_delete(user_id: str, admin: dict = Depends(admin_user)):
    if user_id == admin["id"]:
        raise HTTPException(409, "You cannot delete your own account here.")
    if db.query_one("SELECT 1 FROM users WHERE id=?", (user_id,)) is None:
        raise HTTPException(404, "User not found.")
    accounts.delete_user(user_id)
    return {"ok": True}


@router.post("/users/{user_id}/reset-link")
def user_reset_link(user_id: str, request: Request):
    """A one-hour link the person can use to choose a new password. Email it if mail is set up, or send it on WhatsApp."""
    u = db.query_one("SELECT id, email FROM users WHERE id=?", (user_id,))
    if u is None:
        raise HTTPException(404, "User not found.")
    link = accounts.make_reset_link(user_id, _origin(request))
    return {"reset_link": link, "emailed": accounts.send_reset_email(u["email"], link)}


@router.delete("/jobs/{job_id}")
def job_delete(job_id: str):
    row = db.query_one("SELECT * FROM jobs WHERE id=?", (job_id,))
    if row is None:
        raise HTTPException(404, "Photo not found.")
    if row["status"] in ("queued", "processing"):
        raise HTTPException(409, "This photo is still being made.")
    accounts.delete_job_files(dict(row))
    db.execute("DELETE FROM refund_tickets WHERE job_id=?", (job_id,))
    db.execute("DELETE FROM jobs WHERE id=?", (job_id,))
    return {"ok": True}


# ---------------------------------------------------------------- orders (manual UPI payments waiting for you)

@router.get("/orders")
def orders(status: str = Query("", max_length=20), limit: int = Query(100, ge=1, le=300)):
    where, params = ("WHERE o.status=?", (status,)) if status else ("", ())
    rows = db.query(
        "SELECT o.id, o.user_id, u.email, o.package_key, o.credits, o.amount_inr, o.status, o.kind, o.payment_id, o.created_at, o.paid_at "
        f"FROM orders o LEFT JOIN users u ON u.id=o.user_id {where} ORDER BY o.created_at DESC LIMIT ?", (*params, limit))
    return [dict(r) for r in rows]


@router.post("/orders/{order_id}/approve")
def order_approve(order_id: str, admin: dict = Depends(admin_user)):
    """You saw the money arrive: add the credits and mark the order paid. Safe to press twice."""
    o = db.query_one("SELECT status FROM orders WHERE id=?", (order_id,))
    if o is None:
        raise HTTPException(404, "Order not found.")
    if o["status"] == "paid":
        raise HTTPException(409, "This order is already approved.")
    if o["status"] == "rejected":
        raise HTTPException(409, "This order was rejected.")
    from .credits import _fulfil

    _fulfil(order_id, f"manual:{admin['email']}")
    return {"ok": True}


@router.post("/orders/{order_id}/reject")
def order_reject(order_id: str):
    n = db.execute("UPDATE orders SET status='rejected' WHERE id=? AND status='awaiting_payment'", (order_id,))
    if not n:
        raise HTTPException(409, "Only an order that is waiting for payment can be rejected.")
    return {"ok": True}
