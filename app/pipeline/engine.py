"""Generation engine: preprocess -> prompt -> N candidates -> QA gate -> (retry) -> postprocess."""
from __future__ import annotations

import logging
import random
import time
import hashlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from ..catalog import FORMAT_BY_KEY, QUALITY
from ..config import settings
from ..prompts import build_prompt
from . import postprocess, preprocess, qa
from . import providers
from .providers import ProviderError, provider_chain

log = logging.getLogger("pipeline")

# A render scoring below this is treated as a failure (job fails and the credit is refunded).
QA_FAIL_FLOOR = 5

# Disk cache for identical renders: same photo + style + format + quality = reuse result.
CACHE_DIR = settings.data_dir / "render_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _cache_key(input_bytes: bytes, jewellery_type: str, style: str, output_format: str, quality: str) -> str:
    h = hashlib.sha256()
    h.update(input_bytes)
    h.update(jewellery_type.encode())
    h.update(style.encode())
    h.update(output_format.encode())
    h.update(quality.encode())
    return h.hexdigest()[:16]


def _cache_get(key: str) -> Path | None:
    path = CACHE_DIR / f"{key}.jpg"
    return path if path.exists() else None


def _cache_put(key: str, data: bytes) -> Path:
    path = CACHE_DIR / f"{key}.jpg"
    path.write_bytes(data)
    return path


class PipelineError(RuntimeError):
    """`message` is safe to show to the customer."""


@dataclass
class Candidate:
    data: bytes
    provider: str
    qa: qa.QAResult


@dataclass
class GenerationResult:
    full_path: Path
    thumb_path: Path
    original_path: Path
    width: int
    height: int
    provider: str
    qa: dict
    attempts: int
    warnings: list[str] = field(default_factory=list)


def _render_once(prompt: str, jpeg: bytes, aspect: str, style: str, jewellery_type: str) -> tuple[bytes, str]:
    """Try each provider that can make this look, in order, with retries on transient errors."""
    last_error = "no image provider is configured"
    for provider in provider_chain():
        if not provider.supports(style):
            continue
        for attempt in range(3):
            try:
                seed = random.randint(1, 2**31 - 1)
                data = provider.render(jpeg, prompt, aspect, style=style, jewellery_type=jewellery_type, seed=seed)
                providers.record(provider.name, True)
                return data, provider.name
            except ProviderError as exc:
                last_error = str(exc)
                providers.record(provider.name, False, last_error)
                log.warning("provider %s failed (attempt %d): %s", provider.name, attempt + 1, exc)
                if not exc.retryable:
                    break
                time.sleep(min(2 ** attempt * 2, 10))
    if not any(p.supports(style) for p in provider_chain()):
        raise PipelineError("This look needs the AI renderer, which is not switched on yet. Choose another look.") from RuntimeError(last_error)
    raise PipelineError(_friendly(last_error)) from RuntimeError(last_error)


def _friendly(message: str) -> str:
    """Photo-specific problems from the cut-out step are safe and useful to show; anything else gets the generic text."""
    if message.startswith(("We could not find the piece", "The piece blends into", "This photo is too busy")):
        return message + " Your credit has been returned."
    return "The image service could not finish this photo. Your credit has been returned, please try again in a minute."


def _check(provider_name: str, reference: bytes, output: bytes) -> qa.QAResult:
    """Cut-outs are made from the customer's own pixels, so only the cheap local sanity check applies (no paid vision call)."""
    provider = next((p for p in provider_chain() if p.name == provider_name), None)
    if provider is not None and provider.checks_itself:
        problem = qa._sanity(output)
        if problem:
            return qa.QAResult(score=0, passed=False, issues=[problem])
        return qa.QAResult(score=None, passed=True, skipped=True, note="Cut-out of the original photo: no match check needed")
    return qa.inspect(reference, output)


