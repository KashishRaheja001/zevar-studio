"""Offline stand-in provider so the whole app runs end to end with no API key.

It is NOT generative AI. It crops the photo to the requested ratio, grades it, adds a warm vignette and a
small "preview" mark. Set PROVIDER=gemini (or fal) for real results.
"""
from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from .base import ImageProvider


def _ratio(aspect: str) -> float:
    w, h = aspect.split(":")
    return int(w) / int(h)


class MockProvider(ImageProvider):
    name = "mock"

    def available(self) -> bool:
        return True

    def edit(self, image_jpeg: bytes, prompt: str, aspect_ratio: str, *, seed: int | None = None,
             extra_images: list[bytes] | None = None) -> bytes:
        img = Image.open(io.BytesIO(image_jpeg)).convert("RGB")
        target = _ratio(aspect_ratio)
        w, h = img.size
        if w / h > target:
            new_w = int(h * target)
            left = (w - new_w) // 2
            img = img.crop((left, 0, left + new_w, h))
        else:
            new_h = int(w / target)
            top = (h - new_h) // 2
            img = img.crop((0, top, w, top + new_h))

        img = ImageEnhance.Contrast(img).enhance(1.12)
        img = ImageEnhance.Color(img).enhance(1.08)
        img = ImageEnhance.Sharpness(img).enhance(1.4)

        # warm grade
        arr = np.asarray(img, dtype=np.float32)
        arr[..., 0] *= 1.04
        arr[..., 2] *= 0.94

        # vignette
        h2, w2 = arr.shape[:2]
        yy, xx = np.mgrid[0:h2, 0:w2]
        d = np.sqrt(((xx - w2 / 2) / (w2 / 2)) ** 2 + ((yy - h2 * 0.45) / (h2 / 2)) ** 2)
        vignette = 1 - np.clip(d - 0.55, 0, 1) * 0.45
        arr *= vignette[..., None]
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        img = img.filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=3))

        draw = ImageDraw.Draw(img)
        label = "PREVIEW - connect an image model (PROVIDER=gemini) for real photoshoots"
        try:
            font = ImageFont.truetype("arial.ttf", max(14, img.width // 55))
        except OSError:
            font = ImageFont.load_default()
        tw = draw.textlength(label, font=font)
        draw.rectangle((0, img.height - 38, int(tw) + 28, img.height), fill=(15, 58, 50))
        draw.text((14, img.height - 32), label, fill=(240, 220, 160), font=font)

        out = io.BytesIO()
        ImageOps.exif_transpose(img).save(out, format="PNG")
        return out.getvalue()
