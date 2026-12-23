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
from app.pipeline import qa  # noqa: E402
from app.pipeline.providers import ProviderError  # noqa: E402


def _jpeg(shift: int = 0) -> bytes:
    img = Image.new("RGB", (900, 1200), (20, 60, 50))
    ImageDraw.Draw(img).ellipse((300, 400 + shift, 600, 700 + shift), fill=(200, 160, 60))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


class _Fake:
    """Stands in for one AI model; remembers what it was given."""

    def __init__(self):
        self.calls = []
        self.fail = 0

    def render(self, image_jpeg, prompt, ratio, *, extra_images=None, **k):
        self.calls.append((image_jpeg, extra_images or [], prompt, ratio))
        if self.fail:
            self.fail -= 1
            raise ProviderError("busy", retryable=True)
        return _jpeg()


@pytest.fixture()
def fake_ai(monkeypatch):
    fakes: dict[str, _Fake] = {}
    monkeypatch.setattr(settings, "gemini_api_key", "k")
    monkeypatch.setattr(settings, "fal_key", "")
    monkeypatch.setattr(compare_models, "renderer_for", lambda spec: fakes.setdefault(spec, _Fake()))
    monkeypatch.setattr(compare_models, "RETRY_WAIT", 0)
    monkeypatch.setattr(qa, "verify", lambda *a, **k: qa.QAResult(score=9, passed=True))
    return fakes


def _piece(root: Path, name: str, *files: str) -> Path:
    folder = root / name
    folder.mkdir(parents=True)
    for i, file in enumerate(files):
        (folder / file).write_bytes(_jpeg(shift=i * 40))
    return folder


def _rows(out: Path) -> list[dict]:
    return list(csv.DictReader((out / "results.csv").open(encoding="utf-8")))


def test_type_from_name():
    assert compare_models.jewellery_type_for("necklace_set_2.jpg") == "necklace_set"
    assert compare_models.jewellery_type_for("necklace_1.jpg") == "necklace"
    assert compare_models.jewellery_type_for("ring.png") == "ring"
    assert compare_models.jewellery_type_for("IMG_1234.jpg") is None


def test_score_labels():
    rows = [dict(verdict="changed", check="True"), dict(verdict="same", check="False"),
            dict(verdict="same", check="True"), dict(verdict="", check="True")]
    assert compare_models.score_labels(rows) == (1, 0.5)


def test_bad_files_are_skipped_and_the_run_continues(client, tmp_path, fake_ai, capsys):
    photos = tmp_path / "samples"
    photos.mkdir()
    (photos / "ring_1.jpg").write_bytes(b"not an image")
    (photos / "ring_2.jpg").write_bytes(_jpeg())
    (photos / "IMG_3.jpg").write_bytes(_jpeg())
    out = tmp_path / "out"
    code = compare_models.main([str(photos), "--models", "gemini-x", "--styles", "white", "--price", "gemini-x=0.04",
                                "--out", str(out)])
    assert code == 0
    printed = capsys.readouterr().out
    assert "skipped ring_1" in printed and "skipped IMG_3" in printed
    assert [(r["piece"], r["photos"], r["model"], r["style"], r["check"], r["price_usd"], r["verdict"]) for r in _rows(out)] == [
        ("ring_2", "1", "gemini-x", "white", "True", "0.04", "")]


def test_a_folder_is_one_piece_and_the_target_is_never_sent(client, tmp_path, fake_ai):
    folder = _piece(tmp_path / "samples", "necklace_set_1", "1.jpg", "2.jpg", "gehna.jpg")
    target = (folder / "gehna.jpg").read_bytes()
    out = tmp_path / "out"
    assert compare_models.main([str(tmp_path / "samples"), "--models", "gemini-x", "--styles", "bridal", "--out", str(out)]) == 0
    main_photo, extras, prompt, ratio = fake_ai["gemini-x"].calls[0]
    assert len(extras) == 1 and target not in (main_photo, *extras)
    assert "2 photos of the SAME piece" in prompt and ratio == "3:4"
    assert _rows(out)[0]["photos"] == "2"
    assert "Your target" in (out / "index.html").read_text(encoding="utf-8")


def test_only_the_first_three_photos_are_used(client, tmp_path, fake_ai, capsys):
    _piece(tmp_path / "s", "ring_1", "1.jpg", "2.jpg", "3.jpg", "4.jpg")
    compare_models.main([str(tmp_path / "s"), "--models", "gemini-x", "--styles", "white", "--out", str(tmp_path / "o")])
    assert len(fake_ai["gemini-x"].calls[0][1]) == 2 and "4.jpg" in capsys.readouterr().out


