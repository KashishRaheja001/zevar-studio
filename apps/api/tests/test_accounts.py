"""Password reset, profile, deleting data, and the admin's people/orders tools."""
import re
import time

import pytest

from app import mailer, site
from app.config import settings

PW = "correct-horse-1"


def _h(token):
    return {"Authorization": f"Bearer {token}"}


def _signup(client, email, password=PW):
    r = client.post("/api/auth/signup", json={"email": email, "password": password, "name": "T"})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture()
def admin(client):
    r = client.post("/api/auth/signup", json={"email": "boss@example.com", "password": "boss-password-1", "name": "Boss"})
    if r.status_code != 200:
        r = client.post("/api/auth/login", json={"email": "boss@example.com", "password": "boss-password-1"})
    assert r.status_code == 200, r.text
    yield _h(r.json()["token"])
    site.reset()
    site.reset_packs()


@pytest.fixture()
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send", lambda to, subject, body: sent.append((to, subject, body)) or True)
    return sent


def _token_from(outbox):
    return re.search(r"token=([\w\-]+)", outbox[-1][2]).group(1)


# ------------------------------------------------------------------ forgotten password

def test_forgot_reset_login_flow(client, outbox):
    email = "forgetful@example.com"
    old = _signup(client, email)
    r = client.post("/api/auth/forgot", json={"email": email})
    assert r.status_code == 200 and "If an account exists" in r.json()["message"]
    assert outbox and outbox[-1][0] == email
    token = _token_from(outbox)

    r = client.post("/api/auth/reset", json={"token": token, "password": "brand-new-pass-9"})
    assert r.status_code == 200, r.text
    assert client.post("/api/auth/login", json={"email": email, "password": PW}).status_code == 401
    assert client.post("/api/auth/login", json={"email": email, "password": "brand-new-pass-9"}).status_code == 200
    # the link works once, and the old sign-in no longer works
    assert client.post("/api/auth/reset", json={"token": token, "password": "another-pass-77"}).status_code == 400
    assert client.get("/api/users/me", headers=_h(old["token"])).status_code == 401
    assert client.get("/api/users/me", headers=_h(r.json()["token"])).status_code == 200


def test_forgot_does_not_reveal_which_emails_exist(client, outbox):
    a = client.post("/api/auth/forgot", json={"email": "nobody-here@example.com"})
    assert a.status_code == 200 and a.json()["message"].startswith("If an account exists")
    assert outbox == []


def test_reset_rejects_garbage_and_expired_links(client, outbox):
    assert client.post("/api/auth/reset", json={"token": "x" * 40, "password": "brand-new-pass-9"}).status_code == 400
    email = "expiring@example.com"
    _signup(client, email)
    client.post("/api/auth/forgot", json={"email": email})
    token = _token_from(outbox)
    from sqlalchemy import update
    from app.db import PasswordReset, session_scope

    with session_scope() as session:
        session.execute(update(PasswordReset).values(expires_at="2000-01-01T00:00:00Z"))
    assert client.post("/api/auth/reset", json={"token": token, "password": "brand-new-pass-9"}).status_code == 400


def test_new_reset_link_replaces_the_old_one(client, outbox):
    email = "twice@example.com"
    _signup(client, email)
    client.post("/api/auth/forgot", json={"email": email})
    first = _token_from(outbox)
    client.post("/api/auth/forgot", json={"email": email})
    second = _token_from(outbox)
    assert client.post("/api/auth/reset", json={"token": first, "password": "brand-new-pass-9"}).status_code == 400
    assert client.post("/api/auth/reset", json={"token": second, "password": "brand-new-pass-9"}).status_code == 200


# ------------------------------------------------------------------ profile

def test_update_name_and_change_email_needs_password(client, user):
    r = client.patch("/api/users/me", json={"name": "New Name"}, headers=user["headers"])
    assert r.status_code == 200 and r.json()["name"] == "New Name"
    r = client.patch("/api/users/me", json={"email": "moved@example.com"}, headers=user["headers"])
    assert r.status_code == 403
    r = client.patch("/api/users/me", json={"email": "moved@example.com", "current_password": PW}, headers=user["headers"])
    assert r.status_code == 200 and r.json()["email"] == "moved@example.com"


