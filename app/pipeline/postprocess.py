"""Output finishing: exact aspect crop, target size, gentle sharpening, WebP + JPEG encodes, thumbnail."""
from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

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


def finish(data: bytes, *, ratio_w: int, ratio_h: int, long_side: int, out_dir: Path, base: str) -> Finished:
    img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    img = _crop_to_ratio(img, ratio_w / ratio_h)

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
