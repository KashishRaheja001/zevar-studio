"""Password hashing (scrypt), JWT tokens and a tiny in-memory rate limiter."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import jwt

from .config import settings


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(
            password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1, dklen=32
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def create_token(user_id: str, version: int = 0) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": user_id, "v": int(version), "iat": now, "exp": now + timedelta(days=settings.jwt_days)}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_claims(token: str) -> tuple[str, int] | None:
    """(user id, token version) of a valid token, else None."""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    sub = payload.get("sub")
    version = payload.get("v", 0)
    if not isinstance(sub, str) or not isinstance(version, int):
        return None
    return sub, version


def decode_token(token: str) -> str | None:
    claims = decode_claims(token)
    return claims[0] if claims else None


def new_secret_token() -> tuple[str, str]:
    """(token to give the user, sha256 hash to store). Only the hash is ever kept."""
    raw = secrets.token_urlsafe(32)
    return raw, hashlib.sha256(raw.encode()).hexdigest()


def hash_secret_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


class RateLimiter:
    """Sliding-window limiter keyed by an arbitrary string. Process-local."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window_s: int) -> bool:
        now = time.monotonic()
        with self._lock:
            if len(self._hits) > 5000:
                stale = [k for k, q in self._hits.items() if not q or now - q[-1] > 3600]
                for k in stale:
                    del self._hits[k]
            hits = self._hits[key]
            while hits and now - hits[0] > window_s:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            return True


limiter = RateLimiter()
