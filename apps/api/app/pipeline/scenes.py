"""Place the cut-out piece into a finished scene: backdrop, soft shadow, reflection.

Everything here is procedural (no stock images, no AI): the backdrops are drawn with numpy/OpenCV, and the jewellery
pixels are the customer's own. That is what makes the cut-out route free to run and perfectly faithful.

Looks supported: white (marketplace), studio, macro, flatlay, showroom, wood, marble, fabric, festival. Looks with a person need the AI renderer.
"""
from __future__ import annotations

import cv2
import numpy as np

CUTOUT_STYLES = ("white", "studio", "macro", "flatlay", "showroom", "wood", "marble", "fabric", "festival")
CANVAS_LONG = 2400
MAX_UPSCALE = 2.6

#   fill: share of the canvas the piece may use     cy: vertical centre of the piece     lum: target brightness of the piece
SPEC = {
    "white":    {"fill": 0.72, "cy": 0.47, "lum": 150, "max_gain": 1.30},
    "studio":   {"fill": 0.68, "cy": 0.46, "lum": 150, "max_gain": 1.30},
    "macro":    {"fill": 0.90, "cy": 0.50, "lum": 138, "max_gain": 1.15},
    "flatlay":  {"fill": 0.64, "cy": 0.50, "lum": 150, "max_gain": 1.25},
    "showroom": {"fill": 0.62, "cy": 0.45, "lum": 140, "max_gain": 1.15},
    "wood":     {"fill": 0.60, "cy": 0.48, "lum": 130, "max_gain": 1.20},
    "marble":   {"fill": 0.58, "cy": 0.46, "lum": 145, "max_gain": 1.25},
    "fabric":   {"fill": 0.55, "cy": 0.49, "lum": 135, "max_gain": 1.20},
    "festival": {"fill": 0.65, "cy": 0.44, "lum": 140, "max_gain": 1.35},
}


def canvas_size(ratio_w: int, ratio_h: int) -> tuple[int, int]:
    if ratio_w >= ratio_h:
        return CANVAS_LONG, round(CANVAS_LONG * ratio_h / ratio_w)
    return round(CANVAS_LONG * ratio_w / ratio_h), CANVAS_LONG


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
    return rng.normal(0, sigma, (h, w, 1)).astype(np.float32)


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
    sw, sh = _small(w, h)
    bg = _gradient_v(sh, sw, (238, 235, 231), (212, 207, 200))
    bg += _radial(sh, sw, 0.5, 0.35, 0.55, 0.45) * 14
    bg = _up(bg, w, h)
    return bg + _grain(h, w, rng, 1.2)


def _bg_macro(w: int, h: int, rng) -> np.ndarray:
    sw, sh = _small(w, h)
    bg = _gradient_v(sh, sw, (22, 19, 22), (40, 33, 37))
    bg += _radial(sh, sw, 0.5, 0.5, 0.5, 0.45) * np.array([34, 26, 22], np.float32)   # warm pool of light behind the piece
    bg *= (1 - 0.35 * (1 - _radial(sh, sw, 0.5, 0.5, 0.95, 0.95)))                      # vignette
    bg = _up(bg, w, h)
    return bg + _grain(h, w, rng, 1.6)


def _bg_flatlay(w: int, h: int, rng) -> np.ndarray:
    """Light marble: soft clouds plus a few thin grey veins."""
    sw, sh = _small(w, h, 900)
    clouds = _fbm(sw, sh, rng, 5)
    warp = _fbm(sw, sh, rng, 4)
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    t = (xx / sw * 2.0 + yy / sh * 1.3) + 1.1 * warp
    veins = np.exp(-((np.sin(np.pi * t)) / 0.035) ** 2) * (0.15 + 0.85 * _fbm(sw, sh, rng, 3) ** 2)
    base = np.array([240, 237, 232], np.float32)
    bg = np.broadcast_to(base, (sh, sw, 3)).copy()
    bg -= clouds[..., None] * np.array([13, 13, 12], np.float32)
    bg = bg * (1 - veins[..., None] * 0.28) + np.array([150, 154, 163], np.float32) * veins[..., None] * 0.28
    bg += _radial(sh, sw, 0.35, 0.25, 0.7, 0.6) * 8
    return _up(bg, w, h) + _grain(h, w, rng, 1.4)