def generate(
    input_bytes: bytes,
    *,
    jewellery_type: str,
    style: str,
    output_format: str,
    quality: str,
    notes: str | None,
    out_dir: Path,
    base_name: str,
) -> GenerationResult:
    try:
        prepared = preprocess.prepare(input_bytes)
    except preprocess.InputRejected as exc:
        raise PipelineError(str(exc)) from exc

    # --- cache hit: identical photo + style + format + quality -> reuse previous render
    cache_key = _cache_key(input_bytes, jewellery_type, style, output_format, quality)
    cached = _cache_get(cache_key)
    if cached is not None:
        log.info("cache hit for %s", cache_key)
        from PIL import Image as _PILImage
        with _PILImage.open(cached) as _im:
            _w, _h = _im.size
        return GenerationResult(
            full_path=cached,
            thumb_path=cached,
            original_path=cached,
            width=_w,
            height=_h,
            provider="cutout",
            qa={"score": None, "passed": True, "skipped": True, "note": "cached render"},
            attempts=0,
            warnings=["served from cache"],
        )

    tier = QUALITY[quality]
    fmt = FORMAT_BY_KEY[output_format]
    aspect = fmt["ratio"]

    best: Candidate | None = None
    issues: list[str] = []
    attempts = 0

    for attempt in range(max(1, settings.max_attempts)):
        attempts = attempt + 1
        prompt = build_prompt(
            jewellery_type, style, output_format,
            palette_names=prepared.palette_names, notes=notes, retry_issues=issues, attempt=attempt,
        )

        results: list[Candidate] = []
        first = next((p for p in provider_chain() if p.supports(style)), None)
        n_candidates = 1 if (first is not None and first.deterministic) else tier["candidates"]
        with ThreadPoolExecutor(max_workers=n_candidates) as pool:
            futures = [pool.submit(_render_once, prompt, prepared.jpeg_bytes, aspect, style, jewellery_type) for _ in range(n_candidates)]
            errors: list[PipelineError] = []
            for fut in futures:
                try:
                    data, provider_name = fut.result()
                except PipelineError as exc:
                    errors.append(exc)
                    continue
                results.append(Candidate(data, provider_name, _check(provider_name, prepared.jpeg_bytes, data)))

        if not results:
            raise errors[0]

        # Prefer scored candidates; unscored (QA skipped) candidates tie at neutral.
        results.sort(key=lambda c: (c.qa.score if c.qa.score is not None else 7.5), reverse=True)
        top = results[0]
        if best is None or (top.qa.score or 0) > (best.qa.score or 0):
            best = top
        if top.qa.passed:
            best = top
            break
        issues = top.qa.issues
        log.info("QA rejected attempt %d (score=%s issues=%s)", attempts, top.qa.score, issues)

    assert best is not None
    if best.qa.score is not None and best.qa.score < QA_FAIL_FLOOR:
        raise PipelineError(
            "We could not reproduce this piece faithfully, so no credit was charged. "
            "Try a sharper photo with the piece clearly visible, or another look."
        )

    warnings = list(prepared.warnings)
    try:  # some models ignore the requested aspect ratio; the finisher will centre-crop, so flag it
        from io import BytesIO
        from PIL import Image

        w, h = Image.open(BytesIO(best.data)).size
        if abs((w / h) / (fmt["w"] / fmt["h"]) - 1) > 0.08:
            warnings.append(f"The model returned a {w}x{h} image instead of {aspect}; it was cropped to fit.")
            log.warning("aspect ratio mismatch from %s: got %dx%d wanted %s", best.provider, w, h, aspect)
    except Exception:  # noqa: BLE001
        pass

    finished = postprocess.finish(
        best.data,
        ratio_w=fmt["w"], ratio_h=fmt["h"], long_side=tier["long_side"],
        out_dir=out_dir, base=base_name,
    )
    # --- save to cache for reuse
    try:
        _cache_put(cache_key, best.data)
    except Exception:  # noqa: BLE001
        log.warning("failed to write render cache for %s", cache_key)
    return GenerationResult(
        full_path=finished.full_path,
        thumb_path=finished.thumb_path,
        original_path=finished.original_path,
        width=finished.width,
        height=finished.height,
        provider=best.provider,
        qa={**best.qa.as_dict(), "palette": prepared.palette_names, "blur_score": prepared.blur_score},
        attempts=attempts,
        warnings=warnings,
    )
