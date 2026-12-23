"""Generation engine: preprocess -> prompt -> N candidates -> QA gate -> (retry) -> postprocess."""
from __future__ import annotations

import hashlib
import json
import logging
import random
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from ..catalog import FORMAT_BY_KEY, QUALITY
from ..config import settings
from ..prompts import build_prompt, get_scene
from . import postprocess, preprocess, qa, scenes
from . import providers
from .providers import ProviderError, provider_chain

log = logging.getLogger("pipeline")

# A render scoring below this is treated as a failure (job fails and the credit is refunded).
QA_FAIL_FLOOR = 5

# Disk cache for identical renders: same photos + provider/model + style + format + quality + notes.
CACHE_VERSION = "v7"
CACHE_MAX_AGE_DAYS = 14  # the cache holds customer photos, so it must not grow or keep them for ever
CACHE_DIR = settings.data_dir / "render_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _provider_sig() -> str:
    return "|".join([
        settings.provider,
        ",".join(settings.provider_fallback),
        settings.gemini_image_model,
        settings.gemini_image_size,
        settings.fal_model,
    ])


def _cache_key(inputs: list[bytes], jewellery_type: str, style: str, output_format: str, quality: str,
               notes: str | None = None, provider_sig: str | None = None,
               exact_piece: bool = False) -> str:
    h = hashlib.sha256()
    h.update(CACHE_VERSION.encode())
    h.update((provider_sig if provider_sig is not None else _provider_sig()).encode())
    for data in inputs:
        h.update(len(data).to_bytes(8, "big"))
        h.update(data)
    h.update(jewellery_type.encode())
    h.update(get_scene(jewellery_type, style).encode())  # an admin editing the prompt must not get the old render
    h.update(style.encode())
    h.update(output_format.encode())
    h.update(quality.encode())
    h.update((notes or "").strip().encode())
    h.update(bytes([exact_piece]))
    h.update(scenes.backdrop_signature(style).encode())  # nor may a newly approved background
    return h.hexdigest()[:20]


def _cache_get(key: str) -> tuple[Path, str, dict] | None:
    path = CACHE_DIR / f"{key}.jpg"
    meta = CACHE_DIR / f"{key}.json"
    if not path.exists() or not meta.exists():
        return None
    try:
        data = json.loads(meta.read_text(encoding="utf-8"))
        return path, data.get("provider") or settings.provider, data.get("info") or {}
    except Exception:  # noqa: BLE001 - a damaged entry is just a miss
        return None


def _cache_prune() -> None:
    cutoff = time.time() - CACHE_MAX_AGE_DAYS * 86400
    for entry in CACHE_DIR.iterdir():
        try:
            if entry.stat().st_mtime < cutoff:
                entry.unlink()
        except OSError:
            pass


def _cache_put(key: str, data: bytes, provider_name: str, info: dict) -> Path | None:
    if provider_name == "mock":
        return None
    _cache_prune()
    path = CACHE_DIR / f"{key}.jpg"
    path.write_bytes(data)
    (CACHE_DIR / f"{key}.json").write_text(json.dumps({"provider": provider_name, "info": info}), encoding="utf-8")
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
    exact_fallback: bool = False  # the cut-out replaced an AI picture that did not pass


