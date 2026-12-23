import io

import pytest
from PIL import Image

from app.pipeline import preprocess, qa
from app.prompts import FIDELITY, build_prompt


def test_prompt_contains_fidelity_rules_and_notes():
    p = build_prompt("necklace_set", "bridal", "catalogue", notes="soft smile")
    assert "exact reproduction" in p and FIDELITY.splitlines()[0] in p
    assert "Indian bride" in p and "soft smile" in p
    assert "previous attempt was rejected" not in p


def test_prompt_takes_colours_from_the_photo_not_from_measured_words():
    # Measured names were often wrong (blue called "mint green") and overrode the photo.
    p = build_prompt("earrings", "white", "catalogue", num_references=2)
    assert "Copy the colour of every metal and stone exactly as it appears in the reference photos" in p
    assert "Dominant tones" not in p


@pytest.mark.parametrize("jtype,part", [("ring", "hand"), ("earrings", "ear"), ("bangles", "wrist"), ("pendant", "neck"),
                                        ("anklet", "ankle"), ("maang_tikka", "forehead"), ("necklace", "neck")])
def test_model_looks_frame_the_piece_close_with_no_other_jewellery(jtype, part):
    p = build_prompt(jtype, "bridal", "catalogue")
    framing = p.split("FRAMING: ")[1].split("\n")[0]
    assert part in framing and "no jewellery other than the reference piece" in framing
    assert p.index("FRAMING:") > p.index("SCENE:")  # it has to narrow what the scene asked for


def test_piece_only_looks_and_close_up_keep_their_own_framing():
    for style in ("white", "studio", "flatlay", "closeup"):
        assert "FRAMING:" not in build_prompt("ring", style, "catalogue")


def test_retry_prompt_names_issues():
    p = build_prompt("ring", "macro", "square", retry_issues=["stone count differs", "gold looks silver"], attempt=1)
    assert "previous attempt was rejected" in p and "stone count differs" in p


def test_flatlay_and_model_styles_place_differently():
    flat = build_prompt("earrings", "flatlay", "square", num_references=2)  # one photo keeps its own arrangement
    worn = build_prompt("earrings", "lifestyle", "square")
    assert "arranged symmetrically" in flat and "no person" not in flat.split("PLACEMENT:")[1].split("\n")[0]
    assert "worn by the model" in worn


def test_every_type_style_format_combination_builds():
    from app.catalog import FORMATS, JEWELLERY_TYPES, STYLES

    for t in JEWELLERY_TYPES:
        for s in STYLES:
            for f in FORMATS:
                assert len(build_prompt(t["key"], s["key"], f["key"])) > 500


def _jpeg(size, color=(180, 140, 60)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="JPEG")
    return buf.getvalue()


def test_preprocess_resizes_large_images_and_names_colours():
    prepared = preprocess.prepare(_jpeg((3000, 4000), (181, 143, 62)))
    assert max(prepared.width, prepared.height) == 2048
    assert "antique gold" in prepared.palette_names
    assert 0 <= prepared.quality_score <= 100
    assert 0 <= prepared.exposure_score <= 100


def test_preprocess_scores_sharp_reference_above_blurry_one():
    from PIL import ImageDraw, ImageFilter

    img = Image.new("RGB", (900, 1100), (236, 238, 242))
    d = ImageDraw.Draw(img)
    d.ellipse((220, 330, 680, 790), outline=(196, 150, 40), width=70)
    d.ellipse((400, 250, 500, 350), fill=(170, 20, 60))
    sharp = io.BytesIO()
    img.save(sharp, format="JPEG", quality=92)
    blurry = io.BytesIO()
    img.filter(ImageFilter.GaussianBlur(6)).save(blurry, format="JPEG", quality=92)

    best = preprocess.prepare(sharp.getvalue())
    weak = preprocess.prepare(blurry.getvalue())
    assert best.quality_score > weak.quality_score
    assert any("soft" in warning for warning in weak.warnings)


def test_preprocess_rejects_small_and_garbage():
    with pytest.raises(preprocess.InputRejected):
        preprocess.prepare(_jpeg((200, 200)))
    with pytest.raises(preprocess.InputRejected):
        preprocess.prepare(b"nope")


def test_exif_rotation_is_applied():
    img = Image.new("RGB", (800, 500), (200, 100, 50))
    exif = Image.Exif()
    exif[0x0112] = 6  # rotate 90 CW when displayed
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    prepared = preprocess.prepare(buf.getvalue())
    assert (prepared.width, prepared.height) == (500, 800)


def test_qa_skips_without_vision_key_but_rejects_blank_output():
    ref = _jpeg((800, 800))
    noisy = io.BytesIO()
    import numpy as np

    Image.fromarray((np.random.rand(512, 512, 3) * 255).astype("uint8")).save(noisy, format="PNG")
    ok = qa.inspect(ref, noisy.getvalue())
    assert ok.skipped and ok.passed

    blank = io.BytesIO()
    Image.new("RGB", (512, 512), (10, 10, 10)).save(blank, format="PNG")
    bad = qa.inspect(ref, blank.getvalue())
    assert not bad.passed and bad.score == 0


def test_multi_angle_prompt_and_white_snap_and_roi_crop():
    from app.pipeline import postprocess

    p = build_prompt("ring", "white", "catalogue", num_references=2)
    assert "MULTI-ANGLE REFERENCE" in p and "2 photos" in p
    assert "mirror reflection" in p

    # Off-white studio border (248, 248, 248) snaps cleanly to 255 while darker reflection (220, 220, 220) stays intact.
    import numpy as np
    arr = np.full((200, 200, 3), 248, dtype=np.uint8)
    arr[120:160, 70:130] = 220
    out_img = postprocess._snap_pure_white(Image.fromarray(arr))
    out_arr = np.asarray(out_img)
    assert (out_arr[0, 0] == 255).all()
    assert (out_arr[140, 100] == 220).all()

    # Small subject in a wide frame produces a tight ai_jpeg_bytes crop without changing full jpeg_bytes dimensions.
    scene = Image.new("RGB", (1200, 1200), (90, 55, 85))
    from PIL import ImageDraw
    d = ImageDraw.Draw(scene)
    d.ellipse((500, 500, 700, 700), fill=(230, 195, 70))
    buf = io.BytesIO()
    scene.save(buf, format="JPEG", quality=92)
    prep = preprocess.prepare(buf.getvalue())
    assert (prep.width, prep.height) == (1200, 1200)
    assert prep.roi_box is not None
    ai_img = Image.open(io.BytesIO(prep.ai_jpeg_bytes))
    assert max(ai_img.size) < 1200
