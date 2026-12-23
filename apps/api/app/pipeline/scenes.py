"""Place the cut-out piece into a finished scene: backdrop, soft shadow, reflection.

The jewellery pixels are the customer's own, which makes the cut-out route free to run and faithful. Backdrops are
approved photos from BACKGROUNDS_DIR/<look>/ when there are any (never for marketplace white), otherwise drawn here with
numpy/OpenCV. A photo backdrop should leave clear space where the piece goes (see `cy` and `fill` in SPEC).

Looks supported: white (marketplace), studio, macro, flatlay, showroom, wood, marble, fabric, festival. Looks with a person need the AI renderer.
"""
from __future__ import annotations

import logging
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

from ..config import settings

log = logging.getLogger("scenes")

CUTOUT_STYLES = ("white", "studio", "macro", "flatlay", "showroom", "wood", "marble", "fabric", "festival")
CANVAS_LONG = 4096   # the largest picture we deliver; a smaller tier is composed at its own size
# How far a small piece may be enlarged on a REFERENCE_LONG canvas. It grows with the canvas, so that the piece takes the
# same share of the frame at every size.
MAX_UPSCALE = 1.45
REFERENCE_LONG = 2400

# Pieces that are typically photographed hanging/draped flat rather than standing upright on a surface.
_HANGING_TYPES = {"necklace", "necklace_set", "pendant", "maang_tikka", "anklet"}

#   fill: share of the canvas the piece may use     cy: vertical centre of the piece     lum: minimum brightness floor
SPEC = {
    "white":    {"fill": 0.72, "cy": 0.45, "lum": 122, "max_gain": 1.12},
    "studio":   {"fill": 0.66, "cy": 0.45, "lum": 124, "max_gain": 1.14},
    "macro":    {"fill": 0.86, "cy": 0.50, "lum": 120, "max_gain": 1.12},
    "flatlay":  {"fill": 0.64, "cy": 0.50, "lum": 124, "max_gain": 1.14},
    "showroom": {"fill": 0.60, "cy": 0.44, "lum": 122, "max_gain": 1.14},
    "wood":     {"fill": 0.60, "cy": 0.48, "lum": 120, "max_gain": 1.14},
    "marble":   {"fill": 0.60, "cy": 0.46, "lum": 124, "max_gain": 1.14},
    "fabric":   {"fill": 0.58, "cy": 0.48, "lum": 122, "max_gain": 1.14},
    "festival": {"fill": 0.62, "cy": 0.44, "lum": 122, "max_gain": 1.18},
}


def canvas_size(ratio_w: int, ratio_h: int, long_side: int = CANVAS_LONG) -> tuple[int, int]:
    if ratio_w >= ratio_h:
        return long_side, round(long_side * ratio_h / ratio_w)
    return round(long_side * ratio_w / ratio_h), long_side


# ---------------------------------------------------------------- procedural helpers

def _small(w: int, h: int, long_side: int = 640) -> tuple[int, int]:
    s = long_side / max(w, h)
    return max(8, int(w * s)), max(8, int(h * s))


def _up(img: np.ndarray, w: int, h: int) -> np.ndarray:
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_CUBIC)