def _bg_showroom(w: int, h: int, rng) -> np.ndarray:
    sw, sh = _small(w, h)
    bg = _gradient_v(sh, sw, (46, 32, 22), (24, 17, 13))
    bg += _radial(sh, sw, 0.5, 0.40, 0.6, 0.5) * np.array([46, 32, 18], np.float32)
    layer = np.zeros((sh, sw, 3), np.float32)
    for _ in range(26):                                                                 # out-of-focus showcase lights
        cx, cy = rng.uniform(0.04, 0.96) * sw, rng.uniform(0.04, 0.66) * sh
        r = int(rng.uniform(0.018, 0.06) * sw)
        col = np.array([255, 205, 130], np.float32) * rng.uniform(0.10, 0.26)
        tmp = np.zeros((sh, sw), np.float32)
        cv2.circle(tmp, (int(cx), int(cy)), r, 1.0, -1, cv2.LINE_AA)
        layer += cv2.GaussianBlur(tmp, (0, 0), max(1.5, r * 0.12))[..., None] * col
    bg += layer
    stage = np.clip((np.linspace(0, 1, sh, dtype=np.float32) - 0.74) / 0.26, 0, 1)[:, None, None]
    bg = bg * (1 - 0.45 * stage) + np.array([70, 20, 32], np.float32) * 0.18 * stage   # deep wine velvet at the base
    return _up(bg, w, h) + _grain(h, w, rng, 1.8)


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
    veins = np.exp(-((np.sin(np.pi * (xx / sw * 2.0 + yy / sh * 1.3) if False else 0)) ** 2) * 0) if False else None
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    t = (xx / sw * 2.5 + yy / sh * 1.5) + 0.9 * _fbm(sw, sh, rng, 3)
    veins = np.exp(-(np.sin(np.pi * t) / 0.04) ** 2) * (0.12 + 0.88 * clouds ** 2)
    base = np.array([245, 245, 247], np.float32)
    bg = np.broadcast_to(base, (sh, sw, 3)).copy()
    bg -= clouds[..., None] * np.array([8, 8, 9], np.float32)
    bg = bg * (1 - veins[..., None] * 0.35) + np.array([190, 190, 200], np.float32) * veins[..., None] * 0.35
    bg = _up(bg, w, h)
    return bg + _grain(h, w, rng, 0.8)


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
    return bg + _grain(h, w, rng, 1.1)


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
    return bg + _grain(h, w, rng, 1.5)


BACKDROPS = {"white": _bg_white, "studio": _bg_studio, "macro": _bg_macro, "flatlay": _bg_flatlay, "showroom": _bg_showroom, "wood": _bg_wood, "marble": _bg_marble, "fabric": _bg_fabric, "festival": _bg_festival}


# ---------------------------------------------------------------- piece preparation

def _bbox(alpha: np.ndarray, pad: float = 0.015) -> tuple[int, int, int, int]:
    ys, xs = np.where(alpha > 0.04)
    h, w = alpha.shape
    px, py = int((xs.max() - xs.min()) * pad) + 2, int((ys.max() - ys.min()) * pad) + 2
    return max(0, xs.min() - px), max(0, ys.min() - py), min(w, xs.max() + px + 1), min(h, ys.max() + py + 1)


def _fit_piece(rgb: np.ndarray, alpha: np.ndarray, spec: dict, cw: int, ch: int):
    x0, y0, x1, y1 = _bbox(alpha)
    rgb, alpha = rgb[y0:y1, x0:x1], alpha[y0:y1, x0:x1]
    ph, pw = alpha.shape
    scale = min(cw * spec["fill"] / pw, ch * spec["fill"] / ph, MAX_UPSCALE)
    nw, nh = max(8, round(pw * scale)), max(8, round(ph * scale))
    interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_LANCZOS4
    pre = rgb.astype(np.float32) * alpha[..., None]                       # resize premultiplied: no dark/light fringes
    pre = cv2.resize(pre, (nw, nh), interpolation=interp)
    a = cv2.resize(alpha, (nw, nh), interpolation=cv2.INTER_LINEAR).clip(0, 1)
    colour = pre / np.maximum(a[..., None], 1e-3)
    colour = np.where(a[..., None] > 0.01, colour, 0).clip(0, 255)

    inside = a > 0.9                                                      # brightness: one gain for all channels keeps colours true
    if inside.sum() > 50:
        lum = (0.299 * colour[..., 0] + 0.587 * colour[..., 1] + 0.114 * colour[..., 2])[inside].mean()
        gain = float(np.clip(spec["lum"] / max(lum, 1.0), 0.85, spec["max_gain"]))
        colour = (colour * gain).clip(0, 255)
    if scale > 1.05:                                                      # undo the softness of enlarging
        blur = cv2.GaussianBlur(colour, (0, 0), 1.4)
        colour = (colour + 0.55 * (colour - blur)).clip(0, 255)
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


