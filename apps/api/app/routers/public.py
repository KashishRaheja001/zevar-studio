from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import func, select

from .. import site
from ..catalog import FORMATS, JEWELLERY_TYPES, QUALITY, STYLES
from ..config import settings
from ..db import Job, User, session_scope
from ..pipeline import providers

router = APIRouter(prefix="/api", tags=["public"])


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/config")
def config():
    """Everything the website needs to render the studio, with no secrets."""
    s = site.get_all()
    off = set(s["disabled_styles"])
    mp = site.manual_pay()
    return {
        "brand": s["brand_name"],
        "env": settings.env,
        "signup_credits": s["signup_credits"],
        "razorpay_key_id": settings.razorpay_key_id or None,
        "payments": site.payments_mode(),
        "manual_pay": mp,
        "provider": settings.provider,
        "hero_title": s["hero_title"] or None,
        "hero_text": s["hero_text"] or None,
        "promo_text": (s["promo_text"] or None) if s["promo_enabled"] else None,
        "promo_enabled": s["promo_enabled"],
        "theme": s["theme_default"],
        "theme_picker": s["theme_picker"],
        "support_email": s["support_email"] or None,
        "maintenance": {"on": s["maintenance"], "message": s["maintenance_message"]} if s["maintenance"] else None,
        "jewellery_types": [{k: t[k] for k in ("key", "label", "sub", "hindi")} for t in JEWELLERY_TYPES],
        "styles": [{**{k: st[k] for k in ("key", "label", "desc")}, "available": providers.supports_style(st["key"]) and st["key"] not in off}
                   for st in STYLES],
        "exact_piece_styles": [st["key"] for st in STYLES if providers.hybrid_active()
                               and st["key"] not in off and providers.exact_available(st["key"])],
        "google_ai": providers.hybrid_active() or any(p.name == "gemini" for p in providers.provider_chain()),
        "formats": FORMATS,
        "quality": QUALITY,
        "packages": site.packs(),
    }


@router.get("/public/showcase")
def showcase():
    """Photos an admin has featured. Empty on a fresh install; the landing page has its own demo."""
    with session_scope() as session:
        rows = session.scalars(
            select(Job)
            .where(Job.featured == 1, Job.status == "completed")
            .order_by(Job.completed_at.desc())
            .limit(12)
        ).all()
        jewellers = int(session.scalar(select(func.count()).select_from(User)) or 0)
        return {
            "jewellers": jewellers,
            "images": [
                {"input_url": r.input_url, "display_url": r.output_full_url,
                 "thumb_url": r.output_thumb_url, "piece": r.jewellery_type}
                for r in rows
            ],
        }
