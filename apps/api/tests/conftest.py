import os
import sys
import tempfile
from pathlib import Path

# Configure an isolated local SQLite/media data dir BEFORE the app (and its settings singleton) is imported.
_tmp = tempfile.mkdtemp(prefix="gehnaclone-test-")
os.environ["DATA_DIR"] = _tmp
os.environ["BACKGROUNDS_DIR"] = os.path.join(_tmp, "backgrounds")  # tests must not depend on approved photos
for _k in (
    "DATABASE_URL",
    "SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY",
    "R2_ENDPOINT", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "PUBLIC_URL",
):
    os.environ[_k] = ""
os.environ["PROVIDER"] = "mock"
os.environ["PROVIDER_FALLBACK"] = ""
os.environ["GEMINI_API_KEY"] = ""
os.environ["FAL_KEY"] = ""
os.environ["RAZORPAY_KEY_ID"] = ""
os.environ["RAZORPAY_KEY_SECRET"] = ""
os.environ["ADMIN_EMAILS"] = "boss@example.com"
os.environ["ENV"] = "dev"
os.environ["SIGNUP_CREDITS"] = "3"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import io  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from app.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session", autouse=True)
def _tables():
    """Prompts read the database, so any test file must be able to run on its own."""
    from app.db import init_db

    init_db()


@pytest.fixture(autouse=True)
def _reset_rate_limits():
    from app.security import limiter

    limiter._hits.clear()
    yield


@pytest.fixture()
def sample_jpeg() -> bytes:
    img = Image.new("RGB", (900, 1200), (20, 60, 50))
    d = ImageDraw.Draw(img)
    d.ellipse((300, 400, 600, 700), fill=(200, 160, 60))
    d.ellipse((400, 500, 500, 600), fill=(170, 20, 60))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


_counter = {"n": 0}


@pytest.fixture()
def user(client):
    _counter["n"] += 1
    email = f"user{_counter['n']}@example.com"
    r = client.post("/api/auth/signup", json={"email": email, "password": "correct-horse-1", "name": "T"})
    assert r.status_code == 200, r.text
    body = r.json()
    return {"email": email, "headers": {"Authorization": f"Bearer {body['token']}"}, "id": body["user"]["id"]}
