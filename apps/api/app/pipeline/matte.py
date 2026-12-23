"""Separate the jewellery from its background: returns an alpha matte (0 = background, 1 = piece).

Two backends, best available first:
  1. an ONNX salient-object model (IS-Net "general use"), if the file is present (see scripts/get_cutout_model.py)
  2. a model-free fallback: OpenCV GrabCut seeded from the colour of the photo's border

Either way the result is refined against the full-resolution photo with a guided filter, so fine edges (chains, claws,
filigree) follow the real pixels instead of the low-resolution mask. Nothing here invents pixels: the piece in the
final photo is always the customer's own photo.
"""
from __future__ import annotations

import logging
import threading
from pathlib import Path

import cv2
import numpy as np

log = logging.getLogger("matte")


class MatteError(RuntimeError):
    """The piece could not be separated reliably. `message` is safe to show to the customer."""


# ---------------------------------------------------------------- model backend

_session = None
_session_path: str | None = None
_session_lock = threading.Lock()


def model_available(path: Path | str | None) -> bool:
    return bool(path) and Path(path).is_file()


def _get_session(path: Path | str):
    global _session, _session_path
    with _session_lock:
        if _session is None or _session_path != str(path):
            import onnxruntime as ort

            opts = ort.SessionOptions()
            opts.intra_op_num_threads = 4
            _session = ort.InferenceSession(str(path), sess_options=opts, providers=["CPUExecutionProvider"])
            _session_path = str(path)
        return _session


def _model_matte(rgb: np.ndarray, model_path: Path | str) -> np.ndarray:
    sess = _get_session(model_path)
    size = 1024
    small = cv2.resize(rgb, (size, size), interpolation=cv2.INTER_AREA).astype(np.float32)
    small /= max(float(small.max()), 1.0)
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    x = ((small - mean) / 1.0).transpose(2, 0, 1)[None].astype(np.float32)
    out = sess.run(None, {sess.get_inputs()[0].name: x})[0][0, 0]
    lo, hi = float(out.min()), float(out.max())
    out = (out - lo) / max(hi - lo, 1e-6)
    return cv2.resize(out.astype(np.float32), (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1)


# ---------------------------------------------------------------- model-free backend

def _border_colours(lab: np.ndarray) -> np.ndarray:
    """Dominant background colours, sampled from a thin frame around the photo."""
    h, w = lab.shape[:2]
    b = max(4, int(min(h, w) * 0.05))
    border = np.concatenate([lab[:b].reshape(-1, 3), lab[-b:].reshape(-1, 3), lab[:, :b].reshape(-1, 3), lab[:, -b:].reshape(-1, 3)])
    if len(border) > 6000:
        border = border[np.random.default_rng(0).choice(len(border), 6000, replace=False)]
    k = 3
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centres = cv2.kmeans(border.astype(np.float32), k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(labels.ravel(), minlength=k) / len(labels)
    keep = centres[share >= 0.08]
    return keep if len(keep) else centres


def _grabcut_matte(rgb: np.ndarray) -> np.ndarray:
    h, w = rgb.shape[:2]
    scale = min(1.0, 720 / max(h, w))
    small = cv2.resize(rgb, (max(32, int(w * scale)), max(32, int(h * scale))), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 1.0)
    sh, sw = small.shape[:2]
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB).astype(np.float32)

    bg = _border_colours(lab)
    dist = np.min(np.stack([np.linalg.norm(lab - c, axis=2) for c in bg]), axis=0)
    d8 = np.clip(dist / max(float(np.percentile(dist, 99.5)), 1.0) * 255, 0, 255).astype(np.uint8)
    otsu, _ = cv2.threshold(d8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    otsu = float(np.clip(otsu, 18, 140))

    mask = np.full((sh, sw), cv2.GC_PR_BGD, np.uint8)
    mask[d8 > otsu * 0.8] = cv2.GC_PR_FGD
    mask[d8 < otsu * 0.45] = cv2.GC_BGD
    mask[d8 > otsu * 1.9] = cv2.GC_FGD
    edge = max(2, int(min(sh, sw) * 0.02))
    mask[:edge] = mask[-edge:] = cv2.GC_BGD
    mask[:, :edge] = mask[:, -edge:] = cv2.GC_BGD
    if not np.any(mask == cv2.GC_FGD):
        mask[d8 > otsu] = cv2.GC_FGD

    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(cv2.cvtColor(small, cv2.COLOR_RGB2BGR), mask, None, bgd, fgd, 4, cv2.GC_INIT_WITH_MASK)
    except cv2.error as exc:  # e.g. no foreground seeds at all
        raise MatteError("We could not find the piece in this photo. Try a photo on a plainer background.") from exc
    fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)

    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    if n <= 1:
        raise MatteError("We could not find the piece in this photo. Try a photo on a plainer background.")
    areas = stats[1:, cv2.CC_STAT_AREA]
    keep = [i + 1 for i, a in enumerate(areas) if a >= max(areas) * 0.03]  # a set has several pieces: keep them all
    fg = np.isin(labels, keep).astype(np.uint8) * 255

    # A bright highlight can be mistaken for background and leave a hole inside solid metal. Fill a small enclosed hole
    # only when solid piece surrounds it all the way round; real openings (rings, lattice, chain loops) have gaps around them.
    inv = 255 - fg
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(inv, connectivity=4)
    fg_area = float((fg > 0).sum())
    solid = fg > 0
    for i in range(1, n2):
        x, y, ww, hh, a = st2[i]
        if x == 0 or y == 0 or x + ww >= sw or y + hh >= sh:
            continue                                   # touches the photo edge: that is the real background
        if a > fg_area * 0.006 and a > sh * sw * 0.0015:
            continue
        hole = (lab2 == i).astype(np.uint8)
        k = int(np.sqrt(a / np.pi) * 1.2) + 2
        ring = cv2.dilate(hole, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))) > 0
        ring &= hole == 0
        if ring.any() and solid[ring].mean() > 0.93:
            fg[hole > 0] = 255

    soft = cv2.GaussianBlur(fg.astype(np.float32) / 255.0, (0, 0), 1.2)
    return cv2.resize(soft, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)


