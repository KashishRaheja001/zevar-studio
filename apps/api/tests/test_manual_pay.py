"""Manual UPI payments: no gateway, the customer pays a UPI id and the operator adds the credits."""
from app.config import settings


def _enable(monkeypatch, *, env="prod"):
    monkeypatch.setattr(settings, "env", env)
    monkeypatch.setattr(settings, "pay_upi_id", "shop@okbank")
    monkeypatch.setattr(settings, "pay_payee", "Zevar Studio")
    monkeypatch.setattr(settings, "pay_whatsapp", "919876543210")


def test_config_announces_manual_payments(client, monkeypatch):
    _enable(monkeypatch)
    cfg = client.get("/api/config").json()
    assert cfg["payments"] == "manual"
    assert cfg["manual_pay"] == {"upi_id": "shop@okbank", "payee": "Zevar Studio", "whatsapp": "919876543210", "note": None}


def test_order_returns_upi_details_and_grants_nothing(client, user, monkeypatch):
    _enable(monkeypatch)
    before = client.get("/api/users/me", headers=user["headers"]).json()["credits"]
    r = client.post("/api/credits/orders", json={"package": "solo"}, headers=user["headers"])
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] == "manual" and body["amount_inr"] == 1499 and body["upi_id"] == "shop@okbank"
    assert user["email"] in body["reference"]
    assert client.get("/api/users/me", headers=user["headers"]).json()["credits"] == before


def test_dev_topup_is_closed_when_manual_pay_is_on(client, user, monkeypatch):
    _enable(monkeypatch, env="dev")
    r = client.post("/api/credits/dev-topup", json={"package": "solo"}, headers=user["headers"])
    assert r.status_code == 404


def test_prod_without_any_payment_setup_says_so(client, user, monkeypatch):
    monkeypatch.setattr(settings, "env", "prod")
    monkeypatch.setattr(settings, "pay_upi_id", "")
    assert client.get("/api/config").json()["payments"] == "off"
    r = client.post("/api/credits/orders", json={"package": "solo"}, headers=user["headers"])
    assert r.status_code == 503
