"""Provider adapters tested against recorded-shape responses (no network, no keys)."""
import base64
import io

import httpx
import pytest
from PIL import Image

from app.config import settings
from app.pipeline import engine, providers
from app.pipeline.providers import ProviderError
from app.pipeline.providers import fal as fal_mod
from app.pipeline.providers import gemini as gemini_mod


def _png(size=(600, 800), color=(200, 150, 60)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", size, color)
    # a bit of structure so the QA "blank image" check passes
    for x in range(0, size[0], 20):
        for y in range(0, size[1], 40):
            img.putpixel((x, y), (10, 90, 70))
    img.save(buf, format="PNG")
    return buf.getvalue()


class _Resp:
    def __init__(self, status=200, payload=None, content=b"", text=""):
        self.status_code = status
        self._payload = payload or {}
        self.content = content
        self.text = text or str(payload)

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("bad", request=None, response=None)


def test_gemini_request_shape(monkeypatch):
    monkeypatch.setattr(settings, "gemini_image_size", "2K")
    body = gemini_mod.build_request(b"jpegbytes", "make it shine", "3:4", seed=7)
    cfg = body["generationConfig"]
    assert cfg["responseModalities"] == ["TEXT", "IMAGE"]
    assert cfg["imageConfig"] == {"aspectRatio": "3:4", "imageSize": "2K"}
    assert cfg["seed"] == 7
    parts = body["contents"][0]["parts"]
    assert parts[0]["text"] == "make it shine"
    assert base64.b64decode(parts[1]["inline_data"]["data"]) == b"jpegbytes"


def test_gemini_parses_camel_and_snake_inline_data():
    raw = _png()
    enc = base64.b64encode(raw).decode()
    assert gemini_mod.parse_response({"candidates": [{"content": {"parts": [{"text": "hi"}, {"inlineData": {"data": enc}}]}}]}) == raw
    assert gemini_mod.parse_response({"candidates": [{"content": {"parts": [{"inline_data": {"data": enc}}]}}]}) == raw


def test_gemini_error_classification():
    with pytest.raises(ProviderError) as blocked:
        gemini_mod.parse_response({"promptFeedback": {"blockReason": "SAFETY"}})
    assert not blocked.value.retryable

    with pytest.raises(ProviderError) as text_only:
        gemini_mod.parse_response({"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "sorry"}]}}]})
    assert text_only.value.retryable  # a plain "no image" answer is worth one more try

    with pytest.raises(ProviderError) as safety:
        gemini_mod.parse_response({"candidates": [{"finishReason": "IMAGE_SAFETY", "content": {"parts": []}}]})
    assert not safety.value.retryable


@pytest.mark.parametrize("status,retryable,fragment", [
    (503, True, "busy"), (429, True, "busy"), (403, False, "API key"), (404, False, "not found"), (400, False, "rejected"),
])
def test_gemini_http_errors(monkeypatch, status, retryable, fragment):
    monkeypatch.setattr(settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _Resp(status, text="boom"))
    with pytest.raises(ProviderError) as exc:
        gemini_mod.GeminiProvider().edit(_png(), "p", "1:1")
    assert exc.value.retryable is retryable and fragment in str(exc.value)


def test_gemini_success_and_key_header(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "secret-key")
    seen = {}
    out = _png()

    def fake_post(url, headers=None, json=None, timeout=None):
        seen.update(url=url, headers=headers)
        return _Resp(200, {"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(out).decode()}}]}}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    assert gemini_mod.GeminiProvider().edit(_png(), "p", "1:1") == out
    assert seen["headers"]["x-goog-api-key"] == "secret-key"
    assert "key=" not in seen["url"]  # the key must never go in the URL
    assert seen["url"].endswith(f"{settings.gemini_image_model}:generateContent")


def test_fal_success_and_request(monkeypatch):
    monkeypatch.setattr(settings, "fal_key", "fal-secret")
    out = _png()
    seen = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        seen.update(url=url, headers=headers, json=json)
        return _Resp(200, {"images": [{"url": "https://cdn.example/x.jpg", "content_type": "image/jpeg"}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Resp(200, content=out))
    assert fal_mod.FalProvider().edit(_png(), "prompt", "3:4", seed=1) == out
    assert seen["headers"]["Authorization"] == "Key fal-secret"
    assert seen["json"]["aspect_ratio"] == "3:4" and seen["json"]["image_url"].startswith("data:image/jpeg;base64,")


def test_fal_empty_response_is_retryable(monkeypatch):
    monkeypatch.setattr(settings, "fal_key", "k")
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _Resp(200, {"images": []}))
    with pytest.raises(ProviderError) as exc:
        fal_mod.FalProvider().edit(_png(), "p", "1:1")
    assert exc.value.retryable


def test_engine_falls_back_to_second_provider(monkeypatch):
    monkeypatch.setattr(settings, "provider", "gemini")
    monkeypatch.setattr(settings, "provider_fallback", ["fal"])
    monkeypatch.setattr(settings, "gemini_api_key", "g")
    monkeypatch.setattr(settings, "fal_key", "f")
    monkeypatch.setattr(engine.time, "sleep", lambda s: None)
    out = _png()

    def fake_post(url, headers=None, json=None, timeout=None):
        if "generativelanguage" in url:
            return _Resp(403, text="no")  # non-retryable: move straight to the fallback
        return _Resp(200, {"images": [{"url": "https://cdn.example/x.jpg"}]})

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Resp(200, content=out))
    data, name = engine._render_once("prompt", _png(), "1:1", "studio", "ring")
    assert name == "fal" and data == out
    st = providers.status()["health"]
    assert st["gemini"]["failed"] >= 1 and st["fal"]["ok"] >= 1


def test_engine_raises_friendly_error_when_all_providers_fail(monkeypatch):
    monkeypatch.setattr(settings, "provider", "gemini")
    monkeypatch.setattr(settings, "provider_fallback", [])
    monkeypatch.setattr(settings, "gemini_api_key", "g")
    monkeypatch.setattr(engine.time, "sleep", lambda s: None)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _Resp(503, text="down"))
    with pytest.raises(engine.PipelineError) as exc:
        engine._render_once("prompt", _png(), "1:1", "studio", "ring")
    assert "credit has been returned" in str(exc.value) and "503" in str(exc.value.__cause__)


def test_provider_status_warnings(monkeypatch):
    monkeypatch.setattr(settings, "provider", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    assert "API key is missing" in providers.status()["warning"]
    monkeypatch.setattr(settings, "provider", "mock")
    assert "Demo mode" in providers.status()["warning"]
    monkeypatch.setattr(settings, "provider", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "k")
    monkeypatch.setattr(settings, "qa_enabled", True)
    monkeypatch.setattr(settings, "cutout_allow_fallback", True)  # otherwise it warns that the cut-out is missing
    assert providers.status()["warning"] is None


def test_aspect_ratio_stated_in_prompt():
    from app.prompts import build_prompt

    assert "3:4 aspect ratio" in build_prompt("ring", "studio", "catalogue")
    assert "9:16 aspect ratio" in build_prompt("ring", "studio", "story")


def test_gemini_multi_angle_request_and_cache_isolation(monkeypatch, tmp_path):
    body = gemini_mod.build_request(b"img1", "prompt", "3:4", seed=1, extra_images=[b"img2", b"img3"])
    parts = body["contents"][0]["parts"]
    assert len(parts) == 4
    assert base64.b64decode(parts[2]["inline_data"]["data"]) == b"img2"
    assert base64.b64decode(parts[3]["inline_data"]["data"]) == b"img3"

    # Cache keys must differ across providers, notes, and extra angles, and mock renders must never be cached.
    k_cutout = engine._cache_key([b"a"], "ring", "white", "catalogue", "standard", notes=None, provider_sig="cutout||")
    k_gemini = engine._cache_key([b"a"], "ring", "white", "catalogue", "standard", notes=None, provider_sig="gemini||")
    k_multi = engine._cache_key([b"a", b"b"], "ring", "white", "catalogue", "standard", notes=None, provider_sig="gemini||")
    assert len({k_cutout, k_gemini, k_multi}) == 3

    monkeypatch.setattr(engine, "CACHE_DIR", tmp_path)
    assert engine._cache_put("mockkey", _png(), "mock", {}) is None
    assert engine._cache_get("mockkey") is None
    engine._cache_put("gemkey", _png(), "gemini", {})
    hit = engine._cache_get("gemkey")
    assert hit is not None and hit[1] == "gemini"


def test_gemini_timeout_is_not_repeated(monkeypatch):
    """A hung call already took minutes and may still be billed."""
    def hang(*a, **k):
        raise httpx.ReadTimeout("slow")

    monkeypatch.setattr(settings, "gemini_api_key", "k")
    monkeypatch.setattr(httpx, "post", hang)
    with pytest.raises(ProviderError) as exc:
        gemini_mod.GeminiProvider().edit(_png(), "p", "1:1")
    assert not exc.value.retryable


def test_gemini_model_and_size_can_be_set_per_instance(monkeypatch):
    seen = {}

    class Reply:
        status_code = 200

        def json(self):
            return {"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(b"ok").decode()}}]}}]}

    monkeypatch.setattr(httpx, "post", lambda url, **k: seen.update(url=url, body=k["json"]) or Reply())
    gemini_mod.GeminiProvider("gemini-nano-banana-3", "2K").edit(_png(), "p", "3:4")
    assert "/gemini-nano-banana-3:generateContent" in seen["url"]
    assert seen["body"]["generationConfig"]["imageConfig"] == {"aspectRatio": "3:4", "imageSize": "2K"}


def test_key_checker_lists_models_without_image_in_the_name():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
    import check_provider

    assert check_provider.is_image_model("gemini-nano-banana-3") and check_provider.is_image_model("gemini-3-pro-image")
    assert not check_provider.is_image_model("gemini-3.5-flash-lite")
