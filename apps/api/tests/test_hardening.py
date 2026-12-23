"""Regression tests for the security, pipeline and data fixes."""
import inspect
import io
import os
import time

import numpy as np
from fastapi import Request
from PIL import Image

from app.config import settings


def _upload(client, user, data: bytes) -> dict:
    r = client.post("/api/uploads", headers=user["headers"], files={"file": ("a.jpg", data, "image/jpeg")})
    assert r.status_code == 200, r.text
    return r.json()


def _job(client, user, upload_id: str) -> dict:
    r = client.post("/api/jobs", headers=user["headers"],
                    json={"upload_id": upload_id, "jewellery_type": "ring", "style": "studio"})
    assert r.status_code == 200, r.text
    job_id = r.json()["id"]
    for _ in range(200):
        job = client.get(f"/api/jobs/{job_id}", headers=user["headers"]).json()
        if job["status"] in ("completed", "failed"):
            return job
        time.sleep(0.05)
    raise AssertionError("job did not finish")


# ---------------------------------------------------------------- security

def test_media_does_not_serve_the_database_or_the_signing_secret(client, user, sample_jpeg):
    url = _upload(client, user, sample_jpeg)["url"]
    assert client.get(url).status_code == 200
    for path in ("/media/.jwt_secret", "/media/app.db", "/media/app.db-wal", "/media/uploads/../app.db"):
        assert client.get(path).status_code == 404, path


def test_reset_link_ignores_a_forged_host_in_production(client, user, monkeypatch):
    from app import accounts

    links: list[str] = []
    monkeypatch.setattr(accounts, "send_reset_email", lambda _email, link: links.append(link) or True)
    monkeypatch.setattr(settings, "env", "prod")
    monkeypatch.setattr(settings, "public_url", "")
    r = client.post("/api/auth/forgot", json={"email": user["email"]}, headers={"Host": "evil.example"})
    assert r.status_code == 200
    assert not any("evil.example" in link for link in links)


def test_forwarded_for_uses_the_address_added_by_the_trusted_proxy():
    from app.deps import client_ip

    scope = {"type": "http", "client": ("127.0.0.1", 1), "headers": [(b"x-forwarded-for", b"6.6.6.6, 1.2.3.4")]}
    assert client_ip(Request(scope)) == "1.2.3.4"


def test_changing_email_cannot_grant_admin(client, user, monkeypatch):
    monkeypatch.setattr(settings, "admin_emails", {"owner@example.com"})
    r = client.patch("/api/users/me", headers=user["headers"],
                     json={"email": "owner@example.com", "current_password": "correct-horse-1"})
    assert r.status_code == 403
    assert client.get("/api/users/me", headers=user["headers"]).json()["is_admin"] is False


def test_deleting_an_account_removes_its_finished_photos(client, user, sample_jpeg):
    job = _job(client, user, _upload(client, user, sample_jpeg)["upload_id"])
    assert job["status"] == "completed", job
    path = settings.data_dir / job["output_full_url"].removeprefix("/media/")
    assert path.is_file()
    r = client.request("DELETE", "/api/users/me", headers=user["headers"], json={"password": "correct-horse-1"})
    assert r.status_code == 200
    assert not path.exists()


# ---------------------------------------------------------------- pipeline

def test_stored_upload_is_not_colour_enhanced(client, user, sample_jpeg):
    """Enhancement happens once, at render time. Storing enhanced pixels made it happen twice."""
    url = _upload(client, user, sample_jpeg)["url"]
    stored = np.asarray(Image.open(io.BytesIO(client.get(url).content)).convert("RGB"), dtype=np.float32)
    original = np.asarray(Image.open(io.BytesIO(sample_jpeg)).convert("RGB"), dtype=np.float32)
    assert np.abs(stored - original).mean() < 1.5


def test_upload_runs_off_the_event_loop():
    from app.routers.jobs import upload

    assert not inspect.iscoroutinefunction(upload)


def test_outputs_are_stored_as_webp_and_working_files_are_removed(client, user, sample_jpeg):
    job = _job(client, user, _upload(client, user, sample_jpeg)["upload_id"])
    assert job["output_full_url"].endswith("full.webp")
    assert job["output_thumb_url"].endswith("thumb.webp")
    assert client.get(job["output_full_url"]).headers["content-type"] == "image/webp"
    assert not list((settings.generated_dir / user["id"]).rglob("*.*"))


class _FakeProvider:
    name = "fake"
    deterministic = True
    checks_itself = True
    uses_roi_crop = False

    def __init__(self):
        self.renders = 0

    def supports(self, _style):
        return True

    def render(self, image_jpeg, *_args, **_kwargs):
        self.renders += 1
        return image_jpeg


def _generate(data: bytes, out_dir):
    from app.pipeline import engine

    return engine.generate(data, jewellery_type="ring", style="studio", output_format="catalogue",
                           quality="standard", notes=None, out_dir=out_dir, base_name="t")


def test_cache_hit_skips_preprocessing_and_prompt_edits_miss(client, sample_jpeg, tmp_path, monkeypatch):
    from app import prompts
    from app.pipeline import engine, preprocess

    fake = _FakeProvider()
    monkeypatch.setattr(engine, "provider_chain", lambda: [fake])
    monkeypatch.setattr(engine, "CACHE_DIR", tmp_path)
    calls = []
    real_prepare = preprocess.prepare
    monkeypatch.setattr(preprocess, "prepare", lambda data: calls.append(1) or real_prepare(data))

    first = _generate(sample_jpeg, tmp_path / "1")
    second = _generate(sample_jpeg, tmp_path / "2")
    assert (fake.renders, len(calls)) == (1, 1)
    assert second.qa["input_quality"] == first.qa["input_quality"]

    prompts.set_scene_override("ring", "studio", "A completely different studio scene for the test.", "", "t")
    try:
        _generate(sample_jpeg, tmp_path / "3")
    finally:
        prompts.clear_scene_override("ring", "studio")
    assert fake.renders == 2


def test_old_cache_entries_are_pruned(tmp_path, monkeypatch):
    from app.pipeline import engine

    monkeypatch.setattr(engine, "CACHE_DIR", tmp_path)
    old = tmp_path / "old.jpg"
    old.write_bytes(b"x")
    stale = time.time() - (engine.CACHE_MAX_AGE_DAYS + 1) * 86400
    os.utime(old, (stale, stale))
    engine._cache_put("new", b"y", "fake", {})
    assert not old.exists()
    assert (tmp_path / "new.jpg").exists()


# ---------------------------------------------------------------- data

def test_credit_is_kept_when_the_job_cannot_be_saved(client, user, sample_jpeg, monkeypatch):
    from app.routers import jobs as jobs_router

    upload_id = _upload(client, user, sample_jpeg)["upload_id"]
    before = client.get("/api/users/me", headers=user["headers"]).json()["credits"]

    def boom(*_a, **_k):
        raise RuntimeError("database went away")

    monkeypatch.setattr(jobs_router, "_job_out", boom)
    r = client.post("/api/jobs", headers=user["headers"],
                    json={"upload_id": upload_id, "jewellery_type": "ring", "style": "studio"})
    assert r.status_code == 500
    assert client.get("/api/users/me", headers=user["headers"]).json()["credits"] == before
