"""The strict match check used by the hybrid pipeline."""
import io
import json

import httpx
import pytest
from PIL import Image, ImageDraw

from app.config import settings
from app.pipeline import qa

ALL_YES = dict(score=9, stone_count="yes", stone_colour="yes", metal_colour="yes", shape="yes", parts="yes",
               clean="yes", issues=[])


def _png(flat: bool = False) -> bytes:
    img = Image.new("RGB", (600, 800), (200, 150, 60))
    if not flat:
        ImageDraw.Draw(img).ellipse((150, 200, 450, 600), fill=(10, 90, 70))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class _Resp:
    def __init__(self, text: str, status: int = 200):
        self.status_code = status
        self._text = text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("bad", request=None, response=None)

    def json(self):
        return {"candidates": [{"content": {"parts": [{"text": self._text}]}}]}


@pytest.fixture(autouse=True)
def _key(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(settings, "qa_min_score", 7)


def _run(monkeypatch, reply, status=200):
    text = reply if isinstance(reply, str) else json.dumps(reply)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _Resp(text, status))
    return qa.verify(_png(), _png())


def test_all_yes_passes(monkeypatch):
    assert _run(monkeypatch, ALL_YES).passed


def test_unsure_stone_count_alone_passes(monkeypatch):
    assert _run(monkeypatch, {**ALL_YES, "stone_count": "unsure"}).passed


@pytest.mark.parametrize("key", ["stone_colour", "metal_colour", "shape", "parts", "clean"])
@pytest.mark.parametrize("answer", ["unsure", "no"])
def test_unsure_or_no_elsewhere_fails_and_is_named(monkeypatch, key, answer):
    result = _run(monkeypatch, {**ALL_YES, key: answer})
    assert not result.passed
    assert any(key.replace("_", " ") in issue for issue in result.issues)


def test_stone_count_no_fails(monkeypatch):
    assert not _run(monkeypatch, {**ALL_YES, "stone_count": "no"}).passed


def test_low_score_fails(monkeypatch):
    assert not _run(monkeypatch, {**ALL_YES, "score": 6}).passed


def test_missing_answer_is_unavailable(monkeypatch):
    reply = {k: v for k, v in ALL_YES.items() if k != "shape"}
    with pytest.raises(qa.CheckUnavailable):
        _run(monkeypatch, reply)


@pytest.mark.parametrize("reply,status", [("sorry, no", 200), ("[1, 2]", 200), ("{}", 503)])
def test_broken_reply_and_http_error_are_unavailable(monkeypatch, reply, status):
    with pytest.raises(qa.CheckUnavailable):
        _run(monkeypatch, reply, status)


def test_blank_output_fails_without_calling_the_model(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("the model must not be called")

    monkeypatch.setattr(httpx, "post", boom)
    result = qa.verify(_png(), _png(flat=True))
    assert result.score == 0 and not result.passed


def test_requested_props_are_allowed(monkeypatch):
    sent = {}

    def post(*a, json=None, **k):
        sent["prompt"] = json["contents"][0]["parts"][0]["text"]
        return _Resp(__import__("json").dumps(ALL_YES))

    monkeypatch.setattr(httpx, "post", post)
    qa.verify(_png(), _png(), scene="on an emerald velvet riser")
    assert "on an emerald velvet riser" in sent["prompt"] and "allowed" in sent["prompt"]


def test_older_check_works_with_a_key_set(monkeypatch):
    """Used by the admin test button and the setup scripts; its prompt used to crash as soon as a key was added."""
    monkeypatch.setattr(settings, "qa_enabled", True)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _Resp('{"score": 9, "same_design": true, "issues": []}'))
    assert qa.inspect(_png(), _png()).score == 9
