"""Settings the operator changes from the admin panel (no redeploy): payment details, prices, look, copy, switches.

Every setting has a default taken from the environment (see config.py / .env), and a value saved in the database
overrides it. Reading is one tiny SQLite query, so there is no cache to keep in step.
"""
from __future__ import annotations

import re
from typing import Any

from sqlalchemy import delete, select

from .config import settings
from .db import Pack, SiteSetting, session_scope

THEMES = ("royal", "pearl", "blush", "emerald")

# key -> (kind, max length / limit). kinds: str, bool, int, theme, digits, upi, email, list
SPEC: dict[str, tuple[str, int]] = {
    "brand_name": ("str", 40),
    "hero_title": ("str", 120),
    "hero_text": ("str", 300),
    "promo_enabled": ("bool", 0),
    "promo_text": ("str", 160),
    "theme_default": ("theme", 0),
    "theme_picker": ("bool", 0),
    "signup_credits": ("int", 50),
    "pay_upi_id": ("upi", 80),
    "pay_payee": ("str", 60),
    "pay_whatsapp": ("digits", 15),
    "pay_note": ("str", 200),
    "support_email": ("email", 120),
    "maintenance": ("bool", 0),
    "maintenance_message": ("str", 200),
    "disabled_styles": ("list", 20),
}

