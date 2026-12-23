"""Approved photo backgrounds replace the drawn ones when they are present."""
import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from app.config import settings
from app.pipeline import engine, scenes

RED, BLUE = (180, 30, 30), (30, 40, 170)


@pytest.fixture()
def folder(monkeypatch, tmp_path) -> Path:
    monkeypatch.setattr(settings, "backgrounds_dir", tmp_path / "backgrounds")
    return tmp_path / "backgrounds"


def _add(folder: Path, style: str, name: str, colour, size=(600, 800)) -> None:
    (folder / style).mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, colour).save(folder / style / name, quality=95)


def _piece():
    rgb = np.full((400, 400, 3), (196, 150, 40), np.uint8)
    alpha = np.zeros((400, 400), np.float32)
    alpha[150:250, 150:250] = 1.0
    return rgb, alpha


def _corner(out: np.ndarray) -> np.ndarray:
    return out[:20, :20].reshape(-1, 3).mean(axis=0)


def _close(a, b) -> bool:
    return bool(np.abs(np.asarray(a, float) - np.asarray(b, float)).max() < 6)


def test_an_approved_photo_is_used_as_the_backdrop(folder):
    _add(folder, "studio", "a.jpg", RED)
    assert _close(_corner(scenes.compose(*_piece(), "studio", 3, 4)), RED)


def test_the_photo_with_the_closest_shape_is_chosen(folder):
    _add(folder, "macro", "a-tall.jpg", RED, (600, 800))
    _add(folder, "macro", "b-wide.jpg", BLUE, (1600, 900))
    assert _close(_corner(scenes.compose(*_piece(), "macro", 3, 4)), RED)
    assert _close(_corner(scenes.compose(*_piece(), "macro", 16, 9)), BLUE)


def test_marketplace_white_stays_pure_white(folder):
    _add(folder, "white", "a.jpg", RED)
    assert (scenes.compose(*_piece(), "white", 3, 4)[:8, :8] == 255).all()


def test_an_unreadable_photo_falls_back_to_the_drawn_backdrop(folder):
    drawn = scenes.compose(*_piece(), "studio", 3, 4)
    (folder / "studio").mkdir(parents=True)
    (folder / "studio" / "broken.jpg").write_bytes(b"not a picture")
    assert np.array_equal(scenes.compose(*_piece(), "studio", 3, 4), drawn)


def test_a_new_background_is_not_hidden_by_the_render_cache(folder, monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "provider", "cutout")
    monkeypatch.setattr(settings, "provider_fallback", [])
    monkeypatch.setattr(settings, "cutout_allow_fallback", True)
    monkeypatch.setattr(settings, "cutout_model_path", tmp_path / "no-model.onnx")
    img = Image.new("RGB", (900, 1100), (236, 238, 242))
    d = ImageDraw.Draw(img)
    d.ellipse((220, 330, 680, 790), outline=(196, 150, 40), width=70)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)

    def make(name: str) -> np.ndarray:
        result = engine.generate(buf.getvalue(), jewellery_type="ring", style="flatlay", output_format="catalogue",
                                 quality="standard", notes="cache check", out_dir=tmp_path, base_name=name)
        return np.asarray(Image.open(result.original_path).convert("RGB"))

    assert not _close(_corner(make("before")), BLUE)
    _add(folder, "flatlay", "a.jpg", BLUE)
    assert _close(_corner(make("after")), BLUE)
