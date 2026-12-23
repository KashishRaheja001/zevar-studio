"""Phone-photo detail: the piece must keep its pixels on the way from the upload to the finished picture."""
import io
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image, ImageDraw

from app.config import settings
from app.pipeline import engine, preprocess


def _small_piece_photo(size=(3000, 4000)) -> bytes:
    """A piece that fills a small part of a large phone frame."""
    w, h = size
    img = Image.new("RGB", size, (236, 238, 242))
    d = ImageDraw.Draw(img)
    d.ellipse((w * 0.4, h * 0.42, w * 0.6, h * 0.57), outline=(196, 150, 40), width=w // 50)
    d.ellipse((w * 0.47, h * 0.39, w * 0.53, h * 0.435), fill=(170, 20, 60))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    return buf.getvalue()


def _size(data: bytes) -> tuple[int, int]:
    return Image.open(io.BytesIO(data)).size


def test_ai_crop_is_cut_from_the_full_photo_not_the_shrunk_one():
    prepared = preprocess.prepare(_small_piece_photo())
    x0, _, x1, _ = prepared.roi_box                  # measured on the 2048 px working copy
    width, _height = _size(prepared.ai_jpeg_bytes)
    assert width >= (x1 - x0) * 1.8                  # 4000 px photo -> about twice the pixels on the piece
    assert max(_size(prepared.ai_jpeg_bytes)) <= 2048


def test_stored_photo_and_cutout_input_keep_the_full_resolution():
    prepared = preprocess.prepare(_small_piece_photo())
    assert _size(prepared.source_jpeg_bytes) == (3000, 4000)
    assert _size(prepared.cutout_jpeg_bytes) == (3000, 4000)
    assert max(_size(prepared.jpeg_bytes)) == 2048   # the working copy stays small
    # the job runs on the stored photo, so a second pass must not lose anything
    again = preprocess.prepare(prepared.source_jpeg_bytes)
    assert _size(again.cutout_jpeg_bytes) == (3000, 4000)


def test_small_photos_are_left_at_their_own_size():
    prepared = preprocess.prepare(_small_piece_photo((900, 1200)))
    assert _size(prepared.cutout_jpeg_bytes) == (900, 1200)
    assert _size(prepared.source_jpeg_bytes) == (900, 1200)


def test_cutout_renderer_is_given_the_full_resolution_photo(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "provider", "cutout")
    monkeypatch.setattr(settings, "provider_fallback", [])
    monkeypatch.setattr(settings, "cutout_allow_fallback", True)
    monkeypatch.setattr(settings, "cutout_model_path", Path(tmp_path / "no-model.onnx"))
    seen: list[tuple[int, int]] = []
    from app.pipeline.providers.cutout import CutoutProvider

    real = CutoutProvider.render

    def spy(self, image_jpeg, *args, **kwargs):
        seen.append(_size(image_jpeg))
        return real(self, image_jpeg, *args, **kwargs)

    monkeypatch.setattr(CutoutProvider, "render", spy)
    for exact in (False, True):                      # the normal chain and the "Exact piece" path
        engine.generate(_small_piece_photo(), jewellery_type="ring", style="white", output_format="catalogue",
                        quality="standard", notes=f"exact={exact}", out_dir=tmp_path, base_name=f"t{exact}",
                        exact_piece=exact)
    assert seen == [(3000, 4000), (3000, 4000)]


def _plain_jpeg(size) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, (181, 143, 62)).save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def test_a_50_megapixel_phone_photo_is_accepted_and_shrunk():
    prepared = preprocess.prepare(_plain_jpeg((8160, 6120)))
    assert 4000 <= max(_size(prepared.source_jpeg_bytes)) <= 4096
    assert 4000 <= max(_size(prepared.cutout_jpeg_bytes)) <= 4096


def test_upload_accepts_a_50_megapixel_photo(client, user):
    photo = _plain_jpeg((8160, 6120))
    r = client.post("/api/uploads", headers=user["headers"], files={"file": ("p.jpg", photo, "image/jpeg")})
    assert r.status_code == 200, r.text


def test_a_photo_over_the_limit_is_refused_with_the_real_limit(monkeypatch):
    monkeypatch.setattr(settings, "max_image_pixels", 1_000_000)
    with pytest.raises(preprocess.InputRejected, match="below 1 megapixels"):
        preprocess.prepare(_plain_jpeg((1200, 1000)))


