"""Hybrid routing: AI first, checked, with the exact-pixel cut-out as option and fallback."""
import pytest

from app.config import settings
from app.pipeline import engine, providers, qa, scenes
from app.pipeline.providers import ProviderError

GOOD = dict(score=9, passed=True)
BAD = dict(score=6, passed=False, issues=["shape does not match"])


class _AI:
    name = "gemini"
    deterministic = False
    checks_itself = False
    uses_roi_crop = True

    def __init__(self, error: bool = False):
        self.prompts: list[str] = []
        self.error = error

    def available(self):
        return True

    def supports(self, _style):
        return True

    def render(self, image_jpeg, prompt, *a, **k):
        self.prompts.append(prompt)
        if self.error:
            raise ProviderError("down")
        return image_jpeg


class _Cut:
    name = "cutout"
    deterministic = True
    checks_itself = True
    uses_roi_crop = False

    def __init__(self):
        self.renders = 0

    def available(self):
        return True

    def supports(self, style):
        return style in scenes.CUTOUT_STYLES

    def render(self, image_jpeg, *a, **k):
        self.renders += 1
        return image_jpeg


@pytest.fixture()
def hybrid(client, monkeypatch, tmp_path):
    """AI and cut-out fakes; `verdicts` are consumed one per check, the last one repeating."""
    ai, cut, checks = _AI(), _Cut(), []
    verdicts: list = [GOOD]
    cache = tmp_path / "cache"
    cache.mkdir()

    def verify(*a, **k):
        verdict = verdicts.pop(0) if len(verdicts) > 1 else verdicts[0]
        checks.append(verdict)
        if verdict is None:
            raise qa.CheckUnavailable("off")
        return qa.QAResult(**verdict)

    monkeypatch.setitem(providers._REGISTRY, "gemini", ai)
    monkeypatch.setitem(providers._REGISTRY, "cutout", cut)
    monkeypatch.setattr(settings, "gemini_api_key", "k")
    monkeypatch.setattr(settings, "qa_enabled", True)
    monkeypatch.setattr(settings, "provider", "mock")
    monkeypatch.setattr(settings, "provider_fallback", [])
    monkeypatch.setattr(settings, "max_attempts", 2)
    monkeypatch.setattr(engine, "CACHE_DIR", cache)
    monkeypatch.setattr(engine.time, "sleep", lambda s: None)
    monkeypatch.setattr(qa, "verify", verify)
    return type("H", (), dict(ai=ai, cut=cut, checks=checks, verdicts=verdicts, cache=cache))


def _go(data, tmp_path, *, style="white", quality="standard", exact_piece=False):
    return engine.generate(data, jewellery_type="ring", style=style, output_format="square", quality=quality,
                           notes=None, out_dir=tmp_path / "out", base_name="t", exact_piece=exact_piece)


def test_pass_first_time(hybrid, sample_jpeg, tmp_path):
    res = _go(sample_jpeg, tmp_path)
    assert (len(hybrid.ai.prompts), hybrid.cut.renders, res.exact_fallback, res.provider) == (1, 0, False, "gemini")


def test_fail_then_pass(hybrid, sample_jpeg, tmp_path):
    hybrid.verdicts[:] = [BAD, GOOD]
    res = _go(sample_jpeg, tmp_path)
    assert len(hybrid.ai.prompts) == 2 and res.provider == "gemini" and res.attempts == 2
    assert "shape does not match" in hybrid.ai.prompts[1]


def test_two_fails_use_cutout_and_nothing_is_cached(hybrid, sample_jpeg, tmp_path):
    hybrid.verdicts[:] = [BAD]
    res = _go(sample_jpeg, tmp_path)
    assert (len(hybrid.ai.prompts), hybrid.cut.renders, res.exact_fallback, res.provider) == (2, 1, True, "cutout")
    assert not list(hybrid.cache.iterdir())


