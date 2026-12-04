import io

import pytest
from PIL import Image

from app.pipeline import preprocess, qa
from app.prompts import FIDELITY, build_prompt


def test_prompt_contains_fidelity_rules_and_palette():
    p = build_prompt("necklace_set", "bridal", "catalogue", palette_names=["antique gold", "ruby red"], notes="soft smile")
    assert "exact reproduction" in p and FIDELITY.splitlines()[0] in p
    assert "antique gold, ruby red" in p
    assert "Indian bride" in p and "soft smile" in p
    assert "previous attempt was rejected" not in p


def test_retry_prompt_names_issues():
    p = build_prompt("ring", "macro", "square", retry_issues=["stone count differs", "gold looks silver"], attempt=1)
    assert "previous attempt was rejected" in p and "stone count differs" in p


def test_flatlay_and_model_styles_place_differently():
    flat = build_prompt("earrings", "flatlay", "square")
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
