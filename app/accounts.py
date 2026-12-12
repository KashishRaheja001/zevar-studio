"""Account housekeeping shared by the customer API and the admin API: reset links, deleting a person's data."""
from __future__ import annotations

import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import credits, db, mailer, storage
from .config import settings
from .security import new_secret_token
from .storage.r2 import _use_r2

RESET_MINUTES = 60
_ID = re.compile(r"^[0-9a-f]{32}$")


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_reset_link(user_id: str, origin: str = "") -> str:
    """Create a one-hour, single-use password link. Older unused links for the same person stop working."""
    raw, digest = new_secret_token()
    now = datetime.now(timezone.utc)
    db.execute("DELETE FROM password_resets WHERE user_id=? AND used_at IS NULL", (user_id,))
    db.execute(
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
    # Delete all upload files from R2 (or local disk)
    upload_rows = db.query("SELECT path FROM uploads WHERE user_id=?", (user_id,))
    for row in upload_rows:
        try:
            storage.delete_key(row["path"])
        except Exception:
            pass
    # Local dev: remove leftover directories
    if not _use_r2():
        from pathlib import Path
        import shutil
        for d in (settings.generated_dir / user_id, settings.uploads_dir / user_id):
            try:
                shutil.rmtree(d, ignore_errors=True)
            except OSError:
                pass
    for table in ("refund_tickets", "jobs", "uploads", "ledger", "orders", "password_resets"):
        db.execute(f"DELETE FROM {table} WHERE user_id=?", (user_id,))
    db.execute("DELETE FROM users WHERE id=?", (user_id,))


def bump_sessions(user_id: str) -> int:
    """Sign out every device (used after a password change). Returns the new token version."""
    db.execute("UPDATE users SET token_version = token_version + 1 WHERE id=?", (user_id,))
    return int(db.query_one("SELECT token_version FROM users WHERE id=?", (user_id,))["token_version"])


def now() -> str:
    return credits.now()