def test_dry_run_and_spending_limit_make_no_calls(client, tmp_path, fake_ai, capsys):
    _piece(tmp_path / "s", "ring_1", "1.jpg", "2.jpg")
    base = [str(tmp_path / "s"), "--models", "gemini-3-pro-image", "--styles", "white", "bridal", "--out", str(tmp_path / "o")]
    assert compare_models.main([*base, "--dry-run"]) == 0
    assert "$0.27" in capsys.readouterr().out
    assert compare_models.main([*base, "--max-usd", "0.1"]) == 1
    assert "--max-usd" in capsys.readouterr().out
    assert not fake_ai and not (tmp_path / "o").exists()


def test_models_without_a_key_are_left_out(client, tmp_path, fake_ai, capsys):
    _piece(tmp_path / "s", "ring_1", "1.jpg")
    assert compare_models.main([str(tmp_path / "s"), "--styles", "white", "--out", str(tmp_path / "o")]) == 0
    assert "FAL_KEY" in capsys.readouterr().out
    assert {r["model"] for r in _rows(tmp_path / "o")} == {"gemini-nano-banana-3@2K", "gemini-3-pro-image@2K"}


def test_4k_is_made_only_for_pictures_that_passed(client, tmp_path, fake_ai, monkeypatch):
    monkeypatch.setattr(settings, "fal_key", "k")
    enlarged = []
    monkeypatch.setattr(compare_models.fal, "upscale", lambda data: enlarged.append(data) or _jpeg())
    monkeypatch.setattr(qa, "verify", lambda *a, scene, **k: qa.QAResult(score=9 if "bride" in scene else 3, passed="bride" in scene))
    _piece(tmp_path / "s", "ring_1", "1.jpg", "2.jpg")
    compare_models.main([str(tmp_path / "s"), "--models", "gemini-x", "--styles", "white", "bridal", "--out", str(tmp_path / "o")])
    assert len(enlarged) == 1
    assert {r["style"]: r["check_4k"] for r in _rows(tmp_path / "o")} == {"white": "", "bridal": "True"}


def test_a_busy_service_is_tried_once_more_and_other_models_go_on(client, tmp_path, fake_ai, capsys):
    fake_ai["gemini-busy"], fake_ai["gemini-down"] = _Fake(), _Fake()
    fake_ai["gemini-busy"].fail, fake_ai["gemini-down"].fail = 1, 9
    _piece(tmp_path / "s", "ring_1", "1.jpg")
    compare_models.main([str(tmp_path / "s"), "--models", "gemini-down", "gemini-busy", "--styles", "white", "--out", str(tmp_path / "o")])
    assert [r["model"] for r in _rows(tmp_path / "o")] == ["gemini-busy"]
    assert len(fake_ai["gemini-down"].calls) == 2 and "gemini-down" in capsys.readouterr().out


def test_flux_price_counts_the_photos():
    assert compare_models.price_of("fal-ai/flux-2-pro/edit", 2, {}) == pytest.approx(0.105)
    assert compare_models.price_of("gemini-nano-banana-3@4K", 2, {}) == 0.113
    assert compare_models.price_of("something-new", 2, {}) is None


def test_marked_results_are_not_overwritten(client, tmp_path, fake_ai, capsys):
    out = tmp_path / "out"
    out.mkdir()
    (out / "results.csv").write_text("photo,verdict\nring_1.jpg,same\n", encoding="utf-8")
    (tmp_path / "ring_1.jpg").write_bytes(_jpeg())
    assert compare_models.main([str(tmp_path), "--models", "gemini-x", "--out", str(out)]) == 1
    assert "ring_1.jpg,same" in (out / "results.csv").read_text(encoding="utf-8")


def test_scoring_before_marking_says_so(tmp_path, capsys):
    results = tmp_path / "results.csv"
    results.write_text("model,check,verdict\ngemini-x,True,\n", encoding="utf-8")
    assert compare_models.main(["--score", str(results)]) == 0
    printed = capsys.readouterr().out
    assert "no verdicts yet" in printed and "reliable" not in printed


@pytest.mark.parametrize("spec", ["openai/gpt-image-2/edit", "blackforestlabs/flux-3/edit-image", "fal-ai/qwen-image-edit-2511"])
def test_every_model_with_a_slash_goes_to_fal_with_the_fal_key(spec, monkeypatch, client, tmp_path, capsys):
    assert compare_models.renderer_for(spec).name == "fal"
    monkeypatch.setattr(settings, "gemini_api_key", "k")
    monkeypatch.setattr(settings, "fal_key", "")
    _piece(tmp_path / "s", "ring_1", "1.jpg")
    assert compare_models.main([str(tmp_path / "s"), "--models", spec, "--out", str(tmp_path / "o")]) == 1
    assert "FAL_KEY" in capsys.readouterr().out


def test_all_models_means_every_model_with_a_known_price():
    models = compare_models.chosen_models(["all"])
    assert len(models) == len(compare_models.ALL_MODELS) >= 9 and set(compare_models.DEFAULT_MODELS) <= set(models)
    for spec in models:
        assert compare_models.price_of(compare_models.full_spec(spec), 2, {}), spec
