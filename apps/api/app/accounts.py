"""Account housekeeping shared by the customer API and the admin API: reset links, deleting a person's data."""
from __future__ import annotations

import logging
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import delete, select, update

from . import credits, mailer, storage
from .config import settings
from .db import Job, Ledger, Order, PasswordReset, RefundTicket, Upload, User, model_to_dict, session_scope
from .security import new_secret_token
from .storage.r2 import _use_r2

log = logging.getLogger("accounts")

RESET_MINUTES = 60
_ID = re.compile(r"^[0-9a-f]{32}$")


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def now() -> str:
    return credits.now()


def make_reset_link(user_id: str, origin: str = "") -> str:
    """Create a one-hour, single-use password link. Older unused links for the same person stop working."""
    raw, digest = new_secret_token()
    ts = datetime.now(timezone.utc)
    with session_scope() as session:
        session.execute(
            delete(PasswordReset).where(PasswordReset.user_id == user_id, PasswordReset.used_at.is_(None))
        )
        session.add(
            PasswordReset(
                token_hash=digest,
                user_id=user_id,
                expires_at=_iso(ts + timedelta(minutes=RESET_MINUTES)),
                created_at=_iso(ts),
            )
        )
    base = settings.public_url or origin.rstrip("/")
    if not base:
        log.error("password links have no website address: set PUBLIC_URL")
    return f"{base}{settings.reset_path}?token={raw}"


def send_reset_email(email: str, link: str) -> bool:
    body = (f"Someone asked to reset the password for your {settings.brand_name} account.\n\n"
            f"Open this link within {RESET_MINUTES} minutes to choose a new password:\n{link}\n\n"
            "If this was not you, ignore this email. Your password stays the same.")
    return mailer.send(email, f"Reset your {settings.brand_name} password", body)


def _remove_tree(path: Path, root: Path) -> None:
    """Delete a folder only if it really sits inside `root`."""
    try:
        path = path.resolve()
        if root.resolve() in path.parents and path.exists():
            shutil.rmtree(path, ignore_errors=True)
    except OSError:
        pass


def delete_job_files(job: dict) -> None:
    """Delete output files from R2 or local media disk for a finished job."""
    data_root = settings.data_dir.resolve()
    for key_field in ("output_full_url", "output_thumb_url", "output_original_url"):
        url = job.get(key_field)
        if not url:
            continue
        try:
            if _use_r2():
                bucket_prefix = f"{settings.r2_endpoint}/{settings.r2_bucket}/"
                if url.startswith(bucket_prefix):
                    storage.delete_key(url[len(bucket_prefix):])
            elif url.startswith("/media/"):
                rel = url[len("/media/"):].lstrip("/")
                target = (data_root / rel).resolve()
                if data_root in target.parents and target.is_file():
                    target.unlink(missing_ok=True)
        except Exception:
            pass


def delete_user(user_id: str) -> None:
    """Remove an account and everything that belongs to it: photos, uploads, history, tickets."""
    if not _ID.match(user_id):
        raise ValueError("bad user id")
    with session_scope() as session:
        paths = list(session.scalars(select(Upload.path).where(Upload.user_id == user_id)).all())
        jobs = [model_to_dict(j) for j in session.scalars(select(Job).where(Job.user_id == user_id)).all()]
    for job in jobs:
        delete_job_files(job)
    for p in paths:
        try:
            storage.delete_key(p)
        except Exception:
            pass
    if not _use_r2():
        for d in (settings.generated_dir / user_id, settings.uploads_dir / user_id, settings.data_dir / "outputs" / user_id):
            _remove_tree(d, settings.data_dir)
    with session_scope() as session:
        for model in (RefundTicket, Job, Upload, Ledger, Order, PasswordReset):
            session.execute(delete(model).where(model.user_id == user_id))
        session.execute(delete(User).where(User.id == user_id))


def bump_sessions(user_id: str) -> int:
    """Sign out every device (used after a password change). Returns the new token version."""
    with session_scope() as session:
        session.execute(
            update(User).where(User.id == user_id).values(token_version=User.token_version + 1)
        )
        session.flush()
        ver = session.scalar(select(User.token_version).where(User.id == user_id))
        return int(ver or 0)
