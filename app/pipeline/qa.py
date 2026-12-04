"""Fidelity QA gate.

A vision model compares the customer's reference photo with the generated image and scores how faithfully the
jewellery was reproduced. Without a Gemini key the gate is skipped (never blocks delivery).
"""
from __future__ import annotations

import base64
import io
import json
import re
from dataclasses import dataclass, field

import httpx
import numpy as np
from PIL import Image

from ..config import settings

QA_PROMPT = """You are a strict quality inspector for a jewellery photography service.
Image 1 is the customer's reference photo of a real piece of jewellery. Image 2 is an AI-generated professional photo that must show THE SAME piece.

Compare only the jewellery (ignore the background, person, lighting and styling). Check: overall design and shape, number and
arrangement of stones/pearls, stone colours, metal colour/finish, chain or link pattern, motifs, and whether anything was
added, removed or distorted. Also check the image for obvious defects (melted metal, extra fingers, text or watermarks).

Reply with JSON only:
{"score": <integer 0-10, 10 = indistinguishable piece>, "same_design": <true|false>, "issues": [<short strings, max 4>]}"""


@dataclass
class QAResult:
    score: float | None  # None = QA skipped
    passed: bool
    issues: list[str] = field(default_factory=list)
    skipped: bool = False
    note: str = ""

    def as_dict(self) -> dict:
        return {"score": self.score, "passed": self.passed, "issues": self.issues, "skipped": self.skipped, "note": self.note}


def _sanity(output: bytes) -> str | None:
    """Cheap local checks that run even without a vision model."""
    try:
        img = Image.open(io.BytesIO(output)).convert("L")
    except Exception:  # noqa: BLE001
        return "output is not a readable image"
    if min(img.size) < 256:
        return "output is too small"
    # NEAREST keeps real pixel variation (averaging would flatten fine texture and flag it as blank)
    arr = np.asarray(img.resize((128, 128), Image.Resampling.NEAREST), dtype=np.float32)
    if arr.std() < 6:
        return "output is blank or nearly uniform"
    return None


def _jpeg(data: bytes, max_side: int = 1024) -> bytes:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def inspect(reference_jpeg: bytes, output: bytes) -> QAResult:
    problem = _sanity(output)
    if problem:
        return QAResult(score=0, passed=False, issues=[problem])

    if not (settings.qa_enabled and settings.gemini_api_key):
        return QAResult(score=None, passed=True, skipped=True, note="QA gate skipped (no vision key)")

    body = {
        "contents": [
            {
                "parts": [
                    {"text": QA_PROMPT},
                    {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(_jpeg(reference_jpeg)).decode()}},
                    {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(_jpeg(output)).decode()}},
                ]
            }
        ],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_qa_model}:generateContent"
    try:
        resp = httpx.post(url, headers={"x-goog-api-key": settings.gemini_api_key}, json=body, timeout=60)
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        match = re.search(r"\{.*\}", text, re.S)
        data = json.loads(match.group(0) if match else text)
        score = float(data.get("score", 0))
        issues = [str(i)[:140] for i in (data.get("issues") or [])][:4]
        same = bool(data.get("same_design", score >= settings.qa_min_score))
        return QAResult(score=score, passed=same and score >= settings.qa_min_score, issues=issues)
    except Exception as exc:  # noqa: BLE001 - QA must never break delivery
        return QAResult(score=None, passed=True, skipped=True, note=f"QA gate unavailable ({exc.__class__.__name__})")
