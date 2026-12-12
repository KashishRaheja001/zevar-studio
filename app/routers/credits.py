from __future__ import annotations

import hashlib
import hmac
import json
import uuid

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from .. import credits, db, site
from ..config import settings
from ..deps import current_user

router = APIRouter(prefix="/api/credits", tags=["credits"])


@router.get("/packages")
def packages():
    return site.packs()


@router.get("/orders")
def my_orders(user: dict = Depends(current_user)):
    """The signed-in person's purchases and open payment requests."""
    rows = db.query("SELECT id, package_key, credits, amount_inr, status, kind, created_at, paid_at FROM orders "
                    "WHERE user_id=? ORDER BY created_at DESC LIMIT 50", (user["id"],))
    return [dict(r) for r in rows]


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
        # No gateway: the customer pays the UPI id and the operator approves it in Admin > Orders (or adds credits in Users).
        # The request is recorded so the operator sees who is expecting credits. Tapping Buy twice reuses the open request.
        open_order = db.query_one(
            "SELECT id FROM orders WHERE user_id=? AND kind='manual' AND status='awaiting_payment' AND package_key=? "
            "AND amount_inr=?", (user["id"], pkg["key"], pkg["amount_inr"]))
        order_id = open_order["id"] if open_order else uuid.uuid4().hex
        if not open_order:
            db.execute(
                "INSERT INTO orders(id, user_id, credits, amount_inr, status, created_at, package_key, kind) "
                "VALUES(?,?,?,?, 'awaiting_payment', ?, ?, 'manual')",
                (order_id, user["id"], pkg["credits"], pkg["amount_inr"], credits.now(), pkg["key"]))
        return {"mode": "manual", "order_id": order_id, "package": pkg["key"], "credits": pkg["credits"],
                "amount_inr": pkg["amount_inr"], "upi_id": manual["upi_id"], "payee": manual["payee"],
                "whatsapp": manual["whatsapp"], "note": manual["note"],
                "reference": f"{pkg['name']} pack for {user['email']}"}

    if not settings.razorpay_enabled:
        # Local development without a payment gateway.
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
    db.execute(
        "INSERT INTO orders(id, user_id, credits, amount_inr, status, created_at) VALUES(?,?,?,?,?,?)",
        (order["id"], user["id"], pkg["credits"], pkg["amount_inr"], "created", credits.now()),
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
    """Credit an order exactly once. Safe to call from the client verify, the webhook and an admin approval."""
    order = db.query_one("SELECT * FROM orders WHERE id=?", (order_id,))
    if order is None or order["status"] in ("paid", "rejected"):
        return False
    db.execute(
        "UPDATE orders SET status='paid', payment_id=?, paid_at=? WHERE id=?",
        (payment_id, credits.now(), order_id),
    )
    credits.grant(order["user_id"], order["credits"], "purchase", order_id, purchased=True)
    return True


@router.post("/verify")
def verify(body: VerifyBody, user: dict = Depends(current_user)):
    if not settings.razorpay_enabled:
        raise HTTPException(503, "Payments are not configured.")
    expected = hmac.new(
        settings.razorpay_key_secret.encode(), f"{body.razorpay_order_id}|{body.razorpay_payment_id}".encode(), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected, body.razorpay_signature):
        raise HTTPException(400, "Payment could not be verified. If you were charged, contact support.")
    order = db.query_one("SELECT user_id FROM orders WHERE id=?", (body.razorpay_order_id,))
    if order is None or order["user_id"] != user["id"]:
        raise HTTPException(404, "Order not found.")
    _fulfil(body.razorpay_order_id, body.razorpay_payment_id)
    fresh = db.query_one("SELECT credits FROM users WHERE id=?", (user["id"],))
    return {"ok": True, "credits": fresh["credits"]}


@router.post("/webhook")
async def webhook(request: Request):
    """Razorpay server-to-server confirmation (covers users who close the tab after paying)."""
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
    """Dev-only: grants a pack without payment. Disabled when ENV=prod, public URL is non-local, or payments are configured."""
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
    rows = db.query("SELECT delta, reason, ref, created_at FROM ledger WHERE user_id=? ORDER BY id DESC LIMIT 100", (user["id"],))
    return [dict(r) for r in rows]
