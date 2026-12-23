"""Look recipes: scene direction and the viewing-angle rule."""
from app.prompts import build_prompt, default_scene


def test_single_photo_keeps_the_viewing_angle(client):
    assert "same viewing angle" in build_prompt("ring", "white", "square", num_references=1)
    assert "same viewing angle" not in build_prompt("ring", "white", "square", num_references=2)
    assert "three-quarter hero angle" not in default_scene("white")


def test_single_photo_is_not_told_to_re_pose_the_piece(client):
    """`flat` text such as "standing upright" or "coiled loosely" forces a new angle from one photo."""
    prompt = build_prompt("ring", "white", "square", num_references=1)
    assert "standing upright on its band" not in prompt
    assert "standing upright on its band" in build_prompt("ring", "white", "square", num_references=2)


def test_recipes():
    assert "black" in default_scene("macro").lower() and "edge light" in default_scene("macro").lower()
    assert "ivory silk" in default_scene("flatlay").lower()
    assert "reflection" in default_scene("white").lower()
    assert all(w in default_scene("closeup").lower() for w in ("neck", "ear", "hand"))


def test_product_looks_are_not_asked_for_a_portrait(client):
    for jewellery_type in ("necklace_set", "earrings", "maang_tikka", "bangles"):
        prompt = build_prompt(jewellery_type, "white", "square")
        assert not any(w in prompt for w in ("portrait", "profile,", "view of wrist", "forehead"))
        assert "portrait" in build_prompt("necklace_set", "bridal", "square")


def test_close_up_has_one_framing(client):
    for jewellery_type in ("necklace_set", "necklace", "maang_tikka"):
        assert "portrait" not in build_prompt(jewellery_type, "closeup", "square")


def test_worn_piece_may_sit_naturally_on_the_body(client):
    worn = build_prompt("necklace", "bridal", "square", num_references=1)
    assert "same arrangement" not in worn and "sit naturally" in worn and "not visible" in worn
