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

import cv2
import httpx
import numpy as np
from PIL import Image

from ..config import settings

QA_PROMPT = """You are a strict quality inspector for a jewellery photography service.
The first {ref_count} image(s) are the customer's reference photo(s) of a real piece of jewellery{multi_note}. The LAST image is an AI-generated professional photo that must show THE SAME piece.

Compare only the jewellery (ignore the background, person, lighting and styling). Check: overall design and shape, number and
arrangement of stones/pearls, stone colours, metal colour/finish, chain or link pattern, motifs, and whether anything was
added, removed or distorted. Also check the generated image for leftover display stands, velvet pads, price tags, stray hands,
melted metal, extra fingers, text or watermarks.

Reply with JSON only:
{{"score": <integer 0-10, 10 = indistinguishable piece>, "same_design": <true|false>, "issues": [<short strings, max 4>]}}"""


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


# ---------------------------------------------------------------- free local QA (no vision key needed)

def _to_gray_arr(data: bytes, size: tuple[int, int] = (256, 256)) -> np.ndarray:
    img = Image.open(io.BytesIO(data)).convert("L").resize(size, Image.Resampling.LANCZOS)
    return np.asarray(img, dtype=np.float32)


def _hist_match(reference_jpeg: bytes, output: bytes) -> float:
    """Colour-distribution similarity between reference and output (0..1, higher = closer)."""
    try:
        ref = Image.open(io.BytesIO(reference_jpeg)).convert("RGB").resize((128, 128), Image.Resampling.LANCZOS)
        out = Image.open(io.BytesIO(output)).convert("RGB").resize((128, 128), Image.Resampling.LANCZOS)
    except Exception:
        return 0.0
    ra = np.asarray(ref, dtype=np.float32)
    oa = np.asarray(out, dtype=np.float32)
    score = 0.0
    for ch in range(3):
        rh, _ = np.histogram(ra[..., ch], bins=32, range=(0, 256), density=True)
        oh, _ = np.histogram(oa[..., ch], bins=32, range=(0, 256), density=True)
        overlap = np.minimum(rh, oh).sum()
        score += overlap / 3.0
    return float(score)


def _ssim_score(reference_jpeg: bytes, output: bytes) -> float:
    """Structural similarity on grayscale (0..1, higher = closer structure)."""
    try:
        ra = _to_gray_arr(reference_jpeg)
        oa = _to_gray_arr(output)
    except Exception:
        return 0.0
    mu_r = ra.mean(); mu_o = oa.mean()
    var_r = ra.var(); var_o = oa.var()
    cov = ((ra - mu_r) * (oa - mu_o)).mean()
    c1 = (0.01 * 255) ** 2
    c2 = (0.03 * 255) ** 2
    return float(((2 * mu_r * mu_o + c1) * (2 * cov + c2)) / ((mu_r ** 2 + mu_o ** 2 + c1) * (var_r + var_o + c2)))


