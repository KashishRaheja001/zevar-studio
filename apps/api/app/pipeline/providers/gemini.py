"""Gemini image provider (REST). Model names change often: set GEMINI_IMAGE_MODEL.

Run `python scripts/check_provider.py` to list the image-capable models your key can use.
"""
from __future__ import annotations

import base64

import httpx

from ...config import settings
from .base import ImageProvider, ProviderError

BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def build_request(image_jpeg: bytes, prompt: str, aspect_ratio: str, seed: int | None,
                  extra_images: list[bytes] | None = None, image_size: str | None = None) -> dict:
    image_config: dict = {"aspectRatio": aspect_ratio}
    image_size = settings.gemini_image_size if image_size is None else image_size
    if image_size:
        image_config["imageSize"] = image_size
    parts: list[dict] = [
        {"text": prompt},
        {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(image_jpeg).decode()}},
    ]
    for extra in (extra_images or []):
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(extra).decode()}})
    body: dict = {
        "contents": [{"parts": parts}],
        # TEXT+IMAGE is accepted by every image-capable Gemini model; image-only is not.
        "generationConfig": {"responseModalities": ["TEXT", "IMAGE"], "imageConfig": image_config},
    }
    if seed is not None:
        body["generationConfig"]["seed"] = seed
    return body


def parse_response(data: dict) -> bytes:
    candidates = data.get("candidates") or []
    if not candidates:
        reason = (data.get("promptFeedback") or {}).get("blockReason", "no candidates returned")
        raise ProviderError(f"Gemini returned no image ({reason})")
    for part in (candidates[0].get("content") or {}).get("parts", []):
        inline = part.get("inlineData") or part.get("inline_data")
        if inline and inline.get("data"):
            return base64.b64decode(inline["data"])
    finish = candidates[0].get("finishReason", "unknown")
    # Safety/recitation stops will not succeed on a blind retry; plain "no image" often does.
    retryable = finish not in {"SAFETY", "PROHIBITED_CONTENT", "IMAGE_SAFETY", "RECITATION", "BLOCKLIST"}
    raise ProviderError(f"Gemini returned text but no image (finish reason: {finish})", retryable=retryable)


class GeminiProvider(ImageProvider):
    name = "gemini"
    uses_roi_crop = True
    takes_image_size = True  # the engine passes the size the quality tier asks for

    def __init__(self, model: str | None = None, image_size: str | None = None):
        """Both default to the settings; the model test makes one instance per model."""
        self._model, self._image_size = model, image_size

    def available(self) -> bool:
        return bool(settings.gemini_api_key)

    def render(self, image_jpeg: bytes, prompt: str, aspect_ratio: str, *, style: str, jewellery_type: str,
               seed: int | None = None, extra_images: list[bytes] | None = None,
               image_size: str | None = None) -> bytes:
        return self.edit(image_jpeg, prompt, aspect_ratio, seed=seed, extra_images=extra_images, image_size=image_size)

    def edit(self, image_jpeg: bytes, prompt: str, aspect_ratio: str, *, seed: int | None = None,
             extra_images: list[bytes] | None = None, image_size: str | None = None) -> bytes:
        model = self._model or settings.gemini_image_model
        # A size fixed for this instance wins, then GEMINI_IMAGE_SIZE, then what the quality tier asked for.
        if self._image_size is not None:
            size = self._image_size
        else:
            size = settings.gemini_image_size or image_size or ""
        if model.startswith("gemini-2."):
            size = ""  # these models draw one size only and reject the option
        url = f"{BASE}/{model}:generateContent"
        try:
            resp = httpx.post(
                url,
                headers={"x-goog-api-key": settings.gemini_api_key, "Content-Type": "application/json"},
                json=build_request(image_jpeg, prompt, aspect_ratio, seed, extra_images=extra_images,
                                   image_size=size),
                timeout=settings.provider_timeout,
            )
        except httpx.HTTPError as exc:
            # A hung call has already used the whole timeout and may still be billed, so it is not repeated.
            raise ProviderError(f"Gemini request failed: {exc.__class__.__name__}",
                                retryable=not isinstance(exc, httpx.ReadTimeout)) from exc

        if resp.status_code in (429, 500, 502, 503, 504):
            raise ProviderError(f"Gemini is busy (HTTP {resp.status_code})", retryable=True)
        if resp.status_code in (401, 403):
            raise ProviderError("Gemini rejected the API key. Check GEMINI_API_KEY and that billing is enabled.")
        if resp.status_code == 404:
            raise ProviderError(
                f"Gemini model '{model}' was not found. Run scripts/check_provider.py to list available image models."
            )
        if resp.status_code >= 400:
            raise ProviderError(f"Gemini rejected the request (HTTP {resp.status_code}): {resp.text[:300]}")
        return parse_response(resp.json())