# ---------------------------------------------------------------- refinement + public entry

def _refine(rgb: np.ndarray, alpha: np.ndarray, lo: float = 0.12, hi: float = 0.88) -> np.ndarray:
    """Make the edge follow the real photo tightly: fine guided filter + gentle S-curve for crisp metal/stone edges."""
    h, w = alpha.shape
    radius = max(3, int(max(h, w) * 0.0025))
    try:
        guided = cv2.ximgproc.guidedFilter(guide=rgb, src=alpha.astype(np.float32), radius=radius, eps=5e-4)
    except (AttributeError, cv2.error):  # opencv-contrib not installed
        guided = cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), max(0.8, radius / 3))
    a = np.clip((guided - lo) / (hi - lo), 0, 1)
    return (a * a * (3 - 2 * a)).astype(np.float32)


def _decontaminate(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """Replace edge colours (a mix of piece and old background) by the colour of the piece just inside the edge."""
    a = alpha.astype(np.float32)
    k = max(5, int(max(a.shape) * 0.005) | 1)
    inner = (a > 0.94).astype(np.float32)
    den = cv2.blur(inner, (k, k))
    band = (a > 0.02) & (a < 0.95) & (den > 0.03)
    out = rgb.copy()
    for c in range(3):   # one channel at a time: all three as floating point take over a gigabyte on a large photo
        num = cv2.blur(rgb[..., c].astype(np.float32) * inner, (k, k))
        out[..., c][band] = np.clip(num[band] / np.maximum(den[band], 1e-4), 0, 255).astype(np.uint8)
    return out


EDGE_AGREEMENT_MIN = 0.90
EDGE_CHECK_SIDE = 2048   # the outline check counts pixels, and its thresholds were measured at this size or below

# Per-jewellery-type matte tuning: delicate chains & filigree use a lower floor so shiny links aren't erased.
MATTE_CONFIG: dict[str, dict] = {
    "necklace":     {"edge_agreement_min": 0.86, "lo": 0.14, "hi": 0.86, "cover_min": 0.006},
    "necklace_set": {"edge_agreement_min": 0.85, "lo": 0.14, "hi": 0.86, "cover_min": 0.008},
    "earrings":     {"edge_agreement_min": 0.84, "lo": 0.16, "hi": 0.88, "cover_min": 0.006},
    "ring":         {"edge_agreement_min": 0.88, "lo": 0.24, "hi": 0.86, "cover_min": 0.010},
    "bangles":      {"edge_agreement_min": 0.86, "lo": 0.22, "hi": 0.86, "cover_min": 0.009},
    "bracelet":     {"edge_agreement_min": 0.86, "lo": 0.18, "hi": 0.86, "cover_min": 0.008},
    "pendant":      {"edge_agreement_min": 0.87, "lo": 0.14, "hi": 0.86, "cover_min": 0.006},
    "anklet":       {"edge_agreement_min": 0.84, "lo": 0.16, "hi": 0.88, "cover_min": 0.006},
    "maang_tikka":  {"edge_agreement_min": 0.84, "lo": 0.16, "hi": 0.88, "cover_min": 0.006},
    "nose_ring":    {"edge_agreement_min": 0.84, "lo": 0.16, "hi": 0.88, "cover_min": 0.006},
}


def _config_for(jewellery_type: str | None) -> dict:
    if jewellery_type and jewellery_type in MATTE_CONFIG:
        return MATTE_CONFIG[jewellery_type]
    return {"edge_agreement_min": EDGE_AGREEMENT_MIN, "lo": 0.35, "hi": 0.90, "cover_min": 0.01}


def _edge_fg_box(rgb: np.ndarray) -> tuple[int, int, int, int] | None:
    """Fast model-free foreground bounding box using border colour distance."""
    h, w = rgb.shape[:2]
    scale = min(1.0, 512 / max(h, w))
    small = cv2.resize(rgb, (max(32, int(w * scale)), max(32, int(h * scale))), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(cv2.GaussianBlur(small, (0, 0), 1.0), cv2.COLOR_RGB2LAB).astype(np.float32)
    bg = _border_colours(lab)
    dist = np.min(np.stack([np.linalg.norm(lab - c, axis=2) for c in bg]), axis=0)
    d8 = np.clip(dist / max(float(np.percentile(dist, 99.5)), 1.0) * 255, 0, 255).astype(np.uint8)
    otsu, _ = cv2.threshold(d8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    fg = (d8 > max(float(otsu) * 0.9, 16.0)).astype(np.uint8) * 255
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    ys, xs = np.where(fg > 0)
    if len(xs) < 20:
        return None
    inv = 1.0 / scale
    return int(xs.min() * inv), int(ys.min() * inv), int((xs.max() + 1) * inv), int((ys.max() + 1) * inv)


def estimate_roi_box(rgb: np.ndarray, model_path: Path | str | None = None, pad: float = 0.22) -> tuple[int, int, int, int] | None:
    """Return a padded (x0, y0, x1, y1) crop around the main piece when it occupies a smaller sub-region.

    Returns None when the piece already fills most of the frame or no confident region is found.
    """
    h, w = rgb.shape[:2]
    box: tuple[int, int, int, int] | None = None
    if model_available(model_path):
        try:
            raw = _model_matte(rgb, model_path)
            ys, xs = np.where(raw > 0.45)
            if len(xs) >= 100:
                box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        except Exception as exc:  # noqa: BLE001
            log.warning("roi matte failed (%s)", exc)
    if box is None:
        box = _edge_fg_box(rgb)
    if box is None:
        return None
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    if bw < 60 or bh < 60:
        return None
    area_ratio = (bw * bh) / float(w * h)
    # Only crop when the subject is meaningfully smaller than the full frame (avoids pointless re-crops).
    if area_ratio > 0.68 or area_ratio < 0.01:
        return None
    px, py = int(bw * pad), int(bh * pad)
    cx0, cy0 = max(0, x0 - px), max(0, y0 - py)
    cx1, cy1 = min(w, x1 + px), min(h, y1 + py)
    if (cx1 - cx0) < 320 or (cy1 - cy0) < 320:
        # Expand around centre to keep enough resolution for the AI model.
        mx, my = (cx0 + cx1) // 2, (cy0 + cy1) // 2
        half_w, half_h = max(180, (cx1 - cx0) // 2), max(180, (cy1 - cy0) // 2)
        cx0, cx1 = max(0, mx - half_w), min(w, mx + half_w)
        cy0, cy1 = max(0, my - half_h), min(h, my + half_h)
    return cx0, cy0, cx1, cy1


def edge_agreement(rgb: np.ndarray, alpha: np.ndarray) -> float:
    """Share of the cut-out's outline that sits on a real edge in the photo (0..1).

    A trustworthy cut follows visible edges (metal against background). A confused one cuts through smooth areas such as a
    bust, a face or soft-focus backdrop. Measured on 40 marketplace photos: good cuts score 0.96-1.00, confused ones 0.66-0.83.
    """
    scale = EDGE_CHECK_SIDE / max(rgb.shape[:2])
    if scale < 1:
        size = (round(rgb.shape[1] * scale), round(rgb.shape[0] * scale))
        rgb = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
        alpha = cv2.resize(alpha, size, interpolation=cv2.INTER_AREA)
    gray = cv2.GaussianBlur(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 1.0)
    mag = np.hypot(cv2.Sobel(gray, cv2.CV_32F, 1, 0), cv2.Sobel(gray, cv2.CV_32F, 0, 1)) / 4.0
    outline = cv2.morphologyEx((alpha > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    if not outline.any():
        return 0.0
    near = cv2.dilate(mag, np.ones((7, 7), np.uint8))   # allow a few pixels of slack
    return float((near[outline] > 10).mean())


def extract(rgb: np.ndarray, model_path: Path | str | None = None, allow_fallback: bool = False,
            jewellery_type: str | None = None) -> tuple[np.ndarray, np.ndarray, str]:
    """Return (rgb_clean, alpha, backend) for an HxWx3 uint8 RGB photo. Raises MatteError when the result is not trustworthy.

    Without the model file, the model-free fallback is used only when `allow_fallback` is True: it is fine for coloured pieces on a
    plain backdrop but misses white metal on white and fails on busts and models, so it is off by default.
    """
    cfg = _config_for(jewellery_type)
    raw = None
    backend = ""
    if model_available(model_path):
        try:
            raw, backend = _model_matte(rgb, model_path), "model"
        except Exception as exc:  # noqa: BLE001 - a broken model file must not take the service down
            log.warning("matte model failed (%s)", exc)
    if raw is None:
        if not allow_fallback:
            raise MatteError("The cut-out renderer is not set up yet (the matting model is missing).")
        raw, backend = _grabcut_matte(rgb), "grabcut"

    # the model leaves faint low-confidence wisps around the piece; cut them harder than the model-free matte
    lo, hi = cfg["lo"], cfg["hi"]
    alpha = _refine(rgb, raw, lo, hi) if backend == "model" else _refine(rgb, raw)
    if backend == "model":
        # Remove tiny isolated low-confidence dust specks left around thin chains.
        solid = (alpha > 0.25).astype(np.uint8)
        n_cc, cc_labels, cc_stats, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
        if n_cc > 1:
            min_px = max(35, int(alpha.shape[0] * alpha.shape[1] * 0.00018))
            keep_mask = np.zeros_like(solid, dtype=bool)
            for idx in range(1, n_cc):
                if cc_stats[idx, cv2.CC_STAT_AREA] >= min_px:
                    keep_mask |= (cc_labels == idx)
            if keep_mask.any():
                # Dilate slightly so soft anti-aliased edges around real pieces are preserved.
                keep_dil = cv2.dilate(keep_mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0
                alpha = np.where(keep_dil, alpha, 0.0).astype(np.float32)
    coverage = float(alpha.mean())
    if coverage < cfg["cover_min"]:
        raise MatteError("We could not find the piece in this photo. Try a sharper photo with the piece clearly visible.")
    h, w = alpha.shape
    ring = np.concatenate([alpha[0], alpha[-1], alpha[:, 0], alpha[:, -1]])
    ring_touch = float((ring > 0.5).mean())
    if coverage > 0.93 or float(ring.mean()) > 0.5 or (backend == "model" and (coverage > 0.78 or ring_touch > 0.35)):
        raise MatteError("The piece blends into a busy background or display stand in this photo. "
                         "Try a plainer surface, or switch on the AI renderer.")
    if backend == "grabcut" and edge_agreement(rgb, alpha) < cfg["edge_agreement_min"]:
        raise MatteError("This photo is too busy for the free clean-background look (the piece sits on a bust, a model or a "
                         "patterned surface). Try a photo on a plain background, or use an AI look.")
    return _decontaminate(rgb, alpha), alpha, backend
