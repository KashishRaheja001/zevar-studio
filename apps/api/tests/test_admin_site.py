"""Admin-editable settings and pricing: the operator changes these without a redeploy."""
import pytest

from app import site


@pytest.fixture()
def admin(client):
    r = client.post("/api/auth/signup", json={"email": "boss@example.com", "password": "boss-password-1", "name": "Boss"})
    if r.status_code != 200:
        r = client.post("/api/auth/login", json={"email": "boss@example.com", "password": "boss-password-1"})
    assert r.status_code == 200, r.text
    yield {"Authorization": f"Bearer {r.json()['token']}"}
    site.reset()
    site.reset_packs()


def test_only_admins_can_change_settings(client, user):
    assert client.put("/api/admin/site", json={"values": {"pay_upi_id": "a@b"}}, headers=user["headers"]).status_code == 403
    assert client.put("/api/admin/packs", json={"packs": []}, headers=user["headers"]).status_code == 403


def test_payment_details_saved_in_admin_reach_customers(client, user, admin, monkeypatch):
    monkeypatch.setattr("app.config.settings.env", "prod")
    r = client.put("/api/admin/site", json={"values": {"pay_upi_id": "kashish@okbank", "pay_whatsapp": "+91 98765-43210",
                                                      "pay_payee": "Kashish", "pay_note": "Replies within 2 hours"}}, headers=admin)
    assert r.status_code == 200, r.text
    cfg = client.get("/api/config").json()
    assert cfg["payments"] == "manual"
    assert cfg["manual_pay"] == {"upi_id": "kashish@okbank", "payee": "Kashish", "whatsapp": "919876543210", "note": "Replies within 2 hours"}
    order = client.post("/api/credits/orders", json={"package": "solo"}, headers=user["headers"]).json()
    assert order["mode"] == "manual" and order["upi_id"] == "kashish@okbank" and order["note"] == "Replies within 2 hours"


@pytest.mark.parametrize("values", [
    {"pay_upi_id": "not a upi id"}, {"pay_whatsapp": "123"}, {"theme_default": "neon"}, {"signup_credits": -1},
    {"signup_credits": "lots"}, {"support_email": "nope"}, {"brand_name": " "}, {"disabled_styles": ["nonexistent"]}, {"mystery": 1},
])
def test_bad_values_are_refused_with_a_message(client, admin, values):
    r = client.put("/api/admin/site", json={"values": values}, headers=admin)
    assert r.status_code == 422 and r.json()["detail"]


def test_default_look_and_picker_reach_the_page_boot_script(client, admin):
    client.put("/api/admin/site", json={"values": {"theme_default": "emerald", "theme_picker": False}}, headers=admin)
    js = client.get("/site-config.js")
    assert js.status_code == 200 and "javascript" in js.headers["content-type"]
    assert '"theme": "emerald"' in js.text and '"picker": false' in js.text
    cfg = client.get("/api/config").json()
    assert cfg["theme"] == "emerald" and cfg["theme_picker"] is False


def test_discount_price_shows_original_and_percent_off(client, admin, user):
    packs = [{"name": "Solo", "credits": 20, "amount_inr": 999, "list_price_inr": 1499, "badge": "Launch offer"},
             {"name": "Big", "credits": 100, "amount_inr": 3999}]
    r = client.put("/api/admin/packs", json={"packs": packs}, headers=admin)
    assert r.status_code == 200, r.text
    shown = {p["name"]: p for p in client.get("/api/config").json()["packages"]}
    assert shown["Solo"]["amount_inr"] == 999 and shown["Solo"]["list_price_inr"] == 1499 and shown["Solo"]["discount_pct"] == 33
    assert shown["Big"]["list_price_inr"] is None and shown["Big"]["discount_pct"] == 0
    # the customer is asked for the discounted price, never the original one
    order = client.post("/api/credits/orders", json={"package": "solo"}, headers=user["headers"])
    assert order.status_code == 200 and order.json()["amount_inr"] == 999


def test_pack_rules(client, admin):
    bad = [
        [{"name": "A", "credits": 5, "amount_inr": 500, "list_price_inr": 400}],   # original below the price
        [{"name": "", "credits": 5, "amount_inr": 500}],
        [{"name": "A", "credits": 0, "amount_inr": 500}],
        [{"name": "A", "credits": 5, "amount_inr": 0}],
        [{"name": "A", "credits": 5, "amount_inr": 500, "active": False}],         # nothing left on sale
        [],
    ]
    for packs in bad:
        assert client.put("/api/admin/packs", json={"packs": packs}, headers=admin).status_code == 422, packs


def test_inactive_pack_is_hidden_and_cannot_be_bought(client, admin, user):
    packs = [{"name": "Keep", "credits": 5, "amount_inr": 500}, {"name": "Hidden", "credits": 9, "amount_inr": 900, "active": False}]
    client.put("/api/admin/packs", json={"packs": packs}, headers=admin)
    assert [p["name"] for p in client.get("/api/config").json()["packages"]] == ["Keep"]
    assert client.post("/api/credits/orders", json={"package": "hidden"}, headers=user["headers"]).status_code == 422


def test_free_credits_for_new_accounts_come_from_settings(client, admin):
    client.put("/api/admin/site", json={"values": {"signup_credits": 2}}, headers=admin)
    r = client.post("/api/auth/signup", json={"email": "newbie@example.com", "password": "correct-horse-1", "name": "N"})
    assert r.status_code == 200
    me = client.get("/api/users/me", headers={"Authorization": f"Bearer {r.json()['token']}"}).json()
    assert me["credits"] == 2


def test_maintenance_and_hidden_looks_block_new_jobs(client, admin, user, sample_jpeg):
    up = client.post("/api/uploads", files={"file": ("p.jpg", sample_jpeg, "image/jpeg")}, headers=user["headers"]).json()
    body = {"upload_id": up["upload_id"], "jewellery_type": "ring", "style": "studio", "output_format": "catalogue", "quality": "standard"}
    client.put("/api/admin/site", json={"values": {"maintenance": True, "maintenance_message": "Back at 6pm"}}, headers=admin)
    r = client.post("/api/jobs", json=body, headers=user["headers"])
    assert r.status_code == 503 and r.json()["detail"] == "Back at 6pm"
    client.put("/api/admin/site", json={"values": {"maintenance": False, "disabled_styles": ["studio"]}}, headers=admin)
    assert {s["key"]: s["available"] for s in client.get("/api/config").json()["styles"]}["studio"] is False
    assert client.post("/api/jobs", json=body, headers=user["headers"]).status_code == 422


def test_reset_goes_back_to_defaults(client, admin):
    client.put("/api/admin/site", json={"values": {"hero_title": "Hello"}}, headers=admin)
    assert client.get("/api/config").json()["hero_title"] == "Hello"
    assert client.post("/api/admin/site/reset", headers=admin).status_code == 200
    assert client.get("/api/config").json()["hero_title"] is None
