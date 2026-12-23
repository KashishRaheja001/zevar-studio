from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, update

from .. import accounts, credits, site
from ..config import settings
from ..db import PasswordReset, User, model_to_dict, session_scope
from ..deps import client_ip, current_user, public_user, safe_origin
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


def _auth_response(user_dict: dict) -> dict:
    return {"token": create_token(user_dict["id"], user_dict["token_version"]), "user": public_user(user_dict)}


@router.post("/auth/signup")
def signup(body: SignupBody, request: Request):
    if not limiter.allow(f"signup:{client_ip(request)}", 10, 3600):
        raise HTTPException(429, "Too many sign-ups from this network. Try again later.")
    email = body.email.strip().lower()
    if not EMAIL_RE.match(email):
        raise HTTPException(422, "Enter a valid email address.")
    with session_scope() as session:
        if session.scalar(select(User.id).where(User.email == email)) is not None:
            raise HTTPException(409, "An account with this email already exists. Sign in instead.")
        user_id = uuid.uuid4().hex
        is_admin = 1 if email in settings.admin_emails else 0
        session.add(
            User(
                id=user_id,
                email=email,
                name=body.name.strip(),
                password_hash=hash_password(body.password),
                credits=0,
                is_admin=is_admin,
                created_at=credits.now(),
            )
        )
    bonus = site.get("signup_credits")
    if bonus > 0:
        credits.grant(user_id, bonus, "signup_bonus")
    with session_scope() as session:
        return _auth_response(model_to_dict(session.get(User, user_id)))  # type: ignore[arg-type]


@router.post("/auth/login")
def login(body: LoginBody, request: Request):
    email = body.email.strip().lower()
    if not limiter.allow(f"login:{client_ip(request)}", 15, 300) or not limiter.allow(f"login-acct:{email}", 8, 300):
        raise HTTPException(429, "Too many attempts. Wait a few minutes and try again.")
    with session_scope() as session:
        row = session.scalar(select(User).where(User.email == email))
        if row is None or not verify_password(body.password, row.password_hash):
            raise HTTPException(401, "Email or password is incorrect.")
        if row.suspended:
            raise HTTPException(403, "This account is suspended. Contact support.")
        if email in settings.admin_emails and not row.is_admin:
            row.is_admin = 1
            session.flush()
        return _auth_response(model_to_dict(row))  # type: ignore[arg-type]


@router.get("/users/me")
def me(user: dict = Depends(current_user)):
    return public_user(user)


class ProfileBody(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    email: str | None = Field(default=None, max_length=254)
    current_password: str | None = Field(default=None, max_length=128)


@router.patch("/users/me")
def update_me(body: ProfileBody, user: dict = Depends(current_user)):
    with session_scope() as session:
        row = session.get(User, user["id"])
        if row is None:
            raise HTTPException(404, "User not found.")
        if body.name is not None:
            row.name = body.name.strip()
        if body.email is not None and body.email.strip().lower() != user["email"]:
            email = body.email.strip().lower()
            if not EMAIL_RE.match(email):
                raise HTTPException(422, "Enter a valid email address.")
            if not body.current_password or not verify_password(body.current_password, user["password_hash"]):
                raise HTTPException(403, "Enter your current password to change your email.")
            if session.scalar(select(User.id).where(User.email == email, User.id != user["id"])) is not None:
                raise HTTPException(409, "Another account already uses this email.")
            # Nothing proves the person owns the new address, so it must never be a way to become an admin.
            if email in settings.admin_emails and not user["is_admin"]:
                raise HTTPException(403, "That email address cannot be used.")
            row.email = email
        session.flush()
        return public_user(model_to_dict(row))  # type: ignore[arg-type]


class ChangePasswordBody(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


@router.post("/users/me/password")
def change_password(body: ChangePasswordBody, user: dict = Depends(current_user)):
    if not limiter.allow(f"pw:{user['id']}", 10, 600):
        raise HTTPException(429, "Too many attempts. Wait a few minutes and try again.")
    if not verify_password(body.current_password, user["password_hash"]):
        raise HTTPException(403, "Your current password is not correct.")
    with session_scope() as session:
        session.execute(
            update(User)
            .where(User.id == user["id"])
            .values(password_hash=hash_password(body.new_password), token_version=User.token_version + 1)
        )
        return _auth_response(model_to_dict(session.get(User, user["id"])))  # type: ignore[arg-type]


class DeleteMeBody(BaseModel):
    password: str = Field(max_length=128)


@router.delete("/users/me")
def delete_me(body: DeleteMeBody, user: dict = Depends(current_user)):
    if not limiter.allow(f"del:{user['id']}", 5, 600):
        raise HTTPException(429, "Too many attempts. Wait a few minutes and try again.")
    if not verify_password(body.password, user["password_hash"]):
        raise HTTPException(403, "Your password is not correct.")
    accounts.delete_user(user["id"])
    return {"ok": True}


class ForgotBody(BaseModel):
    email: str = Field(max_length=254)


FORGOT_REPLY = {"ok": True, "message": "If an account exists for that email, we have sent a link to reset the password."}


@router.post("/auth/forgot")
def forgot(body: ForgotBody, request: Request):
    email = body.email.strip().lower()
    if not limiter.allow(f"forgot:{client_ip(request)}", 8, 3600) or not limiter.allow(f"forgot-acct:{email}", 3, 3600):
        raise HTTPException(429, "Too many requests. Try again in an hour.")
    with session_scope() as session:
        row = session.scalar(select(User).where(User.email == email))
        target = (row.id, row.email) if (row is not None and not row.suspended) else None
    if target is not None:
        accounts.send_reset_email(target[1], accounts.make_reset_link(target[0], safe_origin(request)))
    return FORGOT_REPLY


class ResetBody(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=8, max_length=128)


@router.post("/auth/reset")
def reset_password(body: ResetBody, request: Request):
    if not limiter.allow(f"reset:{client_ip(request)}", 20, 3600):
        raise HTTPException(429, "Too many attempts. Try again later.")
    digest = hash_secret_token(body.token)
    bad = HTTPException(400, "This link is not valid any more. Ask for a new one.")
    with session_scope() as session:
        r = session.get(PasswordReset, digest)
        if r is None or r.used_at or r.expires_at < accounts._iso(datetime.now(timezone.utc)):
            raise bad
        claimed = session.execute(
            update(PasswordReset)
            .where(PasswordReset.token_hash == digest, PasswordReset.used_at.is_(None))
            .values(used_at=accounts.now())
        )
        if claimed.rowcount != 1:  # two requests raced for the same link
            raise bad
        session.execute(
            update(User)
            .where(User.id == r.user_id)
            .values(password_hash=hash_password(body.password), token_version=User.token_version + 1)
        )
        session.flush()
        return _auth_response(model_to_dict(session.get(User, r.user_id)))  # type: ignore[arg-type]