def test_default_upload_size_allows_large_phone_photos():
    assert settings.max_upload_mb >= 30


METALS = {"gold": (196, 150, 40), "silver": (170, 172, 176)}


@pytest.mark.parametrize("metal", METALS)
def test_preparing_a_photo_does_not_change_the_metal_colour(metal):
    img = Image.new("RGB", (1200, 1200), (238, 238, 238))       # neutral paper: nothing to white-balance
    ImageDraw.Draw(img).rectangle((420, 420, 780, 780), fill=METALS[metal])
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95, subsampling=0)
    prepared = preprocess.prepare(buf.getvalue())
    for data in (prepared.jpeg_bytes, prepared.ai_jpeg_bytes, prepared.cutout_jpeg_bytes):
        out = Image.open(io.BytesIO(data)).convert("RGB")
        centre = out.getpixel((out.width // 2, out.height // 2))
        assert max(abs(a - b) for a, b in zip(centre, METALS[metal])) <= 2, (centre, METALS[metal])


@pytest.mark.parametrize("colour", [*METALS.values(), (170, 20, 60), (20, 130, 90)])
def test_the_cutout_scene_does_not_change_the_colour_of_the_piece(colour):
    from app.pipeline import scenes

    rgb = np.full((600, 600, 3), colour, np.uint8)
    alpha = np.zeros((600, 600), np.float32)
    alpha[150:450, 150:450] = 1.0
    piece, a = scenes._fit_piece(rgb, alpha, scenes.SPEC["studio"], 1800, 2400)
    centre = np.round(piece[a.shape[0] // 2, a.shape[1] // 2]).astype(np.uint8)

    def chroma(c) -> np.ndarray:
        return cv2.cvtColor(np.uint8([[c]]), cv2.COLOR_RGB2LAB)[0, 0, 1:].astype(int)

    # A dark photo gets one even brightness lift. Apart from that, the colour (Lab a and b) must be the piece's own.
    spec = scenes.SPEC["studio"]
    lum = float(np.dot((0.299, 0.587, 0.114), colour))
    gain = min(spec["max_gain"], max(1.0, spec["lum"] / lum))
    expected = np.clip(np.asarray(colour, np.float32) * gain, 0, 255).astype(np.uint8)
    assert np.abs(chroma(centre) - chroma(expected)).max() <= 1, (tuple(centre), colour)


def _cutout_setup(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "provider", "cutout")
    monkeypatch.setattr(settings, "provider_fallback", [])
    monkeypatch.setattr(settings, "cutout_allow_fallback", True)
    monkeypatch.setattr(settings, "cutout_model_path", Path(tmp_path / "no-model.onnx"))


@pytest.mark.parametrize("quality,size", [("standard", (1536, 2048)), ("premium", (3072, 4096))])
def test_the_cutout_is_built_at_its_delivery_size(monkeypatch, tmp_path, quality, size):
    _cutout_setup(monkeypatch, tmp_path)
    from app.pipeline.providers.cutout import CutoutProvider

    made: list[tuple[int, int]] = []
    real = CutoutProvider.render

    def spy(self, *args, **kwargs):
        data = real(self, *args, **kwargs)
        made.append(_size(data))
        return data

    monkeypatch.setattr(CutoutProvider, "render", spy)
    for exact in (False, True):
        result = engine.generate(_small_piece_photo((900, 1200)), jewellery_type="ring", style="studio",
                                 output_format="catalogue", quality=quality, notes=f"size {quality} {exact}",
                                 out_dir=tmp_path, base_name=f"s{exact}", exact_piece=exact)
        assert (result.width, result.height) == size
    assert made == [size, size]                        # composed once at full size, not stretched afterwards


@pytest.mark.parametrize("long_side", [2048, 4096])
def test_a_small_piece_keeps_its_share_of_the_frame(long_side):
    """A 400 px piece is enlarged to 580 px of an 1800 px wide 2400 canvas, the same share at any canvas size."""
    from app.pipeline import scenes

    rgb = np.full((900, 900, 3), (196, 150, 40), np.uint8)
    alpha = np.zeros((900, 900), np.float32)
    alpha[250:650, 250:650] = 1.0
    out = scenes.compose(rgb, alpha, "macro", 3, 4, long_side=long_side)
    row = out[round(out.shape[0] * 0.5)].astype(int)
    gold = (row[:, 0] - row[:, 2]) > 90
    assert abs(gold.sum() / out.shape[1] - 580 / 1800) < 0.02
