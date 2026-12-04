import io
import time

from PIL import Image


def _upload(client, user, jpeg):
    r = client.post("/api/uploads", headers=user["headers"], files={"file": ("ring.jpg", jpeg, "image/jpeg")})
    assert r.status_code == 200, r.text
    return r.json()


def _wait(client, user, job_id, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        j = client.get(f"/api/jobs/{job_id}", headers=user["headers"]).json()
        if j["status"] in ("completed", "failed"):
            return j
        time.sleep(0.2)
    raise AssertionError("job did not finish")


def test_config_is_public_and_has_catalogue(client):
    c = client.get("/api/config").json()
    assert len(c["jewellery_types"]) == 9 and len(c["styles"]) == 8 and len(c["formats"]) == 4
    assert "razorpay_key_secret" not in str(c)


def test_signup_login_and_bonus_credits(client, user):
    me = client.get("/api/users/me", headers=user["headers"]).json()
    assert me["credits"] == 3
    r = client.post("/api/auth/login", json={"email": user["email"], "password": "correct-horse-1"})
    assert r.status_code == 200
    assert client.post("/api/auth/login", json={"email": user["email"], "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/signup", json={"email": user["email"], "password": "correct-horse-1"}).status_code == 409


def test_requires_auth(client):
    assert client.get("/api/jobs").status_code == 401
    assert client.get("/api/admin/stats").status_code == 401


def test_full_generation_flow_spends_one_credit(client, user, sample_jpeg):
    up = _upload(client, user, sample_jpeg)
    r = client.post("/api/jobs", headers=user["headers"], json={
        "upload_id": up["upload_id"], "jewellery_type": "necklace", "style": "studio", "output_format": "catalogue"})
    assert r.status_code == 200, r.text
    job = _wait(client, user, r.json()["id"])
    assert job["status"] == "completed", job
    assert client.get("/api/users/me", headers=user["headers"]).json()["credits"] == 2

    full = client.get(job["output_full_url"])
    assert full.status_code == 200
    img = Image.open(io.BytesIO(full.content))
    assert img.size == (1536, 2048)  # 3:4 at 2048 long side

    dl = client.get(f"/api/jobs/{job['id']}/download?kind=original", headers=user["headers"])
    assert dl.status_code == 200 and dl.headers["content-type"] == "image/jpeg"


def test_premium_costs_two_and_is_larger(client, user, sample_jpeg):
    up = _upload(client, user, sample_jpeg)
    r = client.post("/api/jobs", headers=user["headers"], json={
        "upload_id": up["upload_id"], "jewellery_type": "ring", "style": "macro", "output_format": "square", "quality": "premium"})
    assert r.status_code == 200
    job = _wait(client, user, r.json()["id"])
    assert job["status"] == "completed"
    assert client.get("/api/users/me", headers=user["headers"]).json()["credits"] == 1
    assert Image.open(io.BytesIO(client.get(job["output_full_url"]).content)).size == (3072, 3072)


def test_insufficient_credits_returns_402(client, user, sample_jpeg):
    up = _upload(client, user, sample_jpeg)
    body = {"upload_id": up["upload_id"], "jewellery_type": "ring", "style": "studio"}
    codes = [client.post("/api/jobs", headers=user["headers"], json=body).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 402]


def test_failed_job_refunds_credit_once(client, user, sample_jpeg, monkeypatch):
    from app import jobs
    from app.pipeline import PipelineError

    def boom(*a, **k):
        raise PipelineError("The image service could not finish this photo.")

    monkeypatch.setattr(jobs, "generate", boom)
    up = _upload(client, user, sample_jpeg)
    r = client.post("/api/jobs", headers=user["headers"], json={
        "upload_id": up["upload_id"], "jewellery_type": "ring", "style": "studio"})
    job = _wait(client, user, r.json()["id"])
    assert job["status"] == "failed" and job["refunded"] is True
    assert client.get("/api/users/me", headers=user["headers"]).json()["credits"] == 3

    from app import credits
    assert credits.refund_job(job["id"]) is False  # idempotent
    assert client.get("/api/users/me", headers=user["headers"]).json()["credits"] == 3


def test_rejects_tiny_and_non_image_uploads(client, user):
    tiny = io.BytesIO()
    Image.new("RGB", (100, 100)).save(tiny, format="PNG")
    r = client.post("/api/uploads", headers=user["headers"], files={"file": ("t.png", tiny.getvalue(), "image/png")})
    assert r.status_code == 400 and "too small" in r.json()["detail"]
    r = client.post("/api/uploads", headers=user["headers"], files={"file": ("x.jpg", b"not an image", "image/jpeg")})
    assert r.status_code == 400


def test_users_cannot_see_each_others_jobs(client, user, sample_jpeg):
    other = client.post("/api/auth/signup", json={"email": "someone-else@example.com", "password": "another-pass-9"}).json()
    other_h = {"Authorization": f"Bearer {other['token']}"}
    up = _upload(client, user, sample_jpeg)
    jid = client.post("/api/jobs", headers=user["headers"], json={
        "upload_id": up["upload_id"], "jewellery_type": "ring", "style": "studio"}).json()["id"]
    assert client.get(f"/api/jobs/{jid}", headers=other_h).status_code == 404
    # nor can they reuse someone else's upload
    assert client.post("/api/jobs", headers=other_h, json={
        "upload_id": up["upload_id"], "jewellery_type": "ring", "style": "studio"}).status_code == 404


def test_admin_guard_and_prompt_overrides(client, user):
    assert client.get("/api/admin/stats", headers=user["headers"]).status_code == 403
    boss = client.post("/api/auth/signup", json={"email": "boss@example.com", "password": "boss-password-1"})
    if boss.status_code != 200:   # another test file may have created the admin first
        boss = client.post("/api/auth/login", json={"email": "boss@example.com", "password": "boss-password-1"})
    h = {"Authorization": f"Bearer {boss.json()['token']}"}
    assert client.get("/api/admin/stats", headers=h).status_code == 200

    text = "A custom scene: moonlit marble terrace with a single orchid and soft pearl light."
    assert client.put("/api/admin/prompts", headers=h, json={
        "jewellery_type": "ring", "style": "studio", "scene_text": text}).json()["version"] == 1
    p = client.get("/api/admin/prompts/preview", headers=h, params={"jewellery_type": "ring", "style": "studio"}).json()["prompt"]
    assert "moonlit marble terrace" in p
    client.delete("/api/admin/prompts", headers=h, params={"jewellery_type": "ring", "style": "studio"})
    p = client.get("/api/admin/prompts/preview", headers=h, params={"jewellery_type": "ring", "style": "studio"}).json()["prompt"]
    assert "moonlit" not in p


def test_dev_topup_and_ledger(client, user):
    r = client.post("/api/credits/dev-topup", headers=user["headers"], json={"package": "solo"})
    assert r.json()["credits"] == 23
    hist = client.get("/api/credits/history", headers=user["headers"]).json()
    assert hist[0]["reason"] == "dev_topup" and hist[0]["delta"] == 20


def test_admin_provider_status_and_test_render(client):
    boss = client.post("/api/auth/signup", json={"email": "boss@example.com", "password": "boss-password-1"})
    if boss.status_code != 200:
        boss = client.post("/api/auth/login", json={"email": "boss@example.com", "password": "boss-password-1"})
    h = {"Authorization": f"Bearer {boss.json()['token']}"}
    st = client.get("/api/admin/provider", headers=h).json()
    assert st["chain"] == ["mock"] and "Demo mode" in st["warning"] and "key" not in str(st["configured"]).lower().replace("gemini", "")
    r = client.post("/api/admin/provider/test", headers=h)
    assert r.status_code == 200 and r.json()["provider"] == "mock"
    assert client.get(r.json()["url"]).status_code == 200