def _piece_present(output: bytes) -> tuple[bool, str | None]:
    """Check the output actually contains a jewellery-sized foreground object (not just a blank scene)."""
    try:
        gray = _to_gray_arr(output)
    except Exception:
        return False, "output is not a readable image"
    # Otsu threshold to find foreground
    _, th = cv2.threshold(gray.astype(np.uint8), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    fg_ratio = float((th > 0).mean())
    if fg_ratio < 0.03:
        return False, "output appears to be mostly empty background"
    if fg_ratio > 0.97:
        return False, "output appears to be almost fully covered (no clear piece boundary)"
    return True, None


def free_qa(reference_jpeg: bytes, output: bytes) -> QAResult:
    """No-API QA: histogram match, SSIM, and piece-presence checks. Returns a score 0..10."""
    problem = _sanity(output)
    if problem:
        return QAResult(score=0, passed=False, issues=[problem])
    present, note = _piece_present(output)
    if not present:
        return QAResult(score=0, passed=False, issues=[note or "no clear piece in output"])
    hist = _hist_match(reference_jpeg, output)
    ssim = _ssim_score(reference_jpeg, output)
    # Combine: weight structural similarity more than colour match
    score = (ssim * 0.6 + hist * 0.4) * 10
    issues: list[str] = []
    if ssim < 0.30:
        issues.append("structure differs from reference photo")
    if hist < 0.40:
        issues.append("colour tones differ from reference photo")
    passed = score >= 5.0 and ssim >= 0.25 and hist >= 0.30
    return QAResult(score=round(score, 1), passed=passed, issues=issues,
                    skipped=False, note=f"free local QA (ssim={ssim:.2f}, hist={hist:.2f})")


def _jpeg(data: bytes, max_side: int = 1024) -> bytes:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def inspect(reference_jpeg: bytes, output: bytes, *, extra_references: list[bytes] | None = None) -> QAResult:
    problem = _sanity(output)
    if problem:
        return QAResult(score=0, passed=False, issues=[problem])

    if not (settings.qa_enabled and settings.gemini_api_key):
        free = free_qa(reference_jpeg, output)
        # Keep the no-key contract: skipped=True, passed=True, but record free-QA diagnostics in the note.
        return QAResult(score=None, passed=True, skipped=True, issues=free.issues,
                        note=f"free local QA (no vision key): {free.note}")

    refs = [reference_jpeg, *(extra_references or [])]
    multi_note = " taken from different angles" if len(refs) > 1 else ""
    parts: list[dict] = [{"text": QA_PROMPT.format(ref_count=len(refs), multi_note=multi_note)}]
    for ref in refs:
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(_jpeg(ref)).decode()}})
    parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(_jpeg(output)).decode()}})

    body = {
        "contents": [{"parts": parts}],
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


# ---------------------------------------------------------------- strict check (hybrid pipeline)

class CheckUnavailable(RuntimeError):
    """The vision model could not give a usable verdict. Callers must not treat this as a pass."""


VERIFY_QUESTIONS = ("stone_count", "stone_colour", "metal_colour", "shape", "parts", "clean")

VERIFY_PROMPT = """You are a strict quality inspector for a jewellery photography service.
The first {ref_count} image(s) are the customer's reference photo(s) of a real piece of jewellery. The LAST image is a generated photo that must show THE SAME piece.
Compare only the jewellery; ignore background, person, lighting and styling.
{scene_note}
Answer each with "yes" (it matches), "no" (it does not) or "unsure":
- stone_count: the number and arrangement of stones and pearls is the same
- stone_colour: stone, pearl and enamel colours are the same
- metal_colour: metal colour and finish are the same
- shape: overall design, proportions, chain or link pattern and motifs are the same
- parts: nothing is missing and nothing was added
- clean: nothing left over from the reference photo (its stand, bust, tag, hand or clutter), and no extra fingers, melted metal, text or watermark

Reply with JSON only:
{{"score": <integer 0-10, 10 = indistinguishable piece>, "stone_count": "", "stone_colour": "", "metal_colour": "", "shape": "", "parts": "", "clean": "", "issues": [<short strings, max 4>]}}"""


def verify(reference_jpeg: bytes, output: bytes, *, extra_references: list[bytes] | None = None,
           scene: str | None = None) -> QAResult:
    """Pass only when every question is answered well. Raises CheckUnavailable when there is no usable answer.

    `scene` is what the photo was asked to look like, so a requested riser or model is not reported as clutter.
    """
    problem = _sanity(output)
    if problem:
        return QAResult(score=0, passed=False, issues=[problem])

    refs = [reference_jpeg, *(extra_references or [])]
    scene_note = (f"The photo was asked to look like this, so any surface, prop or person described here is allowed: {scene}\n"
                  if scene else "")
    parts: list[dict] = [{"text": VERIFY_PROMPT.format(ref_count=len(refs), scene_note=scene_note)}]
    try:
        for image in (*refs, output):
            data = base64.b64encode(_jpeg(image, max_side=2048)).decode()
            parts.append({"inline_data": {"mime_type": "image/jpeg", "data": data}})
        resp = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_qa_model}:generateContent",
            headers={"x-goog-api-key": settings.gemini_api_key},
            json={"contents": [{"parts": parts}],
                  "generationConfig": {"responseMimeType": "application/json", "temperature": 0}},
            timeout=60,
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        match = re.search(r"\{.*\}", text, re.S)
        reply = json.loads(match.group(0) if match else text)
        score = float(reply["score"])
        answers = {q: str(reply[q]).strip().lower() for q in VERIFY_QUESTIONS}
        if any(a not in ("yes", "no", "unsure") for a in answers.values()):
            raise ValueError("unknown answer")
        notes = [str(i)[:140] for i in (reply.get("issues") or [])][:4]
    except Exception as exc:  # noqa: BLE001 - any failure means "not checked"
        raise CheckUnavailable(f"match check unavailable ({exc.__class__.__name__})") from exc

    # Dense stone work can be impossible to count; that alone does not fail.
    failed = [q for q, a in answers.items() if a == "no" or (a == "unsure" and q != "stone_count")]
    issues = [f"{q.replace('_', ' ')} does not match" for q in failed] + notes
    return QAResult(score=score, passed=not failed and score >= settings.qa_min_score, issues=issues[:6])
