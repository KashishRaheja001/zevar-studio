"""Premium is drawn and delivered in 4K, standard in 2K, on models that can draw at a chosen size."""
import base64

import httpx
import pytest

from app.catalog import QUALITY
from app.config import Settings, settings
from app.pipeline import engine
from app.pipeline.providers.gemini import GeminiProvider


@pytest.fixture()
def sent(monkeypatch):
    """Capture what would go to Google."""
    bodies: list[dict] = []

    def post(url, **kwargs):
        bodies.append(kwargs["json"])
        part = {"inlineData": {"data": base64.b64encode(b"picture").decode()}}
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [part]}}]})

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(settings, "gemini_image_size", "")
    monkeypatch.setattr(settings, "gemini_image_model", "gemini-nano-banana-3")
    return bodies


def _size(body):
    return body["generationConfig"]["imageConfig"].get("imageSize")


def test_the_tiers_ask_for_2k_and_4k_and_premium_is_delivered_at_4096():
    assert (QUALITY["standard"]["image_size"], QUALITY["standard"]["long_side"]) == ("2K", 2048)
    assert (QUALITY["premium"]["image_size"], QUALITY["premium"]["long_side"]) == ("4K", 4096)


def test_the_size_asked_for_reaches_google(sent):
    GeminiProvider().render(b"jpg", "p", "3:4", style="white", jewellery_type="ring", image_size="4K")
    assert _size(sent[0]) == "4K"


def test_the_owner_setting_wins_over_the_tier(sent, monkeypatch):
    monkeypatch.setattr(settings, "gemini_image_size", "1K")
    GeminiProvider().render(b"jpg", "p", "3:4", style="white", jewellery_type="ring", image_size="4K")
    assert _size(sent[0]) == "1K"


def test_the_old_model_is_never_sent_a_size(sent, monkeypatch):
    monkeypatch.setattr(settings, "gemini_image_model", "gemini-2.5-flash-image")  # it has no size option
    GeminiProvider().render(b"jpg", "p", "3:4", style="white", jewellery_type="ring", image_size="4K")
    assert _size(sent[0]) is None


def test_the_engine_passes_the_tier_size_only_to_providers_that_take_one():
    seen: dict[str, dict] = {}

    class Fake:
        def __init__(self, name, takes):
            self.name, self.takes_image_size, self.uses_roi_crop = name, takes, False

        def supports(self, _style):
            return True

        def render(self, image_jpeg, *a, **kwargs):
            seen[self.name] = kwargs
            return image_jpeg

    for name, takes in (("sized", True), ("plain", False)):
        engine._render_once("p", b"jpg", "3:4", "white", "ring", chain=[Fake(name, takes)], image_size="4K")
    assert seen["sized"]["image_size"] == "4K"
    assert "image_size" not in seen["plain"]


def test_the_default_model_is_not_the_one_being_shut_down(monkeypatch):
    monkeypatch.delenv("GEMINI_IMAGE_MODEL", raising=False)
    assert Settings().gemini_image_model == "gemini-nano-banana-3"