def _render_once(
    prompt: str,
    jpeg: bytes,
    aspect: str,
    style: str,
    jewellery_type: str,
    *,
    extra_images: list[bytes] | None = None,
    roi_jpeg: bytes | None = None,
    roi_extra_images: list[bytes] | None = None,
    chain: list | None = None,
    image_size: str | None = None,
    detail_jpeg: bytes | None = None,
) -> tuple[bytes, str]:
    """Try each provider that can make this look, in order, with retries on transient errors."""
    last_error = "no image provider is configured"
    chain = provider_chain() if chain is None else chain
    for provider in chain:
        if not provider.supports(style):
            continue
        primary_img = (roi_jpeg or jpeg) if provider.uses_roi_crop else jpeg
        if detail_jpeg and getattr(provider, "uses_full_detail", False):
            primary_img = detail_jpeg
        extras = (roi_extra_images if roi_extra_images is not None else extra_images) if provider.uses_roi_crop else extra_images
        sized = {"image_size": image_size} if image_size and getattr(provider, "takes_image_size", False) else {}
        for attempt in range(3):
            try:
                seed = random.randint(1, 2**31 - 1)
                data = provider.render(
                    primary_img, prompt, aspect, style=style, jewellery_type=jewellery_type,
                    seed=seed, extra_images=extras, **sized,
                )
                providers.record(provider.name, True)
                return data, provider.name
            except ProviderError as exc:
                last_error = str(exc)
                providers.record(provider.name, False, last_error)
                log.warning("provider %s failed (attempt %d): %s", provider.name, attempt + 1, exc)
                if not exc.retryable:
                    break
                time.sleep(min(2 ** attempt * 2, 10))
    if not any(p.supports(style) for p in chain):
        raise PipelineError("This look needs the AI renderer, which is not switched on yet. Choose another look.") from RuntimeError(last_error)
    raise PipelineError(_friendly(last_error)) from RuntimeError(last_error)


def _friendly(message: str) -> str:
    """Photo-specific problems from the cut-out step are safe and useful to show; anything else gets the generic text."""
    if message.startswith(("We could not find the piece", "The piece blends into", "This photo is too busy")):
        return message + " Your credit has been returned."
    return "The image service could not finish this photo. Your credit has been returned, please try again in a minute."


def _check(provider_name: str, reference: bytes, output: bytes, extra_references: list[bytes] | None = None) -> qa.QAResult:
    """Cut-outs are made from the customer's own pixels, so only the cheap local sanity check applies (no paid vision call)."""
    provider = next((p for p in provider_chain() if p.name == provider_name), None)
    if provider is not None and provider.checks_itself:
        problem = qa._sanity(output)
        if problem:
            return qa.QAResult(score=0, passed=False, issues=[problem])
        return qa.QAResult(score=None, passed=True, skipped=True, note="Cut-out of the original photo: no match check needed")
    return qa.inspect(reference, output, extra_references=extra_references)


def render_test(jpeg: bytes, prompt: str, aspect: str, style: str, jewellery_type: str) -> tuple[bytes, str]:
    """One render with the providers a real job would use first, for the admin and command-line setup checks."""
    chain = providers.reconstruction_chain() if providers.hybrid_active() else None
    return _render_once(prompt, jpeg, aspect, style, jewellery_type, chain=chain)


NOT_FAITHFUL = (
    "We could not reproduce this piece faithfully, so no credit was charged. "
    "Try a sharper photo with the piece clearly visible, or another look."
)


def _cutout(style: str, jewellery_type: str, jpeg: bytes, aspect: str, image_size: str | None = None) -> Candidate:
    """The exact-pixel render. Made from the customer's own photo, so only the local sanity check applies."""
    data, name = _render_once("", jpeg, aspect, style, jewellery_type, chain=[providers._REGISTRY["cutout"]],
                              image_size=image_size)
    problem = qa._sanity(data)
    if problem:
        raise PipelineError(NOT_FAITHFUL) from RuntimeError(problem)
    return Candidate(data, name, qa.QAResult(score=None, passed=True, skipped=True,
                                             note="Cut-out of the original photo: no match check needed"))


def _strict_check(reference: bytes, output: bytes, extra_references: list[bytes] | None, scene: str) -> qa.QAResult:
    for _ in range(2):
        try:
            result = qa.verify(reference, output, extra_references=extra_references, scene=scene)
            providers.record("match_check", True)
            return result
        except qa.CheckUnavailable as exc:
            providers.record("match_check", False, str(exc))
            log.warning("%s", exc)
    return qa.QAResult(score=None, passed=False, note="match check unavailable")


