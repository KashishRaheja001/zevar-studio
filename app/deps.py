"""FastAPI dependencies: current user, admin guard, client IP."""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import db
from .config import settings
from .security import decode_claims

_bearer = HTTPBearer(auto_error=False)


def client_ip(request: Request) -> str:
    peer = request.client.host if request.client else ""
    if peer in settings.trusted_proxies:
        cf_ip = request.headers.get("cf-connecting-ip")
        if cf_ip:
            return cf_ip.strip()
        fwd = request.headers.get("x-forwarded-for")
        if fwd:
            return fwd.split(",")[0].strip()
    return peer or "unknown"


def safe_origin(request: Request) -> str:
    """Only accept Origin if it matches configured CORS_ORIGINS; otherwise use the request's own base URL."""
    origin = (request.headers.get("origin") or "").rstrip("/")
    if origin and settings.is_allowed_origin(origin):
        return origin
    return str(request.base_url).rstrip("/")


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict:
    if creds is None:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    claims = decode_claims(creds.credentials)
    if not claims:
        raise HTTPException(status_code=401, detail="Your session expired. Sign in again.")
    user_id, version = claims
    row = db.query_one("SELECT * FROM users WHERE id=?", (user_id,))
    if row is None or row["token_version"] != version:   # a password change signs every older session out
        raise HTTPException(status_code=401, detail="Your session expired. Sign in again.")
    if row["suspended"]:
        raise HTTPException(status_code=403, detail="This account is suspended. Contact support.")
    return dict(row)


def admin_user(user: dict = Depends(current_user)) -> dict:
    if not user["is_admin"]:
        raise HTTPException(status_code=403, detail="Admin access required.")
    return user


def public_user(user: dict) -> dict:
    return {
        "id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "credits": user["credits"],
        "is_admin": bool(user["is_admin"]),
        "has_purchased": bool(user["has_purchased"]),
    }
