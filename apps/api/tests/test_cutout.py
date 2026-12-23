"""Cut-out renderer: matte, scenes, provider routing. Uses the model-free fallback, so no model file is needed."""
import io
import tempfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from app.config import settings
from app.pipeline import engine, matte, providers, scenes


def _ring_photo(bg=(236, 238, 242)) -> np.ndarray:
    """A gold ring (band with an open middle) and a red stone on a plain backdrop."""
    img = Image.new("RGB", (900, 1100), bg)
    d = ImageDraw.Draw(img)
    d.ellipse((220, 330, 680, 790), outline=(196, 150, 40), width=70)
    d.ellipse((400, 250, 500, 350), fill=(170, 20, 60))
    return np.asarray(img)


def _jpeg(arr: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="JPEG", quality=92)
    return buf.getvalue()


@pytest.fixture()
def fallback_on(monkeypatch):
    monkeypatch.setattr(settings, "cutout_allow_fallback", True)
    monkeypatch.setattr(settings, "cutout_model_path", Path(tempfile.gettempdir()) / "no-such-model.onnx")


def test_matte_finds_piece_and_keeps_the_opening(fallback_on):
    rgb = _ring_photo()
    clean, alpha, backend = matte.extract(rgb, settings.cutout_model_path, True)
    assert backend == "grabcut"
    assert alpha[290, 450] > 0.9            # the stone
    assert alpha[300 + 280, 450] < 0.2      # the middle of the ring is see-through, not filled in
    assert alpha[20, 20] < 0.05             # corner is background
    assert clean.shape == rgb.shape


def test_matte_refuses_without_model_unless_allowed():
    with pytest.raises(matte.MatteError, match="not set up"):
        matte.extract(_ring_photo(), Path("nope.onnx"), False)


def test_matte_rejects_blank_photo(fallback_on):
    flat = np.full((600, 600, 3), 240, np.uint8)
    with pytest.raises(matte.MatteError):
        matte.extract(flat, None, True)


def test_edge_agreement_flags_cuts_through_smooth_areas():
    rgb = np.full((400, 400, 3), 120, np.uint8)
    rgb[:, :] += np.linspace(0, 40, 400, dtype=np.uint8)[None, :, None]       # smooth gradient, no real edges
    alpha = np.zeros((400, 400), np.float32)
    alpha[100:300, 100:300] = 1.0                                              # an outline that follows nothing
    assert matte.edge_agreement(rgb, alpha) < matte.EDGE_AGREEMENT_MIN
    rgb2 = _ring_photo()
    alpha2 = np.zeros(rgb2.shape[:2], np.float32)
    alpha2[250:850, 200:700] = 1.0
    assert matte.edge_agreement(rgb2, alpha2) <= 1.0


@pytest.mark.parametrize("style", scenes.CUTOUT_STYLES)
@pytest.mark.parametrize("ratio", [(3, 4), (1, 1), (16, 9), (9, 16)])
def test_every_scene_and_ratio(fallback_on, style, ratio):
    clean, alpha, _ = matte.extract(_ring_photo(), None, True)
    out = scenes.compose(clean, alpha, style, *ratio)
    assert out.dtype == np.uint8 and out.shape[2] == 3
    w, h = scenes.canvas_size(*ratio)
    assert out.shape[:2] == (h, w)
    assert out.std() > 5                    # not blank
    if style == "white":
        assert (out[:8, :8] == 255).all()   # marketplace white stays pure white away from the piece


def test_scene_rejects_unknown_look(fallback_on):
    clean, alpha, _ = matte.extract(_ring_photo(), None, True)
    with pytest.raises(ValueError):
        scenes.compose(clean, alpha, "bridal", 3, 4)


def test_provider_declines_person_looks_and_routes(monkeypatch, fallback_on):
    cut = providers._REGISTRY["cutout"]
    assert cut.supports("white") and cut.supports("showroom")
    assert not cut.supports("bridal") and not cut.supports("lifestyle") and not cut.supports("closeup")
    monkeypatch.setattr(settings, "provider", "cutout")
    monkeypatch.setattr(settings, "provider_fallback", [])
    assert providers.supports_style("white") and not providers.supports_style("bridal")
    monkeypatch.setattr(settings, "provider_fallback", ["mock"])
    assert providers.supports_style("bridal")      # a fallback that can do everything covers the gap


def test_end_to_end_generate_with_cutout(monkeypatch, fallback_on, tmp_path):
    monkeypatch.setattr(settings, "provider", "cutout")
    monkeypatch.setattr(settings, "provider_fallback", [])
    res = engine.generate(_jpeg(_ring_photo()), jewellery_type="ring", style="white", output_format="catalogue",
                          quality="premium", notes=None, out_dir=tmp_path, base_name="t")
    assert res.provider == "cutout" and res.attempts == 1
    assert res.qa["skipped"] and res.qa["passed"]
    assert res.full_path.exists() and res.thumb_path.exists() and res.original_path.exists()
    assert abs(res.width / res.height - 3 / 4) < 0.01 and max(res.width, res.height) == 4096


def test_person_look_without_ai_provider_fails_clearly(monkeypatch, fallback_on, tmp_path):
    monkeypatch.setattr(settings, "provider", "cutout")
    monkeypatch.setattr(settings, "provider_fallback", [])
    with pytest.raises(engine.PipelineError, match="needs the AI renderer"):
        engine.generate(_jpeg(_ring_photo()), jewellery_type="ring", style="bridal", output_format="catalogue",
                        quality="standard", notes=None, out_dir=tmp_path, base_name="t")


def test_unusable_photo_gives_a_customer_safe_message(monkeypatch, fallback_on, tmp_path):
    monkeypatch.setattr(settings, "provider", "cutout")
    monkeypatch.setattr(settings, "provider_fallback", [])
    flat = _jpeg(np.full((700, 700, 3), 235, np.uint8))
    with pytest.raises(engine.PipelineError) as exc:
        engine.generate(flat, jewellery_type="ring", style="white", output_format="catalogue",
                        quality="standard", notes=None, out_dir=tmp_path, base_name="t")
    assert "credit has been returned" in str(exc.value)


def test_api_marks_unavailable_looks_and_blocks_them(client, user, monkeypatch, sample_jpeg):
    monkeypatch.setattr(settings, "provider", "cutout")
    monkeypatch.setattr(settings, "provider_fallback", [])
    monkeypatch.setattr(settings, "cutout_allow_fallback", True)
    cfg = client.get("/api/config").json()
    flags = {s["key"]: s["available"] for s in cfg["styles"]}
    assert flags["white"] is True and flags["bridal"] is False
    assert "white" == cfg["styles"][0]["key"]


def test_a_full_size_photo_is_judged_like_a_small_one():
    """The outline check counts pixels: a cut a few pixels wide of the edge on a 12 megapixel photo is still a good cut."""
    photo = Image.new("RGB", (3000, 4000), (236, 238, 242))
    ImageDraw.Draw(photo).ellipse((900, 1400, 2100, 2600), fill=(120, 90, 30))
    mask = Image.new("L", (3000, 4000), 0)
    ImageDraw.Draw(mask).ellipse((895, 1395, 2105, 2605), fill=255)     # 5 px outside: under 3 px at 2048
    alpha = np.asarray(mask, np.float32) / 255.0
    assert matte.edge_agreement(np.asarray(photo), alpha) >= 0.95