def _hybrid(prompt_for, prepared, extra_full: list[bytes], extra_roi: list[bytes], *, style: str,
            jewellery_type: str, aspect: str, candidates: int,
            image_size: str | None = None) -> tuple[Candidate, int, str | None]:
    """AI renders that must pass the strict check; otherwise the cut-out.

    Returns (picture, rounds, why it fell back to the cut-out or None).
    """
    scene = get_scene(jewellery_type, style)
    reason = "AI image service unavailable"
    chain = providers.reconstruction_chain()
    issues: list[str] = []
    rendered = False
    service_error: PipelineError | None = None
    rounds = max(1, min(settings.max_attempts, 2))

    def make_candidate(prompt: str) -> Candidate:
        data, name = _render_once(
            prompt, prepared.jpeg_bytes, aspect, style, jewellery_type, extra_images=extra_full or None,
            roi_jpeg=prepared.ai_jpeg_bytes, roi_extra_images=extra_roi or None, chain=chain, image_size=image_size,
        )
        return Candidate(data, name, _strict_check(prepared.ai_jpeg_bytes, data, extra_roi or None, scene))

    for attempt in range(rounds):
        prompt = prompt_for(issues, attempt)
        results: list[Candidate] = []
        with ThreadPoolExecutor(max_workers=candidates) as pool:
            for fut in [pool.submit(make_candidate, prompt) for _ in range(candidates)]:
                try:
                    results.append(fut.result())
                except PipelineError as exc:
                    service_error = exc
        rendered = rendered or bool(results)
        passed = [c for c in results if c.qa.passed]
        if passed:
            return max(passed, key=lambda c: c.qa.score or 0), attempt + 1, None
        judged = [c for c in results if c.qa.score is not None]
        if not judged:  # the AI or the check is down: more renders would only cost money and time
            if results:
                reason = results[0].qa.note
            break
        issues = max(judged, key=lambda c: c.qa.score).qa.issues
        reason = "; ".join(issues) or "score too low"
        log.info("match check rejected round %d: %s", attempt + 1, issues)

    if providers.exact_available(style):
        return _cutout(style, jewellery_type, prepared.cutout_jpeg_bytes, aspect, image_size), attempt + 1, reason
    if not rendered and service_error is not None:
        raise service_error
    raise PipelineError(NOT_FAITHFUL)


