"""Create a ready-to-click demo: two accounts and a few finished photoshoots made from real sample photos.

    python scripts/prepare_images.py     # once: makes ./demo sample photos from assets-src
    python scripts/seed_demo.py          # safe to re-run; it rebuilds the demo customer's photos

Accounts:
    demo@zevar.test   / demo-pass-123    (customer, 10 credits)
    admin@zevar.test  / admin-pass-123   (admin: /admin.html)

With PROVIDER=mock the "finished" photos are only cropped and colour-graded. Set PROVIDER=gemini for real results.
Demo results are NOT featured on the landing page; feature real ones from Admin > Photos.
"""
from __future__ import annotations

import io
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image  # noqa: E402

from app import credits, db, jobs  # noqa: E402
from app.config import ROOT, settings  # noqa: E402
from app.security import hash_password  # noqa: E402

DEMO_DIR = ROOT / "demo"
SAMPLES = [
    ("sample-necklace-set.jpg", "necklace_set", "bridal", "catalogue"),
    ("sample-earrings.jpg", "earrings", "closeup", "catalogue"),
    ("sample-ring.jpg", "ring", "macro", "square"),
]


def ensure_user(email: str, password: str, name: str, credit_amount: int, admin: bool) -> str:
    row = db.query_one("SELECT id FROM users WHERE email=?", (email,))
    if row:
        return row["id"]
    uid = uuid.uuid4().hex
    db.execute(
        "INSERT INTO users(id,email,name,password_hash,credits,is_admin,created_at) VALUES(?,?,?,?,?,?,?)",
        (uid, email, name, hash_password(password), 0, 1 if admin else 0, credits.now()),
    )
    credits.grant(uid, credit_amount, "signup_bonus")
    return uid


def make_job(user_id: str, photo_path: Path, jtype: str, style: str, fmt: str) -> None:
    photo = Image.open(photo_path).convert("RGB")
    upload_id = uuid.uuid4().hex
    rel = Path("uploads") / user_id / credits.now()[:10] / f"{upload_id}.jpg"
    (settings.data_dir / rel).parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    photo.save(buf, format="JPEG", quality=92)
    (settings.data_dir / rel).write_bytes(buf.getvalue())
    db.execute("INSERT INTO uploads(id,user_id,path,url,width,height,blur_score,created_at) VALUES(?,?,?,?,?,?,?,?)",
               (upload_id, user_id, rel.as_posix(), f"/media/{rel.as_posix()}", photo.width, photo.height, 100.0, credits.now()))
    job_id = uuid.uuid4().hex
    credits.spend(user_id, 1, "generation", job_id)
    db.execute(
        "INSERT INTO jobs(id,user_id,upload_id,input_url,jewellery_type,style,output_format,quality,status,credits_used,created_at) "
        "VALUES(?,?,?,?,?,?,?,'standard','queued',1,?)",
        (job_id, user_id, upload_id, f"/media/{rel.as_posix()}", jtype, style, fmt, credits.now()),
    )
    jobs.process_job(job_id)


def main() -> None:
    db.init_db()
    missing = [n for n, *_ in SAMPLES if not (DEMO_DIR / n).exists()]
    if missing:
        raise SystemExit(f"Missing {missing} in {DEMO_DIR}. Run: python scripts/prepare_images.py")

    demo = ensure_user("demo@zevar.test", "demo-pass-123", "Demo Jeweller", 10, False)
    ensure_user("admin@zevar.test", "admin-pass-123", "Demo Admin", 10, True)

    # Rebuild the demo customer's photos so older demo data (e.g. earlier drawings) is replaced.
    db.execute("DELETE FROM jobs WHERE user_id=?", (demo,))
    db.execute("DELETE FROM uploads WHERE user_id=?", (demo,))
    db.execute("UPDATE users SET credits=10 WHERE id=?", (demo,))
    db.execute("UPDATE jobs SET featured=0")  # nothing from demo/mock mode should appear on the landing page

    for name, jtype, style, fmt in SAMPLES:
        make_job(demo, DEMO_DIR / name, jtype, style, fmt)
    print(f"Created {len(SAMPLES)} demo photos from {DEMO_DIR}.")
    print("\nDemo accounts\n  customer: demo@zevar.test  / demo-pass-123\n  admin:    admin@zevar.test / admin-pass-123")


if __name__ == "__main__":
    main()
