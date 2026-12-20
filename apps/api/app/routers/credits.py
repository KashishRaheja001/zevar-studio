from __future__ import annotations

import hashlib
import hmac
import json
import uuid

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from .. import credits, site
from ..config import settings
from ..db import Ledger, Order, User, session_scope
from ..deps import current_user

router = APIRouter(prefix="/api/credits", tags=["credits"])


@router.get("/packages")
def packages():
    return site.packs()


@router.get("/orders")
def my_orders(user: dict = Depends(current_user)):
    with session_scope() as session:
        rows = session.scalars(
            select(Order).where(Order.user_id == user["id"]).order_by(Order.created_at.desc()).limit(50)
        ).all()
        return [
            {
                "id": r.id, "package_key": r.package_key, "credits": r.credits, "amount_inr": r.amount_inr,
                "status": r.status, "kind": r.kind, "created_at": r.created_at, "paid_at": r.paid_at,
            }
            for r in rows
        ]


class OrderBody(BaseModel):
    package: str = Field(max_length=32)


@router.post("/orders")
def create_order(body: OrderBody, user: dict = Depends(current_user)):
    pkg = site.pack(body.package)
    if pkg is None:
        raise HTTPException(422, "Choose a credit pack.")
    if pkg["intro"] and user["has_purchased"]:
        raise HTTPException(409, "The Starter pack is only for a first purchase.")

    manual = site.manual_pay()
    if manual:
        with session_scope() as session:
            existing = session.scalar(
                select(Order).where(
                    Order.user_id == user["id"],
                    Order.kind == "manual",
                    Order.status == "awaiting_payment",
                    Order.package_key == pkg["key"],
                    Order.amount_inr == pkg["amount_inr"],
                )
            )
            if existing is not None:
                order_id = existing.id
            else:
                order_id = uuid.uuid4().hex
                session.add(
                    Order(
                        id=order_id, user_id=user["id"], credits=pkg["credits"], amount_inr=pkg["amount_inr"],
                        status="awaiting_payment", created_at=credits.now(), package_key=pkg["key"], kind="manual",
                    )
                )
        return {"mode": "manual", "order_id": order_id, "package": pkg["key"], "credits": pkg["credits"],
                "amount_inr": pkg["amount_inr"], "upi_id": manual["upi_id"], "payee": manual["payee"],
                "whatsapp": manual["whatsapp"], "note": manual["note"],
                "reference": f"{pkg['name']} pack for {user['email']}"}

    if not settings.razorpay_enabled:
        if not settings.is_dev:
            raise HTTPException(503, "Payments are not configured.")
        return {"mode": "dev", "package": pkg["key"], "credits": pkg["credits"], "amount_inr": pkg["amount_inr"]}

    try:
        resp = httpx.post(
            "https://api.razorpay.com/v1/orders",
            auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
            json={
                "amount": int(pkg["amount_inr"] * 100),
                "currency": "INR",
                "receipt": uuid.uuid4().hex[:20],
                "notes": {"user_id": user["id"], "package": pkg["key"]},
            },
            timeout=20,
        )
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(502, "The payment service is unavailable. Try again in a moment.") from exc
    order = resp.json()
    with session_scope() as session:
        session.add(
            Order(
                id=order["id"], user_id=user["id"], credits=pkg["credits"], amount_inr=pkg["amount_inr"],
                status="created", created_at=credits.now(), package_key=pkg["key"], kind="razorpay",
            )
        )
    return {
        "mode": "razorpay",
        "order_id": order["id"],
        "amount": order["amount"],
        "currency": order["currency"],
        "key_id": settings.razorpay_key_id,
        "package": pkg["key"],
    }


class VerifyBody(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


def _fulfil(order_id: str, payment_id: str) -> bool:
    """Credit an order atomically and exactly once. Safe under concurrent verify/webhook/admin approval."""
    try:
        with session_scope() as session:
            order = session.get(Order, order_id)
            if order is None:
                return False
            res = session.execute(
                update(Order)
                .where(Order.id == order_id, Order.status.notin_(("paid", "rejected")))
                .values(status="paid", payment_id=payment_id, paid_at=credits.now())
            )
            if res.rowcount != 1:
                return False
            session.execute(
                update(User)
                .where(User.id == order.user_id)
                .values(credits=User.credits + order.credits, has_purchased=1)
            )
            session.add(
                Ledger(user_id=order.user_id, delta=order.credits, reason="purchase", ref=order_id, created_at=credits.now())
            )
            return True
    except IntegrityError:
        return False


@router.post("/verify")
def verify(body: VerifyBody, user: dict = Depends(current_user)):
    if not settings.razorpay_enabled:
        raise HTTPException(503, "Payments are not configured.")
    expected = hmac.new(
        settings.razorpay_key_secret.encode(), f"{body.razorpay_order_id}|{body.razorpay_payment_id}".encode(), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected, body.razorpay_signature):
        raise HTTPException(400, "Payment could not be verified. If you were charged, contact support.")
    with session_scope() as session:
        order = session.get(Order, body.razorpay_order_id)
        if order is None or order.user_id != user["id"]:
            raise HTTPException(404, "Order not found.")
    _fulfil(body.razorpay_order_id, body.razorpay_payment_id)
    with session_scope() as session:
        fresh = session.scalar(select(User.credits).where(User.id == user["id"]))
        return {"ok": True, "credits": int(fresh or 0)}


@router.post("/webhook")
async def webhook(request: Request):
    if not settings.razorpay_webhook_secret:
        raise HTTPException(503, "Webhook not configured.")
    raw = await request.body()
    sig = request.headers.get("x-razorpay-signature", "")
    expected = hmac.new(settings.razorpay_webhook_secret.encode(), raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        raise HTTPException(400, "Bad signature.")
    event = json.loads(raw)
    if event.get("event") in ("payment.captured", "order.paid"):
        payment = (event.get("payload", {}).get("payment", {}) or {}).get("entity", {})
        order_id = payment.get("order_id")
        if order_id:
            _fulfil(order_id, payment.get("id", ""))
    return {"ok": True}


@router.post("/dev-topup")
def dev_topup(body: OrderBody, user: dict = Depends(current_user)):
    pub = settings.public_url.lower()
    is_public_domain = bool(pub) and not any(h in pub for h in ("localhost", "127.0.0.1"))
    if not settings.is_dev or is_public_domain or settings.razorpay_enabled or site.manual_pay():
        raise HTTPException(404, "Not found.")
    pkg = site.pack(body.package)
    if pkg is None:
        raise HTTPException(422, "Choose a credit pack.")
    balance = credits.grant(user["id"], pkg["credits"], "dev_topup", pkg["key"], purchased=True)
    return {"ok": True, "credits": balance}


@router.get("/history")
def history(user: dict = Depends(current_user)):
    with session_scope() as session:
        rows = session.scalars(
            select(Ledger).where(Ledger.user_id == user["id"]).order_by(Ledger.id.desc()).limit(100)
        ).all()
        return [{"delta": r.delta, "reason": r.reason, "ref": r.ref, "created_at": r.created_at} for r in rows]
