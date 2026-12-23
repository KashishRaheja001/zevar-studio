"""fal.ai provider: image-edit models from several companies, and the 4K enlarger. Set FAL_KEY and optionally FAL_MODEL."""
from __future__ import annotations

import base64
import io
import math

import httpx
from PIL import Image

from ...config import settings
from .base import ImageProvider, ProviderError

UPSCALER = "fal-ai/seedvr/upscale/image"
LONG_SIDE_4K = 4096
# About 2K. Seedream accepts 2560x1440 up to 4096x4096 pixels in total.
DRAW_PIXELS = 2048 * 2048


def _data_uri(jpeg: bytes) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()


def _size(aspect_ratio: str, step: int = 8) -> dict:
    w, h = (int(n) for n in aspect_ratio.split(":"))
    width = math.sqrt(DRAW_PIXELS * w / h)
    return {"width": int(width) // step * step, "height": int(width * h / w) // step * step}


def build_body(model: str, images: list[bytes], prompt: str, aspect_ratio: str, seed: int | None) -> dict:
    if "kontext" in model:  # older model: one photo, named ratios
        body: dict = {"prompt": prompt, "image_url": _data_uri(images[0]), "aspect_ratio": aspect_ratio,
                      "output_format": "jpeg", "num_images": 1, "safety_tolerance": "2"}
    else:
        body = {"prompt": prompt, "image_urls": [_data_uri(i) for i in images]}
        if "nano-banana" in model:
            body.update(aspect_ratio=aspect_ratio, resolution="2K")
        elif "flux-3" in model:
            body.update(aspect_ratio=aspect_ratio, resolution="2k")
        elif "gpt-image" in model:  # sides in steps of 16, and it takes no seed
            body.update(image_size=_size(aspect_ratio, 16), quality="high")
            return body
        else:
            body["image_size"] = _size(aspect_ratio)
            if "flux" in model:
                body.update(output_format="jpeg", safety_tolerance="2")
    if seed is not None:
        body["seed"] = seed
    return body


def _call(model: str, body: dict) -> dict:
    try:
        resp = httpx.post(
            f"https://fal.run/{model}",
            headers={"Authorization": f"Key {settings.fal_key}", "Content-Type": "application/json"},
            json=body,
            timeout=settings.provider_timeout,
        )
    except httpx.HTTPError as exc:
        # A hung call has already used the whole timeout and may still be billed, so it is not repeated.
        raise ProviderError(f"fal request failed: {exc.__class__.__name__}",
                            retryable=not isinstance(exc, httpx.ReadTimeout)) from exc
    if resp.status_code in (429, 500, 502, 503, 504):
        raise ProviderError(f"fal is busy (HTTP {resp.status_code})", retryable=True)
    if resp.status_code in (401, 403):
        raise ProviderError("fal rejected the key. Check FAL_KEY and that the account has balance.")
    if resp.status_code >= 400:
        raise ProviderError(f"fal rejected the request (HTTP {resp.status_code}): {resp.text[:300]}")
    return resp.json()


def _download(image: dict | None) -> bytes:
    if not image or not image.get("url"):
        raise ProviderError("fal returned no image", retryable=True)
    try:
        reply = httpx.get(image["url"], timeout=60)
        reply.raise_for_status()
    except httpx.HTTPError as exc:
        raise ProviderError("Could not download the generated image", retryable=True) from exc
    return reply.content


def upscale(image: bytes, long_side: int = LONG_SIDE_4K) -> bytes:
    """Enlarge a finished picture with AI. The result must be checked again: small details can be invented."""
    with Image.open(io.BytesIO(image)) as img:
        current = max(img.size)
        rgb = img.convert("RGB")
    if current >= long_side:
        return image
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=95)
    factor = min(10, round(long_side / current, 3))
    reply = _call(UPSCALER, {"image_url": _data_uri(buf.getvalue()), "upscale_mode": "factor", "upscale_factor": factor})
    return _download(reply.get("image"))


class FalProvider(ImageProvider):
    name = "fal"
    uses_roi_crop = True

    def __init__(self, model: str | None = None):
        self._model = model

    def available(self) -> bool:
        return bool(settings.fal_key)

    def edit(self, image_jpeg: bytes, prompt: str, aspect_ratio: str, *, seed: int | None = None,
             extra_images: list[bytes] | None = None) -> bytes:
        model = self._model or settings.fal_model
        reply = _call(model, build_body(model, [image_jpeg, *(extra_images or [])], prompt, aspect_ratio, seed))
        return _download((reply.get("images") or [None])[0])