def test_cannot_take_someone_elses_email(client, user):
    _signup(client, "taken@example.com")
    r = client.patch("/api/users/me", json={"email": "taken@example.com", "current_password": PW}, headers=user["headers"])
    assert r.status_code == 409


def test_change_password_signs_out_other_devices(client):
    s = _signup(client, "changer@example.com")
    r = client.post("/api/users/me/password", json={"current_password": "wrong-pass-1", "new_password": "fresh-pass-123"}, headers=_h(s["token"]))
    assert r.status_code == 403
    r = client.post("/api/users/me/password", json={"current_password": PW, "new_password": "fresh-pass-123"}, headers=_h(s["token"]))
    assert r.status_code == 200
    assert client.get("/api/users/me", headers=_h(s["token"])).status_code == 401
    assert client.get("/api/users/me", headers=_h(r.json()["token"])).status_code == 200


def test_delete_account_needs_password_and_erases_everything(client, sample_jpeg):
    s = _signup(client, "leaving@example.com")
    h = _h(s["token"])
    client.post("/api/credits/dev-topup", json={"package": "starter"}, headers=h)
    up = client.post("/api/uploads", files={"file": ("p.jpg", sample_jpeg, "image/jpeg")}, headers=h).json()
    job = client.post("/api/jobs", json={"upload_id": up["upload_id"], "jewellery_type": "ring", "style": "studio",
                                         "output_format": "catalogue", "quality": "standard"}, headers=h).json()
    for _ in range(60):
        if client.get(f"/api/jobs/{job['id']}", headers=h).json()["status"] in ("completed", "failed"):
            break
        time.sleep(0.5)
    assert (settings.data_dir / "outputs" / s["user"]["id"]).exists()
    assert client.request("DELETE", "/api/users/me", json={"password": "nope-nope-1"}, headers=h).status_code == 403
    assert client.request("DELETE", "/api/users/me", json={"password": PW}, headers=h).status_code == 200
    assert client.post("/api/auth/login", json={"email": "leaving@example.com", "password": PW}).status_code == 401
    assert not (settings.generated_dir / s["user"]["id"]).exists()
    assert not (settings.data_dir / "outputs" / s["user"]["id"]).exists()
    assert not (settings.uploads_dir / s["user"]["id"]).exists()


# ------------------------------------------------------------------ your own photos

def test_delete_own_photo_and_upload(client, user, sample_jpeg):
    h = user["headers"]
    up = client.post("/api/uploads", files={"file": ("p.jpg", sample_jpeg, "image/jpeg")}, headers=h).json()
    assert [u["id"] for u in client.get("/api/uploads", headers=h).json()] == [up["upload_id"]]
    job = client.post("/api/jobs", json={"upload_id": up["upload_id"], "jewellery_type": "ring", "style": "studio",
                                         "output_format": "catalogue", "quality": "standard"}, headers=h).json()
    for _ in range(60):
        if client.get(f"/api/jobs/{job['id']}", headers=h).json()["status"] in ("completed", "failed"):
            break
        time.sleep(0.5)
    assert client.delete(f"/api/uploads/{up['upload_id']}", headers=h).status_code == 409   # a photo still uses it
    assert client.delete(f"/api/jobs/{job['id']}", headers=h).status_code == 200
    assert client.get(f"/api/jobs/{job['id']}", headers=h).status_code == 404
    assert client.delete(f"/api/uploads/{up['upload_id']}", headers=h).status_code == 200
    assert client.delete(f"/api/jobs/{job['id']}", headers=h).status_code == 404


def test_people_cannot_delete_each_others_photos(client, user, sample_jpeg):
    other = _signup(client, "other-owner@example.com")
    up = client.post("/api/uploads", files={"file": ("p.jpg", sample_jpeg, "image/jpeg")}, headers=_h(other["token"])).json()
    assert client.delete(f"/api/uploads/{up['upload_id']}", headers=user["headers"]).status_code == 404


# ------------------------------------------------------------------ admin: people

