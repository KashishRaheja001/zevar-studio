"""Input preparation: orientation, size normalisation, quality analysis and colour measurement.

Measuring the piece's real colours and passing them into the prompt is one of the cheapest fidelity wins:
image models drift towards "pretty" palettes unless the real tones are stated.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageOps

from ..config import settings
from . import matte

Image.MAX_IMAGE_PIXELS = settings.max_image_pixels

try:  # optional: iPhone HEIC support
    import pillow_heif  # type: ignore

    pillow_heif.register_heif_opener()
except Exception:  # pragma: no cover
    pass

MAX_INPUT_SIDE = 2048
MIN_INPUT_SIDE = 400

# Reference colours (name, RGB) used to describe measured tones in plain words.
_NAMED = [
    ("antique gold", (181, 143, 62)), ("bright yellow gold", (230, 190, 70)), ("rose gold", (205, 140, 120)),
    ("silver", (190, 192, 196)), ("oxidised silver", (110, 112, 118)), ("white / clear stones", (235, 235, 238)),
    ("ruby red", (160, 20, 50)), ("pink", (225, 90, 150)), ("emerald green", (20, 130, 90)),
    ("mint green", (120, 200, 170)), ("sapphire blue", (30, 60, 150)), ("turquoise", (40, 170, 180)),
    ("deep purple", (85, 40, 120)), ("orange / coral", (230, 110, 70)), ("black", (25, 25, 28)),
    ("pearl / ivory", (240, 232, 215)), ("maroon", (110, 25, 40)), ("champagne", (225, 205, 165)),
]


class InputRejected(ValueError):
    """The uploaded image cannot be used; the message is safe to show to the user."""


@dataclass
class Prepared:
    image: Image.Image
    jpeg_bytes: bytes
    width: int
    height: int
    blur_score: float
    palette_names: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    ai_jpeg_bytes: bytes = b""
    roi_box: tuple[int, int, int, int] | None = None

    def __post_init__(self) -> None:
        if not self.ai_jpeg_bytes:
            self.ai_jpeg_bytes = self.jpeg_bytes


def _blur_score(img: Image.Image) -> float:
    """Variance of a Laplacian on a downscaled grayscale copy. Higher is sharper."""
    gray = np.asarray(ImageOps.grayscale(img.resize((512, int(512 * img.height / img.width) or 512))), dtype=np.float32)
    lap = (
        -4 * gray[1:-1, 1:-1] + gray[:-2, 1:-1] + gray[2:, 1:-1] + gray[1:-1, :-2] + gray[1:-1, 2:]
    )
    return float(lap.var())


def _white_balance(img: Image.Image) -> Image.Image:
    """Gentle white balance on brighter pixels: fixes indoor casts without letting coloured velvet skew metal tones."""
    arr = np.asarray(img, dtype=np.float32)
    std = arr.reshape(-1, 3).std(axis=0).mean()
    if std < 15:  # nearly uniform colour: no cast to fix, leave as-is
        return img
    lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    bright = arr[lum >= np.percentile(lum, 55)]
    if len(bright) < 32:
        bright = arr.reshape(-1, 3)
    avg = bright.mean(axis=0)
    gray = avg.mean()
    scale = np.clip(gray / np.maximum(avg, 1.0), 0.90, 1.12)
    out = np.clip(arr * scale[None, None, :], 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def _metal_enhance(img: Image.Image, palette_names: list[str]) -> Image.Image:
    """Slightly boost the detected metal tone so gold looks gold and silver looks silver, not muddy."""
    arr = np.asarray(img, dtype=np.float32)
    changed = False
    goldish = any(n in ("antique gold", "bright yellow gold", "rose gold", "champagne") for n in palette_names)
    silvery = any(n in ("silver", "oxidised silver", "white / clear stones") for n in palette_names)
    if goldish:
        arr[..., 0] *= 1.03   # warm up reds
        arr[..., 2] *= 0.98   # cool down blues slightly
        changed = True
    if silvery:
        arr[..., 0] *= 0.99
        arr[..., 2] *= 1.02   # slight blue lift
        changed = True
    if changed:
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return img


def _palette_names(img: Image.Image, count: int = 4) -> list[str]:
    """Dominant colours of the central region, mapped to jewellery-friendly names."""
    w, h = img.size
    crop = img.crop((int(w * 0.2), int(h * 0.2), int(w * 0.8), int(h * 0.8))).resize((96, 96))
    quant = crop.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    palette = quant.getpalette() or []
    counts = sorted(quant.getcolors() or [], reverse=True)
    names: list[str] = []
    for _n, idx in counts:
        rgb = tuple(palette[idx * 3: idx * 3 + 3])
        if len(rgb) < 3:
            continue
        lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
        # skip dark velvet/stand shadows and near-neutral blown whites
        spread = max(rgb) - min(rgb)
        if lum < 95 or (spread < 18 and lum > 215):
            continue
        pool = [c for c in _NAMED if c[0] in ("white / clear stones", "silver", "oxidised silver", "black")] if spread < 24 else _NAMED
        name = min(pool, key=lambda c: sum((a - b) ** 2 for a, b in zip(rgb, c[1])))[0]
        if name not in names:
            names.append(name)
        if len(names) >= count:
            break
    return names


def prepare(data: bytes) -> Prepared:
    try:
        img = Image.open(io.BytesIO(data))
        w0, h0 = img.size
        if w0 * h0 > settings.max_image_pixels:
            raise InputRejected("That photo's resolution is too large. Resize it below 25 megapixels and try again.")
        img.load()
    except InputRejected:
        raise
    except Image.DecompressionBombError as exc:
        raise InputRejected("That photo's resolution is too large. Upload a standard camera photo.") from exc
    except Exception as exc:  # noqa: BLE001
        raise InputRejected("That file could not be read as an image. Upload a JPG, PNG, WEBP or HEIC photo.") from exc

    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB",):
        if img.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", img.size, (255, 255, 255))
            rgba = img.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[-1])
            img = bg
        else:
            img = img.convert("RGB")

    w, h = img.size
    if min(w, h) < MIN_INPUT_SIDE:
        raise InputRejected(
            f"The photo is too small ({w}x{h}). Use a photo at least {MIN_INPUT_SIDE} px on its shorter side."
        )

    longest = max(w, h)
    if longest > MAX_INPUT_SIDE:
        scale = MAX_INPUT_SIDE / longest
        img = img.resize((round(w * scale), round(h * scale)), Image.Resampling.LANCZOS)
        w, h = img.size

    # Find the jewellery ROI after resizing so busy showroom backgrounds don't skew metal tones or waste AI pixels.
    roi_box = matte.estimate_roi_box(np.asarray(img), settings.cutout_model_path)
    sample_img = img.crop(roi_box) if roi_box is not None else img
    balanced_sample = _white_balance(sample_img)
    palette_names = _palette_names(balanced_sample)

    img = _white_balance(img)
    blur = _blur_score(img)
    warnings: list[str] = []
    if blur < 25:
        warnings.append("The photo looks blurry; results are best with a sharp, well-lit photo.")

    # Metal-aware enhancement based on detected palette
    img = _metal_enhance(img, palette_names)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92, optimize=True)
    full_jpeg = buf.getvalue()

    ai_jpeg = full_jpeg
    if roi_box is not None:
        rx0, ry0, rx1, ry1 = roi_box
        if (rx1 - rx0) >= 320 and (ry1 - ry0) >= 320:
            roi_img = _metal_enhance(balanced_sample, palette_names)
            abuf = io.BytesIO()
            roi_img.save(abuf, format="JPEG", quality=94, optimize=True)
            ai_jpeg = abuf.getvalue()

    return Prepared(
        image=img,
        jpeg_bytes=full_jpeg,
        ai_jpeg_bytes=ai_jpeg,
        roi_box=roi_box,
        width=w,
        height=h,
        blur_score=round(blur, 2),
        palette_names=palette_names,
        warnings=warnings,
    )
