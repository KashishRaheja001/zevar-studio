"""Output finishing: exact aspect crop, target size, gentle sharpening, WebP + JPEG encodes, thumbnail."""
from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps


@dataclass
class Finished:
    full_path: Path      # WebP shown in the app
    thumb_path: Path     # small WebP for grids
    original_path: Path  # high-quality JPEG for download
    width: int
    height: int


def _crop_to_ratio(img: Image.Image, ratio: float) -> Image.Image:
    w, h = img.size
    if abs(w / h - ratio) < 0.005:
        return img
    if w / h > ratio:
        new_w = round(h * ratio)
        left = (w - new_w) // 2
        return img.crop((left, 0, left + new_w, h))
    new_h = round(w / ratio)
    top = (h - new_h) // 2
    return img.crop((0, top, w, top + new_h))


def _snap_pure_white(img: Image.Image) -> Image.Image:
    """Lift near-white studio sweep pixels (246..255 with low chroma) cleanly to #FFFFFF without flattening reflections."""
    arr = np.asarray(img, dtype=np.float32)
    mn = arr.min(axis=2)
    mx = arr.max(axis=2)
    neutral = (mx - mn) <= 8.0
    # Smoothly map [244..248] -> [244..255] so off-white sweep borders (>=248) snap to pure #FFFFFF while 220..244 reflections stay intact.
    mask = neutral & (mn >= 244.0)
    if not mask.any():
        return img
    t = np.clip((mn - 244.0) / 4.0, 0.0, 1.0)[..., None]
    out = np.where(mask[..., None], arr * (1.0 - t) + 255.0 * t, arr)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def finish(data: bytes, *, ratio_w: int, ratio_h: int, long_side: int, out_dir: Path, base: str,
           snap_white: bool = False) -> Finished:
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    img = _crop_to_ratio(img, ratio_w / ratio_h)
    if snap_white:
        img = _snap_pure_white(img)

    if ratio_w >= ratio_h:
        target = (long_side, round(long_side * ratio_h / ratio_w))
    else:
        target = (round(long_side * ratio_w / ratio_h), long_side)

    # Only resample when needed; unsharp mask restores crispness lost when scaling.
    if img.size != target:
        img = img.resize(target, Image.Resampling.LANCZOS)
        img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=45, threshold=2))

    out_dir.mkdir(parents=True, exist_ok=True)
    full = out_dir / f"{base}-full.webp"
    thumb = out_dir / f"{base}-thumb.webp"
    original = out_dir / f"{base}-original.jpg"

    img.save(full, format="WEBP", quality=90, method=6)
    img.save(original, format="JPEG", quality=95, subsampling=0, optimize=True)
    small = img.copy()
    small.thumbnail((480, 480), Image.Resampling.LANCZOS)
    small.save(thumb, format="WEBP", quality=80, method=4)
    return Finished(full, thumb, original, img.width, img.height)