def _shadow_standing(alpha_full: np.ndarray, a_piece: np.ndarray, x: int, y: int, ambient_strength: float = 0.20) -> np.ndarray:
    """A soft contact shadow under the piece plus a faint ambient shadow, as on a studio table."""
    ch, cw = alpha_full.shape
    ph, pw = a_piece.shape
    sq_h = max(6, int(ph * 0.10))
    contact = np.zeros_like(alpha_full)
    sq = cv2.resize(a_piece, (pw, sq_h), interpolation=cv2.INTER_AREA)
    _paste(contact, sq, x, y + ph - int(sq_h * 0.55))
    contact = _blur(contact, cw * 0.012) * 0.55
    ambient = np.roll(_blur(alpha_full, cw * 0.028), int(ch * 0.012), axis=0) * ambient_strength
    return np.clip(np.maximum(contact, ambient), 0, 0.6)


def _shadow_lying(alpha_full: np.ndarray) -> np.ndarray:
    """Shadow of something lying on a surface: close, offset down and to the right."""
    ch, cw = alpha_full.shape
    off = np.roll(np.roll(alpha_full, int(ch * 0.014), axis=0), int(cw * 0.009), axis=1)
    return np.clip(_blur(off, cw * 0.007) * 0.42 + _blur(off, cw * 0.0025) * 0.22, 0, 0.6)


def _reflection(colour: np.ndarray, a: np.ndarray, strength: float) -> tuple[np.ndarray, np.ndarray]:
    ph = a.shape[0]
    rh = max(8, int(ph * 0.34))
    rc = colour[::-1][:rh]
    ra = a[::-1][:rh] * np.linspace(strength, 0, rh, dtype=np.float32)[:, None]
    return rc, _blur(ra, 1.5)


# ---------------------------------------------------------------- public

def compose(rgb: np.ndarray, alpha: np.ndarray, style: str, ratio_w: int, ratio_h: int) -> np.ndarray:
    """rgb: HxWx3 uint8 (decontaminated piece), alpha: HxW float 0..1. Returns the finished scene as HxWx3 uint8."""
    if style not in BACKDROPS:
        raise ValueError(f"cut-out does not support the '{style}' look")
    spec = SPEC[style]
    cw, ch = canvas_size(ratio_w, ratio_h)
    rng = np.random.default_rng(CUTOUT_STYLES.index(style) + 1)   # fixed seed: the same look always has the same backdrop

    colour, a = _fit_piece(rgb, alpha, spec, cw, ch)
    ph, pw = a.shape
    x = (cw - pw) // 2
    y = int(ch * spec["cy"] - ph / 2)
    y = int(np.clip(y, int(ch * 0.02), max(int(ch * 0.02), ch - ph - int(ch * 0.02))))

    alpha_full = np.zeros((ch, cw), np.float32)
    _paste(alpha_full, a, x, y)

    bg = BACKDROPS[style](cw, ch, rng).astype(np.float32)

    shadow = None
    if style in ("white", "studio", "showroom"):
        shadow = _shadow_standing(alpha_full, a, x, y, 0.08 if style == "white" else 0.20)
    elif style == "flatlay":
        shadow = _shadow_lying(alpha_full)
    if shadow is not None:
        tint = np.array([40, 34, 30], np.float32) if style != "showroom" else np.array([8, 5, 3], np.float32)
        s = shadow[..., None] * (0.85 if style != "showroom" else 1.0)
        bg = bg * (1 - s) + tint * s

    if style in ("studio", "showroom"):
        rc, ra = _reflection(colour, a, 0.20 if style == "studio" else 0.14)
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
