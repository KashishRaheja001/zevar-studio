"""Cut-out renderer: keeps the customer's own pixels and builds a clean scene around them. No AI, no API key, no cost.

Needs the matting model file (python scripts/get_cutout_model.py). Best for catalogue and marketplace photos of a piece that is clearly visible (marketplace white, studio, macro,
flat lay, shop display). It cannot make looks that need a person (bridal, modern wear, close-up): those need the AI
renderer, so this provider declines them and the engine moves on to the next provider in the chain if there is one.
"""
from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageOps

from ...catalog import FORMAT_BY_KEY
from ...config import settings
from .. import matte, scenes
from .base import ImageProvider, ProviderError

SIZES = {"1K": 1024, "2K": 2048, "4K": 4096}


class CutoutProvider(ImageProvider):
    name = "cutout"
    deterministic = True
    checks_itself = True
    uses_full_detail = True
    takes_image_size = True  # composed at the size the quality tier delivers

    def available(self) -> bool:
        """Ready when the matting model is installed (python scripts/get_cutout_model.py), or the weaker fallback is allowed."""
        return matte.model_available(settings.cutout_model_path) or settings.cutout_allow_fallback

    def supports(self, style_key: str) -> bool:
        return style_key in scenes.CUTOUT_STYLES

    def edit(self, image_jpeg: bytes, prompt: str, aspect_ratio: str, *, seed: int | None = None,
             extra_images: list[bytes] | None = None) -> bytes:
        raise ProviderError("The cut-out renderer needs a look; it cannot work from a prompt alone.")

    def render(self, image_jpeg: bytes, prompt: str, aspect_ratio: str, *, style: str, jewellery_type: str,
               seed: int | None = None, extra_images: list[bytes] | None = None,
               image_size: str | None = None) -> bytes:
        if not self.supports(style):
            raise ProviderError(f"The '{style}' look needs the AI renderer.")
        fmt = next((f for f in FORMAT_BY_KEY.values() if f["ratio"] == aspect_ratio), None)
        rw, rh = (fmt["w"], fmt["h"]) if fmt else (int(aspect_ratio.split(":")[0]), int(aspect_ratio.split(":")[1]))
        try:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_jpeg))).convert("RGB")
            rgb = np.asarray(img)
            clean, alpha, backend = matte.extract(rgb, settings.cutout_model_path, settings.cutout_allow_fallback,
                                                  jewellery_type=jewellery_type)
            scene = scenes.compose(clean, alpha, style, rw, rh, jewellery_type=jewellery_type,
                                   long_side=SIZES.get(image_size, scenes.CANVAS_LONG))
        except matte.MatteError as exc:
            raise ProviderError(str(exc), retryable=False) from exc
        except Exception as exc:  # noqa: BLE001
            raise ProviderError(f"cut-out failed: {exc}", retryable=False) from exc
        out = io.BytesIO()
        Image.fromarray(scene).save(out, format="PNG")
        return out.getvalue()