def generate(
    input_bytes: bytes,
    *,
    extra_inputs: list[bytes] | None = None,
    jewellery_type: str,
    style: str,
    output_format: str,
    quality: str,
    notes: str | None,
    out_dir: Path,
    base_name: str,
    exact_piece: bool = False,
) -> GenerationResult:
    all_raw = [input_bytes, *(extra_inputs or [])]
    tier = QUALITY[quality]
    fmt = FORMAT_BY_KEY[output_format]
    aspect = fmt["ratio"]

    # --- cache hit: identical photo(s) + provider/model + style + prompt + format + quality + notes
    hybrid = not exact_piece and providers.hybrid_active()
    cache_key = _cache_key(all_raw, jewellery_type, style, output_format, quality, notes=notes,
                           exact_piece=exact_piece)
    # A paid AI picture is always new: Regenerate must not charge again for the stored one.
    cached = None if hybrid else _cache_get(cache_key)
    if cached is not None:
        cached_path, cached_provider, info = cached
        log.info("cache hit for %s (provider=%s)", cache_key, cached_provider)
        finished = postprocess.finish(
            cached_path.read_bytes(),
            ratio_w=fmt["w"], ratio_h=fmt["h"], long_side=tier["long_side"],
            out_dir=out_dir, base=base_name,
            snap_white=(style == "white"),
        )
        return GenerationResult(
            full_path=finished.full_path,
            thumb_path=finished.thumb_path,
            original_path=finished.original_path,
            width=finished.width,
            height=finished.height,
            provider=cached_provider,
            qa={"score": None, "passed": True, "skipped": True, "note": "cached render", **info},
            attempts=0,
            warnings=["served from cache"],
        )

    try:
        prepared_list = [preprocess.prepare(raw) for raw in all_raw]
    except preprocess.InputRejected as exc:
        raise PipelineError(str(exc)) from exc

    # When customers supply multiple angles, use the strongest capture as the
    # renderer's hero reference.  The other angles are still supplied for
    # structural detail and to the fidelity checker.  This matters especially
    # for tiny stones: a clean secondary angle is more useful than a blurry
    # primary upload.
    hero_index, prepared = max(enumerate(prepared_list), key=lambda item: item[1].quality_score)
    reference_others = [p for i, p in enumerate(prepared_list) if i != hero_index]
    extra_full = [p.jpeg_bytes for p in reference_others]
    extra_roi = [p.ai_jpeg_bytes for p in reference_others]
    merged_palette: list[str] = []  # kept with the QA record, not sent to the image model
    for p in prepared_list:
        for name in p.palette_names:
            if name not in merged_palette:
                merged_palette.append(name)

    def prompt_for(retry_issues: list[str], attempt: int) -> str:
        return build_prompt(
            jewellery_type, style, output_format,
            notes=notes, retry_issues=retry_issues, attempt=attempt,
            num_references=len(prepared_list),
        )

    best: Candidate | None = None
    issues: list[str] = []
    attempts = 0
    fallback_reason: str | None = None

    if exact_piece:
        best, attempts = _cutout(style, jewellery_type, prepared.cutout_jpeg_bytes, aspect, tier["image_size"]), 1
    elif hybrid:
        best, attempts, fallback_reason = _hybrid(
            prompt_for, prepared, extra_full, extra_roi, style=style, jewellery_type=jewellery_type,
            aspect=aspect, candidates=tier["candidates"], image_size=tier["image_size"],
        )
    else:
        for attempt in range(max(1, settings.max_attempts)):
            attempts = attempt + 1
            prompt = build_prompt(
                jewellery_type, style, output_format,
                notes=notes, retry_issues=issues, attempt=attempt,
                num_references=len(prepared_list),
            )

            results: list[Candidate] = []
            first = next((p for p in provider_chain() if p.supports(style)), None)
            n_candidates = 1 if (first is not None and first.deterministic) else tier["candidates"]
            def make_candidate() -> Candidate:
                data, provider_name = _render_once(
                    prompt,
                    prepared.jpeg_bytes,
                    aspect,
                    style,
                    jewellery_type,
                    extra_images=extra_full or None,
                    roi_jpeg=prepared.ai_jpeg_bytes,
                    roi_extra_images=extra_roi or None,
                    image_size=tier["image_size"],
                    detail_jpeg=prepared.cutout_jpeg_bytes,
                )
                check = _check(provider_name, prepared.ai_jpeg_bytes, data, extra_references=extra_roi or None)
                return Candidate(data, provider_name, check)

            errors: list[PipelineError] = []
            with ThreadPoolExecutor(max_workers=n_candidates) as pool:
                for fut in [pool.submit(make_candidate) for _ in range(n_candidates)]:
                    try:
                        results.append(fut.result())
                    except PipelineError as exc:
                        errors.append(exc)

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
    if hero_index:
        warnings.append("Used your sharpest reference photo as the main detail source.")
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
        snap_white=(style == "white" and best.provider != "mock"),
    )
    # --- save to cache for reuse
    try:
        if not hybrid:
            _cache_put(cache_key, best.data, best.provider, {
                "input_quality": prepared.quality_score, "input_exposure": prepared.exposure_score,
                "hero_reference": hero_index + 1, "angles": len(prepared_list),
            })
    except Exception:  # noqa: BLE001
        log.warning("failed to write render cache for %s", cache_key)
    return GenerationResult(
        full_path=finished.full_path,
        thumb_path=finished.thumb_path,
        original_path=finished.original_path,
        width=finished.width,
        height=finished.height,
        provider=best.provider,
        qa={**best.qa.as_dict(), "palette": merged_palette[:4], "blur_score": prepared.blur_score,
            "input_quality": prepared.quality_score, "input_exposure": prepared.exposure_score,
            "hero_reference": hero_index + 1, "angles": len(prepared_list),
            **({"fallback_reason": fallback_reason} if fallback_reason else {})},
        attempts=attempts,
        warnings=warnings,
        exact_fallback=fallback_reason is not None,
    )
