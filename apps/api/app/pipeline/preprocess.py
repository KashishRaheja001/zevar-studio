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

MAX_INPUT_SIDE = 2048   # the working copy: measurements, and what the image models are sent
DETAIL_SIDE = 4096      # the most we keep of a photo: the largest picture we deliver
DRAFT_SIDE = 4000       # a very large JPEG may be decoded at half size or less, as long as this many pixels remain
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
    # A source-photo readiness score (0..100).  It is intentionally advisory:
    # jewellery has tiny bright specular highlights and a strict camera-style
    # rejection would turn good customer photos away.
    quality_score: int = 0
    subject_coverage: float | None = None
    exposure_score: int = 0
    palette_names: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    ai_jpeg_bytes: bytes = b""
    roi_box: tuple[int, int, int, int] | None = None
    # Oriented and resized, but not colour-adjusted: what gets stored, so enhancement is applied only once.
    source_jpeg_bytes: bytes = b""
    # The whole photo at up to DETAIL_SIDE, for the cut-out, which delivers these pixels.
    cutout_jpeg_bytes: bytes = b""

    def __post_init__(self) -> None:
        if not self.ai_jpeg_bytes:
            self.ai_jpeg_bytes = self.jpeg_bytes
        if not self.cutout_jpeg_bytes:
            self.cutout_jpeg_bytes = self.jpeg_bytes


def _blur_score(img: Image.Image) -> float:
    """Variance of a Laplacian on a downscaled grayscale copy. Higher is sharper."""
    gray = np.asarray(ImageOps.grayscale(img.resize((512, int(512 * img.height / img.width) or 512))), dtype=np.float32)
    lap = (
        -4 * gray[1:-1, 1:-1] + gray[:-2, 1:-1] + gray[2:, 1:-1] + gray[1:-1, :-2] + gray[1:-1, 2:]
    )
    return float(lap.var())


def _source_quality(img: Image.Image, roi_box: tuple[int, int, int, int] | None, blur: float) -> tuple[int, float | None, int, list[str]]:
    """Return an advisory readiness score for choosing the strongest reference.

    This is deliberately based on measurable capture problems, not aesthetics:
    focus, severe clipping and how much useful pixel area the piece occupies.
    AI cannot restore a stone pattern that was never resolved by the camera, so
    selecting the best of a customer's 1--3 angles is a cheap fidelity win.
    """
    sample = img.crop(roi_box) if roi_box is not None else img
    arr = np.asarray(sample.convert("RGB"), dtype=np.float32)
    luminance = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    dark_clip = float((luminance < 8).mean())
    bright_clip = float((luminance > 250).mean())
    p05, p95 = np.percentile(luminance, (5, 95))

    # Laplacian variance is scene-dependent.  These broad bands only distinguish
    # obviously soft phone photos from references with usable micro-detail.
    focus = float(np.clip(blur / 120.0, 0.0, 1.0))
    exposure = float(np.clip(1.0 - dark_clip * 2.5 - bright_clip * 0.65, 0.0, 1.0))
    contrast = float(np.clip((p95 - p05) / 70.0, 0.0, 1.0))

    coverage: float | None = None
    framing = 0.62  # no confident ROI: do not punish an otherwise usable photo
    if roi_box is not None:
        x0, y0, x1, y1 = roi_box
        coverage = (x1 - x0) * (y1 - y0) / float(img.width * img.height)
        # Tiny subjects lack pixels; a subject that fills nearly everything also
        # makes scene placement and matting fragile.  The middle is ideal.
        framing = float(np.clip(1.0 - abs(coverage - 0.28) / 0.28, 0.20, 1.0))

    score = int(round(100 * (0.52 * focus + 0.28 * exposure + 0.12 * contrast + 0.08 * framing)))
    warnings: list[str] = []
    if focus < 0.22:
        warnings.append("This photo is quite soft; use a steadier, closer photo to preserve stone and filigree detail.")
    if dark_clip > 0.12:
        warnings.append("This photo has very dark areas; add soft front light so the jewellery detail is visible.")
    if coverage is not None and coverage < 0.035:
        warnings.append("The jewellery is small in this frame; move closer so it fills more of the photo.")
    if coverage is not None and coverage > 0.78:
        warnings.append("The jewellery is tightly cropped; include a little clean background around its edges.")
    return score, coverage, int(round(exposure * 100)), warnings