def test_admin_creates_edits_resets_and_deletes_a_user(client, admin, outbox):
    r = client.post("/api/admin/users", json={"email": "Fresh@Example.com", "name": "Fresh", "credits": 5}, headers=admin)
    assert r.status_code == 200, r.text
    uid, link = r.json()["id"], r.json()["reset_link"]
    assert "token=" in link and r.json()["emailed"] is True
    # the new person picks a password from the link and signs in with 5 credits
    token = link.split("token=")[1]
    done = client.post("/api/auth/reset", json={"token": token, "password": "chosen-pass-123"})
    assert done.status_code == 200 and done.json()["user"]["credits"] == 5

    assert client.get(f"/api/admin/users/{uid}", headers=admin).json()["ledger"][0]["delta"] == 5
    r = client.patch(f"/api/admin/users/{uid}", json={"name": "Renamed", "email": "renamed@example.com"}, headers=admin)
    assert r.status_code == 200 and r.json()["name"] == "Renamed" and r.json()["email"] == "renamed@example.com"
    assert client.post(f"/api/admin/users/{uid}/reset-link", headers=admin).json()["reset_link"]
    assert client.delete(f"/api/admin/users/{uid}", headers=admin).status_code == 200
    assert client.get(f"/api/admin/users/{uid}", headers=admin).status_code == 404


def test_admin_cannot_remove_or_delete_themselves(client, admin):
    me = next(u for u in client.get("/api/admin/users?q=boss@", headers=admin).json() if u["email"] == "boss@example.com")
    assert client.delete(f"/api/admin/users/{me['id']}", headers=admin).status_code == 409
    assert client.patch(f"/api/admin/users/{me['id']}", json={"is_admin": False}, headers=admin).status_code == 409


def test_duplicate_email_refused_for_admin_create(client, admin):
    _signup(client, "dupe@example.com")
    assert client.post("/api/admin/users", json={"email": "dupe@example.com"}, headers=admin).status_code == 409


def test_normal_users_cannot_use_the_people_tools(client, user):
    uid = user["id"]
    for method, url in [("GET", f"/api/admin/users/{uid}"), ("DELETE", f"/api/admin/users/{uid}"),
                        ("POST", f"/api/admin/users/{uid}/reset-link"), ("GET", "/api/admin/orders")]:
        assert client.request(method, url, headers=user["headers"]).status_code == 403


# ------------------------------------------------------------------ admin: orders waiting for payment

@pytest.fixture()
def manual(monkeypatch):
    monkeypatch.setattr(settings, "env", "prod")
    monkeypatch.setattr(settings, "pay_upi_id", "shop@okbank")
    yield
    site.reset()


def test_manual_order_is_recorded_once_and_approved_into_credits(client, user, admin, manual):
    first = client.post("/api/credits/orders", json={"package": "solo"}, headers=user["headers"]).json()
    again = client.post("/api/credits/orders", json={"package": "solo"}, headers=user["headers"]).json()
    assert first["order_id"] == again["order_id"]           # tapping Buy twice does not create two requests
    pending = [o for o in client.get("/api/admin/orders?status=awaiting_payment", headers=admin).json() if o["id"] == first["order_id"]]
    assert len(pending) == 1 and pending[0]["email"] == user["email"] and pending[0]["amount_inr"] == 1499

    assert client.post(f"/api/admin/orders/{first['order_id']}/approve", headers=admin).status_code == 200
    me = client.get("/api/users/me", headers=user["headers"]).json()
    assert me["credits"] == 3 + 20 and me["has_purchased"] is True        # 3 welcome credits + the Solo pack
    assert client.post(f"/api/admin/orders/{first['order_id']}/approve", headers=admin).status_code == 409
    assert client.get("/api/users/me", headers=user["headers"]).json()["credits"] == 23   # never credited twice
    mine = client.get("/api/credits/orders", headers=user["headers"]).json()
    assert mine[0]["status"] == "paid"


def test_rejected_order_cannot_be_approved(client, user, admin, manual):
    o = client.post("/api/credits/orders", json={"package": "signature"}, headers=user["headers"]).json()
    assert client.post(f"/api/admin/orders/{o['order_id']}/reject", headers=admin).status_code == 200
    assert client.post(f"/api/admin/orders/{o['order_id']}/approve", headers=admin).status_code == 409
    assert client.get("/api/users/me", headers=user["headers"]).json()["credits"] == 3
