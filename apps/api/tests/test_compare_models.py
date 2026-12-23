"""scripts/compare_models.py: the side-by-side page used to pick the image model."""
import csv
import io
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import compare_models  # noqa: E402

from app.config import settings  # noqa: E402
from app.pipeline import providers, qa  # noqa: E402


def _jpeg() -> bytes:
    img = Image.new("RGB", (900, 1200), (20, 60, 50))
    ImageDraw.Draw(img).ellipse((300, 400, 600, 700), fill=(200, 160, 60))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


class _Fake:
    name = "gemini"

    def available(self):
        return True

    def render(self, image_jpeg, *a, **k):
        return image_jpeg


@pytest.fixture()
def fake_ai(monkeypatch):
    monkeypatch.setitem(providers._REGISTRY, "gemini", _Fake())
    monkeypatch.setattr(qa, "verify", lambda *a, **k: qa.QAResult(score=9, passed=True))


def test_type_from_name():
    assert compare_models.jewellery_type_for("necklace_set_2.jpg") == "necklace_set"
    assert compare_models.jewellery_type_for("necklace_1.jpg") == "necklace"
    assert compare_models.jewellery_type_for("ring.png") == "ring"
    assert compare_models.jewellery_type_for("IMG_1234.jpg") is None


def test_score_labels():
    rows = [dict(verdict="changed", check_passed="True"), dict(verdict="same", check_passed="False"),
            dict(verdict="same", check_passed="True"), dict(verdict="", check_passed="True")]
    assert compare_models.score_labels(rows) == (1, 0.5)


def test_bad_files_are_skipped_and_the_run_continues(client, tmp_path, fake_ai, capsys):
    photos = tmp_path / "samples"
    photos.mkdir()
    (photos / "ring_1.jpg").write_bytes(b"not an image")
    (photos / "ring_2.jpg").write_bytes(_jpeg())
    (photos / "IMG_3.jpg").write_bytes(_jpeg())
    out = tmp_path / "out"
    before = settings.gemini_image_model

    code = compare_models.main([str(photos), "--models", "model-a", "--styles", "white",
                                "--price", "model-a=0.04", "--out", str(out)])

    assert code == 0
    printed = capsys.readouterr().out
    assert "skipped ring_1.jpg" in printed and "skipped IMG_3.jpg" in printed
    rows = list(csv.DictReader((out / "results.csv").open(encoding="utf-8")))
    assert [(r["photo"], r["model"], r["style"], r["check_passed"], r["price_usd"], r["verdict"]) for r in rows] == [
        ("ring_2.jpg", "model-a", "white", "True", "0.04", "")]
    assert (out / "index.html").read_text(encoding="utf-8").count("<img") == 2
    assert settings.gemini_image_model == before


def test_marked_results_are_not_overwritten(client, tmp_path, fake_ai, capsys):
    out = tmp_path / "out"
    out.mkdir()
    (out / "results.csv").write_text("photo,verdict\nring_1.jpg,same\n", encoding="utf-8")
    (tmp_path / "ring_1.jpg").write_bytes(_jpeg())
    assert compare_models.main([str(tmp_path), "--models", "m", "--out", str(out)]) == 1
    assert "ring_1.jpg,same" in (out / "results.csv").read_text(encoding="utf-8")
