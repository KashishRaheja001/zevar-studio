"""fal.ai: several photos in one request, sizes each model accepts, and the 4K enlarger."""
import base64
import io

import httpx
import pytest
from PIL import Image

from app.config import settings
from app.pipeline.providers import ProviderError, fal

SEEDREAM = "fal-ai/bytedance/seedream/v4.5/edit"
FLUX = "fal-ai/flux-2-pro/edit"


def _jpeg(size=(64, 64)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, (200, 150, 60)).save(buf, "JPEG")
    return buf.getvalue()


class _Resp:
    status_code = 200
    text = ""

    def __init__(self, payload=None, content=b""):
        self._payload, self.content = payload, content

    def json(self):
        return self._payload

    def raise_for_status(self):
        return None


@pytest.mark.parametrize("model", [SEEDREAM, FLUX])
def test_all_photos_are_sent_in_order(model):
    body = fal.build_body(model, [b"front", b"side"], "p", "3:4", seed=5)
    assert [base64.b64decode(u.split(",")[1]) for u in body["image_urls"]] == [b"front", b"side"]
    assert "image_url" not in body and body["seed"] == 5


@pytest.mark.parametrize("ratio", ["1:1", "3:4", "16:9", "9:16"])
def test_size_keeps_the_ratio_and_fits_seedream_limits(ratio):
    size = fal.build_body(SEEDREAM, [b"x"], "p", ratio, seed=None)["image_size"]
    w, h = (int(n) for n in ratio.split(":"))
    assert abs(size["width"] / size["height"] - w / h) < 0.02
    assert 2560 * 1440 <= size["width"] * size["height"] <= 2048 * 2048
    assert size["width"] % 8 == size["height"] % 8 == 0


def test_kontext_keeps_its_single_photo_request():
    body = fal.build_body("fal-ai/flux-pro/kontext", [b"a", b"b"], "p", "1:1", seed=None)
    assert "image_url" in body and "image_urls" not in body and body["aspect_ratio"] == "1:1"


def test_provider_uses_the_model_it_was_made_for(monkeypatch):
    calls = []
    monkeypatch.setattr(settings, "fal_key", "k")
    monkeypatch.setattr(httpx, "post", lambda url, **k: calls.append((url, k["json"])) or _Resp({"images": [{"url": "https://x/1"}]}))
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Resp(content=b"picture"))
    assert fal.FalProvider(SEEDREAM).edit(b"front", "p", "1:1", extra_images=[b"side"]) == b"picture"
    assert calls[0][0].endswith(SEEDREAM) and len(calls[0][1]["image_urls"]) == 2


def test_timeout_is_not_repeated(monkeypatch):
    def hang(*a, **k):
        raise httpx.ReadTimeout("slow")

    monkeypatch.setattr(httpx, "post", hang)
    with pytest.raises(ProviderError) as exc:
        fal.FalProvider(SEEDREAM).edit(b"x", "p", "1:1")
    assert not exc.value.retryable


def test_upscale_reaches_4k_on_the_long_side(monkeypatch):
    sent = {}
    monkeypatch.setattr(httpx, "post", lambda url, **k: sent.update(url=url, **k["json"]) or _Resp({"image": {"url": "https://x/1"}}))
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _Resp(content=b"big"))
    assert fal.upscale(_jpeg((768, 1024))) == b"big"
    assert sent["url"].endswith("seedvr/upscale/image") and sent["upscale_mode"] == "factor" and sent["upscale_factor"] == 4


def test_upscale_leaves_a_4k_picture_alone(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: pytest.fail("must not pay for nothing"))
    data = _jpeg((3072, 4096))
    assert fal.upscale(data) == data


GPT = "openai/gpt-image-2/edit"
FLUX3 = "blackforestlabs/flux-3/edit-image"


@pytest.mark.parametrize("model", ["fal-ai/nano-banana-pro/edit", FLUX3])
def test_models_that_take_a_named_ratio(model):
    body = fal.build_body(model, [b"a", b"b"], "p", "3:4", seed=None)
    assert len(body["image_urls"]) == 2 and body["aspect_ratio"] == "3:4" and body["resolution"] in ("2K", "2k")
    assert "image_size" not in body


def test_gpt_image_asks_for_high_quality_at_an_exact_size():
    body = fal.build_body(GPT, [b"a"], "p", "3:4", seed=7)
    assert body["quality"] == "high" and body["image_size"]["width"] % 16 == body["image_size"]["height"] % 16 == 0
    assert "seed" not in body  # not one of its inputs


@pytest.mark.parametrize("model", ["fal-ai/qwen-image-edit-2511", "fal-ai/bytedance/seedream/v5/lite/edit"])
def test_qwen_and_seedream_lite_take_all_photos_and_a_size(model):
    body = fal.build_body(model, [b"a", b"b"], "p", "3:4", seed=None)
    assert len(body["image_urls"]) == 2 and set(body["image_size"]) == {"width", "height"}
