"""FastAPI dependencies: current user, admin guard, client IP."""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import settings
from .db import User, model_to_dict, session_scope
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
            # The last entry is the one our own proxy appended; earlier ones are whatever the client sent.
            return fwd.split(",")[-1].strip()
    return peer or "unknown"


def safe_origin(request: Request) -> str:
    """Origin if it is configured in CORS_ORIGINS. The request's base URL comes from the Host header, which a caller
    controls, so it is only used in dev; in production fall back to the first configured origin (or nothing)."""
    origin = (request.headers.get("origin") or "").rstrip("/")
    if origin and settings.is_allowed_origin(origin):
        return origin
    if settings.is_dev:
        return str(request.base_url).rstrip("/")
    return next(iter(settings.cors_exact_origins), "")


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict:
    if creds is None:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    claims = decode_claims(creds.credentials)
    if not claims:
        raise HTTPException(status_code=401, detail="Your session expired. Sign in again.")
    user_id, version = claims
    with session_scope() as session:
        user = session.get(User, user_id)
        if user is None or user.token_version != version:  # a password change signs every older session out
            raise HTTPException(status_code=401, detail="Your session expired. Sign in again.")
        if user.suspended:
            raise HTTPException(status_code=403, detail="This account is suspended. Contact support.")
        return model_to_dict(user)  # type: ignore[return-value]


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
