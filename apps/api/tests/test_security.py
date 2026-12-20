"""Security hardening regression tests."""
import re

from fastapi.testclient import TestClient

from app import mailer


def test_spoofed_origin_cannot_poison_reset_link(client: TestClient, monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send", lambda to, subject, body: sent.append((to, subject, body)) or True)
    email = "sec-origin@example.com"
    client.post("/api/auth/signup", json={"email": email, "password": "correct-horse-1", "name": "Sec"})

    r = client.post(
        "/api/auth/forgot",
        json={"email": email},
        headers={"Origin": "https://evil-attacker.example"},
    )
    assert r.status_code == 200
    assert sent
    link = re.search(r"https?://\S+", sent[-1][2]).group(0)
    assert "evil-attacker.example" not in link


def test_untrusted_x_forwarded_for_cannot_bypass_login_rate_limit(client: TestClient):
    from starlette.requests import Request
    from app.deps import client_ip

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/auth/login",
        "headers": [(b"x-forwarded-for", b"1.2.3.4")],
        "client": ("198.51.100.25", 12345),
    }
    req = Request(scope)
    assert client_ip(req) == "198.51.100.25"

    trusted_scope = {**scope, "client": ("127.0.0.1", 12345)}
    assert client_ip(Request(trusted_scope)) == "1.2.3.4"


def test_security_headers_present(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"
    assert r.headers.get("x-permitted-cross-domain-policies") == "none"
    assert r.headers.get("cache-control") == "no-store"


def test_cors_wildcard_and_500_headers(monkeypatch):
    import importlib
    from fastapi.testclient import TestClient

    monkeypatch.setenv("CORS_ORIGINS", "https://zevar-studio-*.vercel.app,https://example.com")
    import app.config
    import app.main

    try:
        importlib.reload(app.config)
        importlib.reload(app.main)

        s = app.config.settings
        assert s.is_allowed_origin("https://zevar-studio-git-main-kashish.vercel.app")
        assert s.is_allowed_origin("https://example.com")
        assert not s.is_allowed_origin("https://evil.example")

        with TestClient(app.main.app, raise_server_exceptions=False) as c:
            monkeypatch.setattr(app.routers.public, "session_scope", lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("boom")))
            r = c.get("/api/public/showcase", headers={"Origin": "https://zevar-studio-abc123.vercel.app"})
            assert r.status_code == 500
            assert r.headers.get("access-control-allow-origin") == "https://zevar-studio-abc123.vercel.app"
    finally:
        monkeypatch.undo()
        importlib.reload(app.config)
        importlib.reload(app.main)
