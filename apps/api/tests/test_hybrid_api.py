"""Exact-piece option and the fallback charge, through the API."""
import io
import time

import pytest

from app import credits, jobs as jobs_mod
from app.config import settings
from app.db import session_scope
from app.pipeline import engine, providers


def _upload(client, user, data) -> str:
    r = client.post("/api/uploads", headers=user["headers"], files={"file": ("p.jpg", io.BytesIO(data), "image/jpeg")})
    assert r.status_code == 200, r.text
    return r.json()["upload_id"]


def _create(client, user, upload_id, **extra):
    body = {"upload_id": upload_id, "jewellery_type": "ring", "style": "white", **extra}
    return client.post("/api/jobs", headers=user["headers"], json=body)


def _wait(client, user, job_id) -> dict:
    for _ in range(200):
        job = client.get(f"/api/jobs/{job_id}", headers=user["headers"]).json()
        if job["status"] in ("completed", "failed"):
            return job
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def _balance(client, user) -> int:
    return client.get("/api/users/me", headers=user["headers"]).json()["credits"]


class _Cut:
    name = "cutout"

    def available(self):
        return True

    def supports(self, style):
        return style in ("white", "macro")


@pytest.fixture()
def cutout_ready(monkeypatch):
    monkeypatch.setitem(providers._REGISTRY, "cutout", _Cut())


def _fake_generate(seen, *, fallback: bool):
    def generate(input_bytes, *, out_dir, **kw):
        seen["exact_piece"] = kw.get("exact_piece")
        paths = [out_dir / n for n in ("full.webp", "thumb.webp", "original.jpg")]
        for path in paths:
            path.write_bytes(b"x")
        return engine.GenerationResult(*paths, width=1, height=1, provider="cutout", qa={}, attempts=1,
                                       exact_fallback=fallback)
    return generate


def test_exact_piece_on_person_look_is_refused_without_charge(client, user, sample_jpeg, cutout_ready):
    upload_id = _upload(client, user, sample_jpeg)
    before = _balance(client, user)
    r = _create(client, user, upload_id, style="bridal", exact_piece=True)
    assert r.status_code == 422
    assert r.json()["detail"] == "Exact piece works only for looks without a person."
    assert _balance(client, user) == before


def test_fallback_job_charges_one_credit(client, user, sample_jpeg, monkeypatch):
    monkeypatch.setattr(jobs_mod, "generate", _fake_generate({}, fallback=True))
    upload_id = _upload(client, user, sample_jpeg)
    before = _balance(client, user)
    job = _wait(client, user, _create(client, user, upload_id, quality="premium").json()["id"])
    assert job["status"] == "completed" and job["exact_fallback"] is True
    assert job["credits_used"] == 1 and _balance(client, user) == before - 1


def test_exact_piece_is_passed_to_generate(client, user, sample_jpeg, monkeypatch, cutout_ready):
    seen: dict = {}
    monkeypatch.setattr(jobs_mod, "generate", _fake_generate(seen, fallback=False))
    r = _create(client, user, _upload(client, user, sample_jpeg), exact_piece=True)
    assert r.status_code == 200, r.text
    job = _wait(client, user, r.json()["id"])
    assert seen["exact_piece"] is True and job["exact_piece"] is True and job["exact_fallback"] is False


def test_config_lists_exact_piece_styles(client, monkeypatch, cutout_ready):
    assert client.get("/api/config").json()["exact_piece_styles"] == []
    monkeypatch.setattr(settings, "gemini_api_key", "k")
    monkeypatch.setattr(settings, "qa_enabled", True)
    assert client.get("/api/config").json()["exact_piece_styles"] == ["white", "macro"]


def test_config_names_the_ai_services_that_get_photos(client, monkeypatch):
    def services():
        return client.get("/api/config").json()["ai_services"]

    assert services() == []
    monkeypatch.setattr(settings, "gemini_api_key", "k")
    assert services() == ["Google's AI"]
    monkeypatch.setattr(settings, "fal_key", "f")
    assert services() == ["Google's AI", "fal.ai"]
    monkeypatch.setattr(settings, "qa_enabled", False)
    assert services() == []  # demo renders only
    monkeypatch.setattr(settings, "provider", "gemini")
    assert services() == ["Google's AI"]