def _fbm(w: int, h: int, rng: np.random.Generator, octaves: int = 5) -> np.ndarray:
    """Smooth cloudy noise in 0..1 at (h, w)."""
    out = np.zeros((h, w), np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        n = 2 ** (o + 1)
        gw, gh = n + 2, max(3, int((n + 2) * h / w))
        layer = cv2.resize(rng.random((gh, gw)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        out += layer * amp
        total += amp
        amp *= 0.5
    out /= total
    return (out - out.min()) / max(float(out.max() - out.min()), 1e-6)


def _grain(h: int, w: int, rng: np.random.Generator, sigma: float) -> np.ndarray:
    noise = rng.standard_normal((h, w, 1), dtype=np.float32)   # float32 from the start: half the memory
    noise *= sigma
    return noise


def _gradient_v(h: int, w: int, top: tuple, bottom: tuple) -> np.ndarray:
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    return np.broadcast_to(np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t, (h, w, 3)).copy()


def _radial(h: int, w: int, cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return np.exp(-(((xx - cx * w) / (rx * w)) ** 2 + ((yy - cy * h) / (ry * h)) ** 2))[..., None]


# ---------------------------------------------------------------- backdrops

def _bg_white(w: int, h: int, rng) -> np.ndarray:
    return np.full((h, w, 3), 255, np.float32)


def _bg_studio(w: int, h: int, rng) -> np.ndarray:
    """Warm royal ivory-to-champagne seamless studio sweep."""
    sw, sh = _small(w, h)
    bg = _gradient_v(sh, sw, (249, 245, 238), (229, 220, 206))
    bg += _radial(sh, sw, 0.50, 0.34, 0.58, 0.46) * np.array([14, 12, 9], np.float32)
    horizon = np.clip((np.linspace(0, 1, sh, dtype=np.float32) - 0.68) / 0.32, 0, 1)[:, None, None]
    bg = bg * (1.0 - 0.06 * horizon) + np.array([255, 250, 240], np.float32) * 0.06 * horizon
    bg = _up(bg, w, h)
    bg += _grain(h, w, rng, 0.8)
    return bg


def _bg_macro(w: int, h: int, rng) -> np.ndarray:
    """Deep charcoal-velvet backdrop with subtle champagne rim light."""
    sw, sh = _small(w, h)
    bg = _gradient_v(sh, sw, (16, 15, 18), (30, 25, 27))
    bg += _radial(sh, sw, 0.5, 0.48, 0.48, 0.44) * np.array([38, 30, 20], np.float32)
    bg *= (1 - 0.38 * (1 - _radial(sh, sw, 0.5, 0.5, 0.92, 0.92)))
    bg = _up(bg, w, h)
    bg += _grain(h, w, rng, 1.1)
    return bg


def _bg_flatlay(w: int, h: int, rng) -> np.ndarray:
    """Calacatta ivory marble with subtle warm-grey veins and diagonal window light."""
    sw, sh = _small(w, h, 900)
    clouds = _fbm(sw, sh, rng, 5)
    warp = _fbm(sw, sh, rng, 4)
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    t = (xx / sw * 2.1 + yy / sh * 1.4) + 1.05 * warp
    veins = np.exp(-((np.sin(np.pi * t)) / 0.032) ** 2) * (0.14 + 0.86 * _fbm(sw, sh, rng, 3) ** 2)
    base = np.array([248, 245, 240], np.float32)
    bg = np.broadcast_to(base, (sh, sw, 3)).copy()
    bg -= clouds[..., None] * np.array([10, 10, 9], np.float32)
    bg = bg * (1 - veins[..., None] * 0.24) + np.array([172, 168, 162], np.float32) * veins[..., None] * 0.24
    diag = np.clip(1.0 - (xx / sw * 0.6 + yy / sh * 0.5), 0.0, 1.0)[..., None]
    bg += diag * np.array([8, 7, 5], np.float32)
    bg = _up(bg, w, h)
    bg += _grain(h, w, rng, 0.9)
    return bg


def _bg_showroom(w: int, h: int, rng) -> np.ndarray:
    """Royal deep emerald-obsidian boutique showcase with warm antique-gold bokeh."""
    sw, sh = _small(w, h)
    bg = _gradient_v(sh, sw, (11, 28, 24), (8, 16, 15))
    bg += _radial(sh, sw, 0.5, 0.38, 0.56, 0.46) * np.array([44, 34, 18], np.float32)
    layer = np.zeros((sh, sw, 3), np.float32)
    for _ in range(22):
        cx, cy = rng.uniform(0.05, 0.95) * sw, rng.uniform(0.05, 0.64) * sh
        r = int(rng.uniform(0.016, 0.055) * sw)
        col = np.array([255, 214, 138], np.float32) * rng.uniform(0.08, 0.22)
        tmp = np.zeros((sh, sw), np.float32)
        cv2.circle(tmp, (int(cx), int(cy)), r, 1.0, -1, cv2.LINE_AA)
        layer += cv2.GaussianBlur(tmp, (0, 0), max(1.5, r * 0.14))[..., None] * col
    bg += layer
    stage = np.clip((np.linspace(0, 1, sh, dtype=np.float32) - 0.72) / 0.28, 0, 1)[:, None, None]
    bg = bg * (1 - 0.42 * stage) + np.array([18, 12, 10], np.float32) * 0.35 * stage
    bg = _up(bg, w, h)
    bg += _grain(h, w, rng, 1.2)
    return bg


def _bg_wood(w: int, h: int, rng) -> np.ndarray:
    """Warm wooden table: vertical grain streaks on a honey-amber base."""
    sw, sh = _small(w, h)
    base = np.array([170, 110, 55], np.float32)
    bg = np.broadcast_to(base, (sh, sw, 3)).copy()
    for _ in range(6):
        y1 = int(rng.uniform(0, sh)); y2 = min(sh, y1 + int(rng.uniform(2, 12)))
        x1 = int(rng.uniform(0, sw)); x2 = min(sw, x1 + int(rng.uniform(60, 200)))
        stripe = np.zeros((sh, sw), np.float32)
        stripe[y1:y2, x1:x2] = rng.uniform(-30, 30)
        bg = bg + cv2.GaussianBlur(stripe, (0, 0), 3.0)[..., None]
    bg = _up(bg, w, h)
    bg += _grain(h, w, rng, 1.0)
    # subtle dark edge band like a table rim
    edge = np.linspace(0, 1, h)[:, None] * np.linspace(0, 1, w)[None, :]
    bg = bg * (1 - 0.12 * edge[..., None] * (1 - edge[..., None]))
    return bg


def _bg_marble(w: int, h: int, rng) -> np.ndarray:
    """Light marble: soft grey veins on white."""
    sw, sh = _small(w, h, 900)
    clouds = _fbm(sw, sh, rng, 5)
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    t = (xx / sw * 2.5 + yy / sh * 1.5) + 0.9 * _fbm(sw, sh, rng, 3)
    veins = np.exp(-(np.sin(np.pi * t) / 0.04) ** 2) * (0.12 + 0.88 * clouds ** 2)
    base = np.array([245, 245, 247], np.float32)
    bg = np.broadcast_to(base, (sh, sw, 3)).copy()
    bg -= clouds[..., None] * np.array([8, 8, 9], np.float32)
    bg = bg * (1 - veins[..., None] * 0.35) + np.array([190, 190, 200], np.float32) * veins[..., None] * 0.35
    bg = _up(bg, w, h)
    bg += _grain(h, w, rng, 0.8)
    return bg


def _bg_fabric(w: int, h: int, rng) -> np.ndarray:
    """Woven fabric texture: soft interlacing threads in cream/gold."""
    sw, sh = _small(w, h, 700)
    warp = _fbm(sw, sh, rng, 4)
    weft = _fbm(sw, sh, rng, 4)
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    pattern = 0.5 + 0.3 * np.sin(xx / sw * 8 * np.pi + warp * 0.5) * np.cos(yy / sh * 6 * np.pi + weft * 0.5)
    base = np.array([238, 228, 205], np.float32)
    bg = np.broadcast_to(base, (sh, sw, 3)).copy()
    bg += pattern[..., None] * np.array([12, 10, 6], np.float32)
    bg = _up(bg, w, h)
    bg += _grain(h, w, rng, 1.1)
    return bg


def _bg_festival(w: int, h: int, rng) -> np.ndarray:
    """Diwali/festival scene: warm deep red-gold with soft bokeh lights."""
    sw, sh = _small(w, h)
    bg = _gradient_v(sh, sw, (90, 20, 18), (40, 10, 6))
    bg += _radial(sh, sw, 0.5, 0.4, 0.5, 0.45) * np.array([60, 30, 10], np.float32)
    for _ in range(20):
        cx, cy = rng.uniform(0.05, 0.95) * sw, rng.uniform(0.05, 0.75) * sh
        r = int(rng.uniform(0.015, 0.05) * sw)
        col = np.array([255, 215, 120], np.float32) * rng.uniform(0.15, 0.4)
        tmp = np.zeros((sh, sw), np.float32)
        cv2.circle(tmp, (int(cx), int(cy)), r, 1.0, -1, cv2.LINE_AA)
        layer = cv2.GaussianBlur(tmp, (0, 0), max(1.5, r * 0.1))[..., None] * col
        bg += layer
    bg = _up(bg, w, h)
    bg += _grain(h, w, rng, 1.5)
    return bg


BACKDROPS = {"white": _bg_white, "studio": _bg_studio, "macro": _bg_macro, "flatlay": _bg_flatlay, "showroom": _bg_showroom, "wood": _bg_wood, "marble": _bg_marble, "fabric": _bg_fabric, "festival": _bg_festival}


# ---------------------------------------------------------------- approved photo backdrops

_PHOTO_TYPES = {".jpg", ".jpeg", ".png", ".webp"}


def backdrop_files(style: str) -> list[Path]:
    folder = settings.backgrounds_dir / style
    if style == "white" or not folder.is_dir():       # marketplaces ask for pure white
        return []
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in _PHOTO_TYPES)


def backdrop_signature(style: str) -> str:
    """Changes whenever a look's photos change, so an earlier render is not served again."""
    return "|".join(f"{p.name}:{p.stat().st_size}:{p.stat().st_mtime_ns}" for p in backdrop_files(style))


def _photo_backdrop(style: str, w: int, h: int) -> np.ndarray | None:
    """The readable photo whose shape is closest to the canvas, scaled to cover it and centre-cropped."""
    def misfit(path: Path) -> float:
        with Image.open(path) as img:
            pw, ph = img.size
            if img.getexif().get(0x0112, 1) >= 5:       # stored sideways
                pw, ph = ph, pw
        return abs(math.log((pw / ph) / (w / h)))

    ranked: list[tuple[float, str, Path]] = []
    for path in backdrop_files(style):
        try:
            ranked.append((misfit(path), path.name, path))
        except Exception as exc:  # noqa: BLE001 - one bad file must not stop the job
            log.warning("unreadable background %s: %s", path, exc)
    for _, _, path in sorted(ranked):
        try:
            with Image.open(path) as img:
                photo = ImageOps.exif_transpose(img).convert("RGB")
        except Exception as exc:  # noqa: BLE001
            log.warning("unreadable background %s: %s", path, exc)
            continue
        scale = max(w / photo.width, h / photo.height)
        size = (max(w, round(photo.width * scale)), max(h, round(photo.height * scale)))
        photo = photo.resize(size, Image.Resampling.LANCZOS)
        left, top = (photo.width - w) // 2, (photo.height - h) // 2
        return np.asarray(photo.crop((left, top, left + w, top + h)), np.float32).copy()
    return None


# ---------------------------------------------------------------- piece preparation

def _bbox(alpha: np.ndarray, pad: float = 0.015) -> tuple[int, int, int, int]:
    ys, xs = np.where(alpha > 0.04)
    h, w = alpha.shape
    px, py = int((xs.max() - xs.min()) * pad) + 2, int((ys.max() - ys.min()) * pad) + 2
    return max(0, xs.min() - px), max(0, ys.min() - py), min(w, xs.max() + px + 1), min(h, ys.max() + py + 1)


def _enhance_jewellery(colour: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Micro-contrast and sharpening inside the piece only. Lightness detail only: the metal and stone colours are the customer's."""
    u8 = np.clip(colour, 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(u8, cv2.COLOR_RGB2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.35, tileGridSize=(8, 8))
    l_clahe = clahe.apply(l_chan)
    l_out = np.clip(l_chan.astype(np.float32) * 0.78 + l_clahe.astype(np.float32) * 0.22, 0, 255).astype(np.uint8)
    enhanced = cv2.cvtColor(cv2.merge((l_out, a_chan, b_chan)), cv2.COLOR_LAB2RGB).astype(np.float32)

    blur = cv2.GaussianBlur(enhanced, (0, 0), 1.0)
    sharp = np.clip(enhanced + 0.38 * (enhanced - blur), 0, 255)
    return np.where((a > 0.04)[..., None], sharp, colour).astype(np.float32)


def _fit_piece(rgb: np.ndarray, alpha: np.ndarray, spec: dict, cw: int, ch: int):
    x0, y0, x1, y1 = _bbox(alpha)
    rgb, alpha = rgb[y0:y1, x0:x1], alpha[y0:y1, x0:x1]
    ph, pw = alpha.shape
    scale = min(cw * spec["fill"] / pw, ch * spec["fill"] / ph, MAX_UPSCALE * max(cw, ch) / REFERENCE_LONG)
    nw, nh = max(8, round(pw * scale)), max(8, round(ph * scale))
    interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_LANCZOS4
    pre = rgb.astype(np.float32) * alpha[..., None]                       # resize premultiplied: no dark/light fringes
    pre = cv2.resize(pre, (nw, nh), interpolation=interp)
    a = cv2.resize(alpha, (nw, nh), interpolation=cv2.INTER_LINEAR).clip(0, 1)
    colour = pre / np.maximum(a[..., None], 1e-3)
    colour = np.where(a[..., None] > 0.01, colour, 0).clip(0, 255)

    # Only lift genuinely under-exposed photos gently — never wash out rich gold or metallic depth.
    inside = a > 0.9
    if inside.sum() > 50:
        lum = (0.299 * colour[..., 0] + 0.587 * colour[..., 1] + 0.114 * colour[..., 2])[inside].mean()
        if lum < spec["lum"]:
            gain = float(np.clip(spec["lum"] / max(lum, 1.0), 1.0, spec["max_gain"]))
            colour = (colour * gain).clip(0, 255)

    colour = _enhance_jewellery(colour, a)
    return colour.astype(np.float32), a.astype(np.float32)


# ---------------------------------------------------------------- shadows and reflection

def _paste(layer: np.ndarray, patch: np.ndarray, x: int, y: int) -> None:
    """Max-merge a 2D patch into a 2D layer at (x, y), clipped to the layer."""
    h, w = layer.shape[:2]
    ph, pw = patch.shape[:2]
    xa, ya, xb, yb = max(0, x), max(0, y), min(w, x + pw), min(h, y + ph)
    if xa < xb and ya < yb:
        layer[ya:yb, xa:xb] = np.maximum(layer[ya:yb, xa:xb], patch[ya - y:yb - y, xa - x:xb - x])


def _blur(a: np.ndarray, sigma: float) -> np.ndarray:
    return cv2.GaussianBlur(a, (0, 0), max(0.5, sigma))


def _shadow_standing(alpha_full: np.ndarray, a_piece: np.ndarray, x: int, y: int,
                     ambient_strength: float = 0.0, contact_strength: float = 0.24) -> np.ndarray:
    """Tight, grounded contact shadow right beneath the piece base (optional ambient only for non-white backdrops)."""
    ch, cw = alpha_full.shape
    ph, pw = a_piece.shape
    sq_h = max(4, int(ph * 0.055))
    contact = np.zeros_like(alpha_full)
    foot = a_piece[max(0, int(ph * 0.80)):, :]
    if foot.shape[0] >= 2 and float(foot.max()) > 0.1:
        sq = cv2.resize(foot, (pw, sq_h), interpolation=cv2.INTER_AREA)
        _paste(contact, sq, x, y + ph - int(sq_h * 0.45))
    contact = _blur(contact, cw * 0.008) * contact_strength
    if ambient_strength > 0.0:
        ambient = np.roll(_blur(alpha_full, cw * 0.022), int(ch * 0.010), axis=0) * ambient_strength
        return np.clip(np.maximum(contact, ambient), 0, 0.55)
    return np.clip(contact, 0, 0.40)


def _shadow_lying(alpha_full: np.ndarray, strength: float = 0.22) -> np.ndarray:
    """Soft natural shadow of a piece lying flat or hanging gently."""
    ch, cw = alpha_full.shape
    off = np.roll(np.roll(alpha_full, int(ch * 0.010), axis=0), int(cw * 0.006), axis=1)
    return np.clip(_blur(off, cw * 0.008) * strength + _blur(off, cw * 0.0025) * (strength * 0.35), 0, 0.45)


def _reflection(colour: np.ndarray, a: np.ndarray, strength: float, height_ratio: float = 0.28) -> tuple[np.ndarray, np.ndarray]:
    ph = a.shape[0]
    rh = max(8, int(ph * height_ratio))
    rc = colour[::-1][:rh]
    fade = np.linspace(1.0, 0.0, rh, dtype=np.float32) ** 1.6
    ra = a[::-1][:rh] * (strength * fade[:, None])
    return rc, _blur(ra, 1.2)


# ---------------------------------------------------------------- public

def compose(rgb: np.ndarray, alpha: np.ndarray, style: str, ratio_w: int, ratio_h: int,
            jewellery_type: str | None = None, long_side: int = CANVAS_LONG) -> np.ndarray:
    """rgb: HxWx3 uint8 (decontaminated piece), alpha: HxW float 0..1. Returns the finished scene as HxWx3 uint8."""
    if style not in BACKDROPS:
        raise ValueError(f"cut-out does not support the '{style}' look")
    spec = SPEC[style]
    cw, ch = canvas_size(ratio_w, ratio_h, long_side)
    rng = np.random.default_rng(CUTOUT_STYLES.index(style) + 1)   # fixed seed: the same look always has the same backdrop
    is_hanging = bool(jewellery_type and jewellery_type in _HANGING_TYPES)

    colour, a = _fit_piece(rgb, alpha, spec, cw, ch)
    ph, pw = a.shape
    x = (cw - pw) // 2
    y = int(ch * spec["cy"] - ph / 2)
    y = int(np.clip(y, int(ch * 0.02), max(int(ch * 0.02), ch - ph - int(ch * 0.02))))

    alpha_full = np.zeros((ch, cw), np.float32)
    _paste(alpha_full, a, x, y)

    bg = _photo_backdrop(style, cw, ch)
    if bg is None:
        bg = BACKDROPS[style](cw, ch, rng).astype(np.float32)

    shadow = None
    if style == "white":
        if is_hanging:
            shadow = _shadow_lying(alpha_full, strength=0.14)
        else:
            shadow = _shadow_standing(alpha_full, a, x, y, ambient_strength=0.0, contact_strength=0.18)
    elif style in ("studio", "showroom"):
        shadow = _shadow_standing(alpha_full, a, x, y, ambient_strength=0.08 if style == "studio" else 0.14,
                                  contact_strength=0.28)
    elif style in ("flatlay", "marble", "wood", "fabric"):
        shadow = _shadow_lying(alpha_full, strength=0.24)
    if shadow is not None:
        if style == "white":
            tint = np.array([110, 110, 115], np.float32)
            s = shadow[..., None]
        elif style == "showroom":
            tint = np.array([6, 10, 8], np.float32)
            s = shadow[..., None]
        else:
            tint = np.array([46, 40, 34], np.float32)
            s = shadow[..., None] * 0.85
        bg *= 1 - s                                     # in place, one channel at a time: the canvas is large
        for c in range(3):
            bg[..., c] += tint[c] * s[..., 0]

    if style == "white" and not is_hanging:
        rc, ra = _reflection(colour, a, strength=0.13, height_ratio=0.22)
        yy = y + ph
        rh = min(rc.shape[0], ch - yy)
        if rh > 0:
            sl = (slice(yy, yy + rh), slice(x, x + pw))
            bg[sl] = bg[sl] * (1 - ra[:rh, :, None]) + rc[:rh] * ra[:rh, :, None]
    elif style in ("studio", "showroom"):
        rc, ra = _reflection(colour, a, strength=0.20 if style == "studio" else 0.16, height_ratio=0.30)
        yy = y + ph
        rh = min(rc.shape[0], ch - yy)
        if rh > 0:
            sl = (slice(yy, yy + rh), slice(x, x + pw))
            bg[sl] = bg[sl] * (1 - ra[:rh, :, None]) + rc[:rh] * ra[:rh, :, None]

    out = bg
    ya, yb, xa, xb = max(0, y), min(ch, y + ph), max(0, x), min(cw, x + pw)
    sub_a = a[ya - y:yb - y, xa - x:xb - x][..., None]
    sub_c = colour[ya - y:yb - y, xa - x:xb - x]
    out[ya:yb, xa:xb] = out[ya:yb, xa:xb] * (1 - sub_a) + sub_c * sub_a
    return np.clip(out, 0, 255).astype(np.uint8)
