"""Account housekeeping shared by the customer API and the admin API: reset links, deleting a person's data."""
from __future__ import annotations

import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import credits, db, mailer
from .config import settings
from .security import new_secret_token

RESET_MINUTES = 60
_ID = re.compile(r"^[0-9a-f]{32}$")


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_reset_link(user_id: str, origin: str = "") -> str:
    """Create a one-hour, single-use password link. Older unused links for the same person stop working."""
    raw, digest = new_secret_token()
    now = datetime.now(timezone.utc)
    with db.transaction() as conn:
        conn.execute("DELETE FROM password_resets WHERE user_id=? AND used_at IS NULL", (user_id,))
        conn.execute(
            "INSERT INTO password_resets(token_hash, user_id, expires_at, created_at) VALUES(?,?,?,?)",
            (digest, user_id, _iso(now + timedelta(minutes=RESET_MINUTES)), _iso(now)),
        )
    base = settings.public_url or origin.rstrip("/")
    return f"{base}{settings.reset_path}?token={raw}"


def send_reset_email(email: str, link: str) -> bool:
    body = (f"Someone asked to reset the password for your {settings.brand_name} account.\n\n"
            f"Open this link within {RESET_MINUTES} minutes to choose a new password:\n{link}\n\n"
            "If this was not you, ignore this email. Your password stays the same.")
    return mailer.send(email, f"Reset your {settings.brand_name} password", body)


def _remove_tree(path: Path, root: Path) -> None:
    """Delete a folder only if it really sits inside `root` (never follow a strange path out of the data folder)."""
    try:
        path = path.resolve()
        if root.resolve() in path.parents and path.exists():
            shutil.rmtree(path, ignore_errors=True)
    except OSError:
        pass


def delete_job_files(job: dict) -> None:
    _remove_tree(settings.generated_dir / job["user_id"] / job["created_at"][:10] / job["id"], settings.generated_dir)


def delete_user(user_id: str) -> None:
    """Remove an account and everything that belongs to it: photos, uploads, history, tickets."""
    if not _ID.match(user_id):
        raise ValueError("bad user id")
    with db.transaction() as conn:
        for table in ("refund_tickets", "jobs", "uploads", "ledger", "orders", "password_resets"):
            conn.execute(f"DELETE FROM {table} WHERE user_id=?", (user_id,))
        conn.execute("DELETE FROM users WHERE id=?", (user_id,))
    _remove_tree(settings.generated_dir / user_id, settings.generated_dir)
    _remove_tree(settings.uploads_dir / user_id, settings.uploads_dir)


def bump_sessions(user_id: str) -> int:
    """Sign out every device (used after a password change). Returns the new token version."""
    db.execute("UPDATE users SET token_version = token_version + 1 WHERE id=?", (user_id,))
    return int(db.query_one("SELECT token_version FROM users WHERE id=?", (user_id,))["token_version"])


def now() -> str:
    return credits.now()