def test_model_look_fails_with_refund_message(hybrid, sample_jpeg, tmp_path):
    hybrid.verdicts[:] = [BAD]
    with pytest.raises(engine.PipelineError, match="no credit was charged"):
        _go(sample_jpeg, tmp_path, style="bridal")


def test_check_unavailable_retries_the_check_but_does_not_pay_for_more_renders(hybrid, sample_jpeg, tmp_path):
    hybrid.verdicts[:] = [None]
    res = _go(sample_jpeg, tmp_path)
    assert len(hybrid.ai.prompts) == 1 and len(hybrid.checks) == 2 and res.exact_fallback
    assert "check" in res.qa["fallback_reason"]
    assert providers.status()["health"]["match_check"]["failed"] >= 1  # visible to the admin


def test_ai_service_down_uses_cutout_after_one_round(hybrid, sample_jpeg, tmp_path):
    hybrid.ai.error = True
    res = _go(sample_jpeg, tmp_path)
    assert res.exact_fallback and len(hybrid.ai.prompts) == 1
    assert "service" in res.qa["fallback_reason"]


def test_fallback_reason_names_what_did_not_match(hybrid, sample_jpeg, tmp_path):
    hybrid.verdicts[:] = [BAD]
    assert "shape does not match" in _go(sample_jpeg, tmp_path).qa["fallback_reason"]


def test_paying_again_makes_a_new_picture(hybrid, sample_jpeg, tmp_path):
    """Regenerate is charged, so it must never hand back the same stored picture."""
    _go(sample_jpeg, tmp_path)
    _go(sample_jpeg, tmp_path)
    assert len(hybrid.ai.prompts) == 2


def test_the_check_is_told_which_look_was_asked_for(hybrid, sample_jpeg, tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(qa, "verify", lambda *a, **k: seen.update(k) or qa.QAResult(**GOOD))
    _go(sample_jpeg, tmp_path, style="showroom")
    assert "velvet riser" in seen["scene"]


def test_ai_service_down_on_model_look_says_so(hybrid, sample_jpeg, tmp_path):
    hybrid.ai.error = True
    with pytest.raises(engine.PipelineError, match="image service"):
        _go(sample_jpeg, tmp_path, style="bridal")


def test_premium_is_at_most_four_renders(hybrid, sample_jpeg, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "max_attempts", 5)
    hybrid.verdicts[:] = [BAD]
    _go(sample_jpeg, tmp_path, quality="premium")
    assert len(hybrid.ai.prompts) == 4


def test_exact_piece_skips_ai(hybrid, sample_jpeg, tmp_path):
    res = _go(sample_jpeg, tmp_path, exact_piece=True)
    assert (len(hybrid.ai.prompts), hybrid.cut.renders, res.exact_fallback) == (0, 1, False)


def test_exact_piece_does_not_reuse_the_ai_picture(hybrid, sample_jpeg, tmp_path):
    _go(sample_jpeg, tmp_path)
    assert _go(sample_jpeg, tmp_path, exact_piece=True).provider == "cutout"


def test_all_looks_are_offered_when_hybrid(hybrid):
    assert providers.supports_style("bridal")


def test_no_key_behaves_as_before(hybrid, sample_jpeg, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "")
    res = _go(sample_jpeg, tmp_path)
    assert res.provider == "mock" and not hybrid.ai.prompts


def test_admin_status_reports_hybrid_not_demo_mode(hybrid):
    warning = providers.status()["warning"]
    assert warning is None and providers.status()["hybrid"] is True


def test_admin_status_says_when_the_cutout_is_missing(hybrid, monkeypatch):
    monkeypatch.setattr(hybrid.cut, "available", lambda: False, raising=False)
    assert "get_cutout_model.py" in providers.status()["warning"]


def test_provider_test_uses_the_ai_in_hybrid(hybrid, sample_jpeg):
    data, name = engine.render_test(sample_jpeg, "prompt", "1:1", "studio", "necklace")
    assert name == "gemini" and hybrid.ai.prompts == ["prompt"]