def _white_balance(img: Image.Image) -> Image.Image:
    """Gentle white balance on brighter pixels: fixes indoor casts without letting coloured velvet skew metal tones."""
    # Measured on a sample and applied through a lookup table: a full photo as floating point takes hundreds of MB.
    scale = min(1.0, 1024 / max(img.size))
    sample = img if scale == 1.0 else img.resize((round(img.width * scale), round(img.height * scale)),
                                                 Image.Resampling.NEAREST)
    arr = np.asarray(sample, dtype=np.float32)
    std = arr.reshape(-1, 3).std(axis=0).mean()
    if std < 15:  # nearly uniform colour: no cast to fix, leave as-is
        return img
    lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    bright = arr[lum >= np.percentile(lum, 55)]
    if len(bright) < 32:
        bright = arr.reshape(-1, 3)
    avg = bright.mean(axis=0)
    gains = np.clip(avg.mean() / np.maximum(avg, 1.0), 0.90, 1.12)
    return img.point([min(255, int(value * float(gain))) for gain in gains for value in range(256)])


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


def _fit(img: Image.Image, long_side: int) -> Image.Image:
    """Shrink so the longer side is at most `long_side`. Never enlarges."""
    scale = long_side / max(img.size)
    if scale >= 1:
        return img
    return img.resize((round(img.width * scale), round(img.height * scale)), Image.Resampling.LANCZOS)


def _encode(img: Image.Image, quality: int) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()


def prepare(data: bytes) -> Prepared:
    try:
        img = Image.open(io.BytesIO(data))
        w0, h0 = img.size
        if w0 * h0 > settings.max_image_pixels:
            raise InputRejected("That photo's resolution is too large. Resize it below "
                                f"{settings.max_image_pixels // 1_000_000} megapixels and try again.")
        scale = DRAFT_SIDE / max(w0, h0)
        if scale < 1:   # JPEG only (other formats ignore it): saves most of the memory a 50 MP decode would take
            img.draft("RGB", (round(w0 * scale), round(h0 * scale)))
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

    full = _fit(img, DETAIL_SIDE)
    source_jpeg = _encode(full, 92)
    img = _fit(full, MAX_INPUT_SIDE)
    w, h = img.size

    # Find the jewellery ROI after resizing so busy showroom backgrounds don't skew metal tones or waste AI pixels.
    roi_box = matte.estimate_roi_box(np.asarray(img), settings.cutout_model_path)
    sample_img = img.crop(roi_box) if roi_box is not None else img
    balanced_sample = _white_balance(sample_img)
    palette_names = _palette_names(balanced_sample)

    img = _white_balance(img)
    blur = _blur_score(img)
    quality_score, subject_coverage, exposure_score, quality_warnings = _source_quality(img, roi_box, blur)
    warnings: list[str] = list(quality_warnings)
    if blur < 25:
        warnings.append("The photo looks blurry; results are best with a sharp, well-lit photo.")

    working_jpeg = _encode(img, 92)
    cutout_jpeg = working_jpeg
    if full.size != img.size:
        cutout_jpeg = _encode(_white_balance(full), 95)

    # The model's close-up is cut from the full photo, so shrinking the frame does not cost the piece its detail.
    ai_jpeg = working_jpeg
    if roi_box is not None:
        sx, sy = full.width / w, full.height / h
        rx0, ry0, rx1, ry1 = roi_box
        crop = full.crop((round(rx0 * sx), round(ry0 * sy), round(rx1 * sx), round(ry1 * sy)))
        if min(crop.size) >= 320:
            crop = _white_balance(_fit(crop, MAX_INPUT_SIDE))
            ai_jpeg = _encode(crop, 94)

    return Prepared(
        image=img,
        jpeg_bytes=working_jpeg,
        ai_jpeg_bytes=ai_jpeg,
        cutout_jpeg_bytes=cutout_jpeg,
        roi_box=roi_box,
        width=w,
        height=h,
        blur_score=round(blur, 2),
        quality_score=quality_score,
        subject_coverage=round(subject_coverage, 4) if subject_coverage is not None else None,
        exposure_score=exposure_score,
        palette_names=palette_names,
        warnings=warnings,
        source_jpeg_bytes=source_jpeg,
    )
