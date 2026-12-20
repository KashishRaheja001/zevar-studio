"""fal.ai provider for Flux Kontext style image-edit models. Set FAL_KEY and optionally FAL_MODEL."""
from __future__ import annotations

import base64

import httpx

from ...config import settings
from .base import ImageProvider, ProviderError


class FalProvider(ImageProvider):
    name = "fal"
    uses_roi_crop = True

    def available(self) -> bool:
        return bool(settings.fal_key)

    def edit(self, image_jpeg: bytes, prompt: str, aspect_ratio: str, *, seed: int | None = None,
             extra_images: list[bytes] | None = None) -> bytes:
        data_uri = "data:image/jpeg;base64," + base64.b64encode(image_jpeg).decode()
        body: dict = {
            "prompt": prompt,
            "image_url": data_uri,
            "aspect_ratio": aspect_ratio,
            "output_format": "jpeg",
            "num_images": 1,
            "safety_tolerance": "2",
        }
        if seed is not None:
            body["seed"] = seed
        try:
            resp = httpx.post(
                f"https://fal.run/{settings.fal_model}",
                headers={"Authorization": f"Key {settings.fal_key}", "Content-Type": "application/json"},
                json=body,
                timeout=settings.provider_timeout,
            )
        except httpx.HTTPError as exc:
            raise ProviderError(f"fal request failed: {exc.__class__.__name__}", retryable=True) from exc

        if resp.status_code in (429, 500, 502, 503, 504):
            raise ProviderError(f"fal is busy (HTTP {resp.status_code})", retryable=True)
        if resp.status_code >= 400:
            raise ProviderError(f"fal rejected the request (HTTP {resp.status_code}): {resp.text[:300]}")

        images = (resp.json().get("images") or [])
        if not images or not images[0].get("url"):
            raise ProviderError("fal returned no image", retryable=True)
        try:
            img = httpx.get(images[0]["url"], timeout=60)
            img.raise_for_status()
        except httpx.HTTPError as exc:
            raise ProviderError("Could not download the generated image", retryable=True) from exc
        return img.content
