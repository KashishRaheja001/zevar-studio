from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from .. import accounts, credits, db, site
from ..config import settings
from ..deps import client_ip, current_user, public_user
from ..security import create_token, hash_password, hash_secret_token, limiter, verify_password

router = APIRouter(prefix="/api", tags=["auth"])

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SignupBody(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(default="", max_length=80)


class LoginBody(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)


def _auth_response(user_row) -> dict:
    return {"token": create_token(user_row["id"], user_row["token_version"]), "user": public_user(dict(user_row))}


@router.post("/auth/signup")
def signup(body: SignupBody, request: Request):
    if not limiter.allow(f"signup:{client_ip(request)}", 10, 3600):
        raise HTTPException(429, "Too many sign-ups from this network. Try again later.")
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "Enter a valid email address.")
    if db.query_one("SELECT 1 FROM users WHERE email=?", (email,)):
        raise HTTPException(409, "An account with this email already exists. Sign in instead.")

    user_id = uuid.uuid4().hex
    is_admin = 1 if email in settings.admin_emails else 0
    db.execute(
        "INSERT INTO users(id, email, name, password_hash, credits, is_admin, created_at) VALUES(?,?,?,?,?,?,?)",
        (user_id, email, body.name.strip(), hash_password(body.password), 0, is_admin, credits.now()),
    )
    bonus = site.get("signup_credits")
    if bonus > 0:
        credits.grant(user_id, bonus, "signup_bonus")
    return _auth_response(db.query_one("SELECT * FROM users WHERE id=?", (user_id,)))


@router.post("/auth/login")
def login(body: LoginBody, request: Request):
    email = body.email.strip().lower()
    if not limiter.allow(f"login:{client_ip(request)}", 15, 300) or not limiter.allow(f"login-acct:{email}", 8, 300):
        raise HTTPException(429, "Too many attempts. Wait a few minutes and try again.")
    row = db.query_one("SELECT * FROM users WHERE email=?", (email,))
    if row is None or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(401, "Email or password is incorrect.")
    if row["suspended"]:
        raise HTTPException(403, "This account is suspended. Contact support.")
    if email in settings.admin_emails and not row["is_admin"]:
        db.execute("UPDATE users SET is_admin=1 WHERE id=?", (row["id"],))
        row = db.query_one("SELECT * FROM users WHERE id=?", (row["id"],))
    return _auth_response(row)


@router.get("/users/me")
def me(user: dict = Depends(current_user)):
    return public_user(user)


# ---------------------------------------------------------------- profile

class ProfileBody(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    email: str | None = Field(default=None, max_length=254)
    current_password: str | None = Field(default=None, max_length=128)   # needed only to change the email


@router.patch("/users/me")
def update_me(body: ProfileBody, user: dict = Depends(current_user)):
    if body.name is not None:
        db.execute("UPDATE users SET name=? WHERE id=?", (body.name.strip(), user["id"]))
    if body.email is not None and body.email.strip().lower() != user["email"]:
        email = body.email.strip().lower()
        if not EMAIL_RE.match(email):
            raise HTTPException(422, "Enter a valid email address.")
        if not body.current_password or not verify_password(body.current_password, user["password_hash"]):
            raise HTTPException(403, "Enter your current password to change your email.")
        if db.query_one("SELECT 1 FROM users WHERE email=? AND id<>?", (email, user["id"])):
            raise HTTPException(409, "Another account already uses this email.")
        db.execute("UPDATE users SET email=?, is_admin=? WHERE id=?",
                   (email, 1 if email in settings.admin_emails or user["is_admin"] else 0, user["id"]))
    return public_user(dict(db.query_one("SELECT * FROM users WHERE id=?", (user["id"],))))


class ChangePasswordBody(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


@router.post("/users/me/password")
def change_password(body: ChangePasswordBody, user: dict = Depends(current_user)):
    if not limiter.allow(f"pw:{user['id']}", 10, 600):
        raise HTTPException(429, "Too many attempts. Wait a few minutes and try again.")
    if not verify_password(body.current_password, user["password_hash"]):
        raise HTTPException(403, "Your current password is not correct.")
    db.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(body.new_password), user["id"]))
    accounts.bump_sessions(user["id"])   # every other device is signed out; this response gives this one a fresh session
    return _auth_response(db.query_one("SELECT * FROM users WHERE id=?", (user["id"],)))


class DeleteMeBody(BaseModel):
    password: str = Field(max_length=128)


@router.delete("/users/me")
def delete_me(body: DeleteMeBody, user: dict = Depends(current_user)):
    """Close the account and erase its photos. Remaining credits are lost, so the website asks twice."""
    if not limiter.allow(f"del:{user['id']}", 5, 600):
        raise HTTPException(429, "Too many attempts. Wait a few minutes and try again.")
    if not verify_password(body.password, user["password_hash"]):
        raise HTTPException(403, "Your password is not correct.")
    accounts.delete_user(user["id"])
    return {"ok": True}


# ---------------------------------------------------------------- forgotten password

class ForgotBody(BaseModel):
    email: str = Field(max_length=254)


FORGOT_REPLY = {"ok": True, "message": "If an account exists for that email, we have sent a link to reset the password."}


@router.post("/auth/forgot")
def forgot(body: ForgotBody, request: Request):
    email = body.email.strip().lower()
    if not limiter.allow(f"forgot:{client_ip(request)}", 8, 3600) or not limiter.allow(f"forgot-acct:{email}", 3, 3600):
        raise HTTPException(429, "Too many requests. Try again in an hour.")
    row = db.query_one("SELECT id, email, suspended FROM users WHERE email=?", (email,))
    if row is not None and not row["suspended"]:
        origin = request.headers.get("origin") or str(request.base_url)
        accounts.send_reset_email(row["email"], accounts.make_reset_link(row["id"], origin))
    return FORGOT_REPLY   # the same answer whether or not the account exists


class ResetBody(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=8, max_length=128)


@router.post("/auth/reset")
def reset_password(body: ResetBody, request: Request):
    if not limiter.allow(f"reset:{client_ip(request)}", 20, 3600):
        raise HTTPException(429, "Too many attempts. Try again later.")
    digest = hash_secret_token(body.token)
    bad = HTTPException(400, "This link is not valid any more. Ask for a new one.")
    with db.transaction() as conn:
        r = conn.execute("SELECT * FROM password_resets WHERE token_hash=?", (digest,)).fetchone()
        if r is None or r["used_at"] or r["expires_at"] < accounts._iso(datetime.now(timezone.utc)):
            raise bad
        conn.execute("UPDATE password_resets SET used_at=? WHERE token_hash=?", (accounts.now(), digest))
        conn.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(body.password), r["user_id"]))
    accounts.bump_sessions(r["user_id"])
    return _auth_response(db.query_one("SELECT * FROM users WHERE id=?", (r["user_id"],)))