UPI_RE = re.compile(r"^[A-Za-z0-9.\-_]{2,64}@[A-Za-z][A-Za-z0-9.\-]{1,40}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SettingError(ValueError):
    """A value the admin typed is not acceptable. The message is shown to them."""


def defaults() -> dict[str, Any]:
    return {
        "brand_name": settings.brand_name,
        "hero_title": "",                      # empty = the built-in headline
        "hero_text": "",
        "promo_enabled": True,
        "promo_text": "",                      # empty = automatic text (free credits, or a plain line)
        "theme_default": "royal",
        "theme_picker": True,
        "signup_credits": settings.signup_credits,
        "pay_upi_id": settings.pay_upi_id,
        "pay_payee": settings.pay_payee,
        "pay_whatsapp": settings.pay_whatsapp,
        "pay_note": "",
        "support_email": "",
        "maintenance": False,
        "maintenance_message": "We are making a quick update. New photos will be back shortly.",
        "disabled_styles": [],
    }


def _decode(key: str, raw: str) -> Any:
    kind = SPEC[key][0]
    if kind == "bool":
        return raw == "1"
    if kind == "int":
        try:
            return int(raw)
        except ValueError:
            return defaults()[key]
    if kind == "list":
        return [x for x in raw.split(",") if x]
    return raw


def _encode(key: str, value: Any) -> str:
    kind = SPEC[key][0]
    if kind == "bool":
        return "1" if value else "0"
    if kind == "list":
        return ",".join(value)
    return str(value)


def get_all() -> dict[str, Any]:
    out = defaults()
    with session_scope() as session:
        rows = session.scalars(select(SiteSetting)).all()
        for row in rows:
            if row.key in SPEC:
                out[row.key] = _decode(row.key, row.value)
    return out


def get(key: str) -> Any:
    return get_all()[key]


def validate(values: dict[str, Any], style_keys: set[str]) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key, value in values.items():
        if key not in SPEC:
            raise SettingError(f"Unknown setting: {key}")
        kind, limit = SPEC[key]
        if kind == "bool":
            clean[key] = bool(value)
        elif kind == "int":
            try:
                n = int(value)
            except (TypeError, ValueError) as exc:
                raise SettingError("Free credits must be a whole number.") from exc
            if not 0 <= n <= limit:
                raise SettingError(f"Free credits must be between 0 and {limit}.")
            clean[key] = n
        elif kind == "theme":
            if value not in THEMES:
                raise SettingError("Choose one of the available looks.")
            clean[key] = value
        elif kind == "list":
            items = [str(x) for x in (value or [])]
            bad = [x for x in items if x not in style_keys]
            if bad:
                raise SettingError(f"Unknown look: {bad[0]}")
            clean[key] = items
        else:
            text = str(value or "").strip()
            if len(text) > limit:
                raise SettingError(f"Too long (at most {limit} characters).")
            if kind == "digits":
                text = "".join(ch for ch in text if ch.isdigit())
                if text and not 8 <= len(text) <= 15:
                    raise SettingError("WhatsApp number: country code and number, 8 to 15 digits, for example 919876543210.")
            elif kind == "upi" and text and not UPI_RE.match(text):
                raise SettingError("That does not look like a UPI id. It should look like name@bank.")
            elif kind == "email" and text and not EMAIL_RE.match(text):
                raise SettingError("That does not look like an email address.")
            elif key == "brand_name" and not text:
                raise SettingError("The brand name cannot be empty.")
            clean[key] = text
    return clean


def save(values: dict[str, Any], style_keys: set[str]) -> dict[str, Any]:
    from .credits import now

    clean = validate(values, style_keys)
    ts = now()
    with session_scope() as session:
        for key, value in clean.items():
            encoded = _encode(key, value)
            existing = session.get(SiteSetting, key)
            if existing is None:
                session.add(SiteSetting(key=key, value=encoded, updated_at=ts))
            else:
                existing.value = encoded
                existing.updated_at = ts
    return get_all()


def reset(keys: list[str] | None = None) -> None:
    with session_scope() as session:
        if keys is None:
            session.execute(delete(SiteSetting))
        else:
            session.execute(delete(SiteSetting).where(SiteSetting.key.in_(keys)))


def manual_pay() -> dict | None:
    """Payment details to show customers when there is no gateway; None when Razorpay is on or no UPI id is set."""
    if settings.razorpay_enabled:
        return None
    s = get_all()
    if not s["pay_upi_id"]:
        return None
    return {"upi_id": s["pay_upi_id"], "payee": s["pay_payee"] or s["brand_name"], "whatsapp": s["pay_whatsapp"] or None,
            "note": s["pay_note"] or None}


def payments_mode() -> str:
    if settings.razorpay_enabled:
        return "razorpay"
    if manual_pay():
        return "manual"
    return "dev" if settings.is_dev else "off"


# ---------------------------------------------------------------- credit packs

def seed_packs() -> None:
    with session_scope() as session:
        if session.scalar(select(Pack.key).limit(1)) is not None:
            return
        from .catalog import PACKAGES

        for i, p in enumerate(PACKAGES):
            session.add(
                Pack(
                    key=p["key"],
                    name=p["name"],
                    credits=p["credits"],
                    price_inr=int(p["amount_inr"]),
                    list_price_inr=None,
                    badge=p.get("badge"),
                    intro=1 if p.get("intro") else 0,
                    active=1,
                    sort=i,
                )
            )


def _pack_out(r: Pack) -> dict:
    price, listed = int(r.price_inr), r.list_price_inr
    off = round((1 - price / listed) * 100) if listed and listed > price else 0
    return {"key": r.key, "name": r.name, "credits": r.credits, "amount_inr": price,
            "list_price_inr": int(listed) if listed and listed > price else None, "discount_pct": off,
            "badge": r.badge, "intro": bool(r.intro), "active": bool(r.active)}


def packs(active_only: bool = True) -> list[dict]:
    stmt = select(Pack)
    if active_only:
        stmt = stmt.where(Pack.active == 1)
    stmt = stmt.order_by(Pack.sort, Pack.key)
    with session_scope() as session:
        return [_pack_out(r) for r in session.scalars(stmt).all()]


def pack(key: str) -> dict | None:
    with session_scope() as session:
        r = session.scalar(select(Pack).where(Pack.key == key, Pack.active == 1))
        return _pack_out(r) if r else None


def save_packs(items: list[dict]) -> list[dict]:
    if not items:
        raise SettingError("Keep at least one credit pack.")
    clean, seen = [], set()
    for i, p in enumerate(items):
        name = str(p.get("name") or "").strip()
        if not name or len(name) > 40:
            raise SettingError("Every pack needs a name (at most 40 characters).")
        try:
            credits_n, price = int(p.get("credits")), int(p.get("amount_inr"))
        except (TypeError, ValueError) as exc:
            raise SettingError(f"{name}: credits and price must be whole numbers.") from exc
        if credits_n < 1 or credits_n > 100000:
            raise SettingError(f"{name}: credits must be at least 1.")
        if price < 1 or price > 10_000_000:
            raise SettingError(f"{name}: the price must be at least ₹1.")
        listed_raw = p.get("list_price_inr")
        listed = None
        if listed_raw not in (None, "", 0):
            try:
                listed = int(listed_raw)
            except (TypeError, ValueError) as exc:
                raise SettingError(f"{name}: the original price must be a whole number.") from exc
            if listed <= price:
                raise SettingError(f"{name}: the original price must be higher than the selling price, or left empty.")
        key = re.sub(r"[^a-z0-9]+", "-", str(p.get("key") or name).lower()).strip("-")[:32] or f"pack-{i + 1}"
        while key in seen:
            key = f"{key[:28]}-{i + 1}"
        seen.add(key)
        badge = str(p.get("badge") or "").strip()[:40] or None
        clean.append((key, name, credits_n, price, listed, badge, 1 if p.get("intro") else 0, 1 if p.get("active", True) else 0, i))
    if not any(c[7] for c in clean):
        raise SettingError("At least one pack must be active.")
    with session_scope() as session:
        session.execute(delete(Pack))
        for key, name, credits_n, price, listed, badge, intro, active, sort in clean:
            session.add(
                Pack(
                    key=key, name=name, credits=credits_n, price_inr=price,
                    list_price_inr=listed, badge=badge, intro=intro, active=active, sort=sort,
                )
            )
    return packs(active_only=False)


def reset_packs() -> list[dict]:
    with session_scope() as session:
        session.execute(delete(Pack))
    seed_packs()
    return packs(active_only=False)
