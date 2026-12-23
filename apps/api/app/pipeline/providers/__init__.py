from __future__ import annotations

import threading
from datetime import datetime, timezone

from ...config import settings
from .base import ImageProvider, ProviderError  # noqa: F401
from .cutout import CutoutProvider
from .fal import FalProvider
from .gemini import GeminiProvider
from .mock import MockProvider

_REGISTRY: dict[str, ImageProvider] = {
    "mock": MockProvider(),
    "cutout": CutoutProvider(),
    "gemini": GeminiProvider(),
    "fal": FalProvider(),
}

# Last outcome per provider, surfaced in the admin overview so a bad key or model name is obvious.
_health: dict[str, dict] = {}
_health_lock = threading.Lock()


def record(name: str, ok: bool, message: str = "") -> None:
    with _health_lock:
        entry = _health.setdefault(name, {"ok": 0, "failed": 0, "last_error": None, "last_error_at": None, "last_ok_at": None})
        now = datetime.now(timezone.utc).isoformat()
        if ok:
            entry["ok"] += 1
            entry["last_ok_at"] = now
        else:
            entry["failed"] += 1
            entry["last_error"] = message[:300]
            entry["last_error_at"] = now


def status() -> dict:
    with _health_lock:
        health = {k: dict(v) for k, v in _health.items()}
    return {
        "primary": settings.provider,
        "fallback": settings.provider_fallback,
        "hybrid": hybrid_active(),
        "chain": [p.name for p in (reconstruction_chain() if hybrid_active() else provider_chain())],
        "reconstruction_provider": settings.reconstruction_provider,
        "reconstruction_chain": [p.name for p in reconstruction_chain()],
        "configured": {name: p.available() for name, p in _REGISTRY.items()},
        "models": {"gemini_image": settings.gemini_image_model, "gemini_qa": settings.gemini_qa_model, "fal": settings.fal_model},
        "qa_active": bool(settings.qa_enabled and settings.gemini_api_key),
        "health": health,
        "warning": _warning(),
    }


def _warning() -> str | None:
    if hybrid_active():
        if _REGISTRY["cutout"].available():
            return None
        return ("AI draws every look, but the cut-out is not installed, so pictures that fail the match check are refunded "
                "and Exact piece is hidden. Run: python scripts/get_cutout_model.py")
    primary = _REGISTRY.get(settings.provider)
    if primary is None:
        return f"PROVIDER='{settings.provider}' is not recognised. Use cutout, gemini, fal or mock."
    if not primary.available() and settings.provider == "cutout":
        return "PROVIDER=cutout is selected but the matting model is not installed yet, so the demo (mock) renderer is being used. Run: python scripts/get_cutout_model.py"
    if not primary.available():
        return f"PROVIDER={settings.provider} is selected but its API key is missing, so the demo (mock) renderer is being used."
    if settings.provider == "cutout":
        from .. import matte
        edges = "matting model found" if matte.model_available(settings.cutout_model_path) else "using the basic fallback (plain backgrounds only)"
        extra = "" if any(p.name != "cutout" for p in provider_chain()) else " Looks with a person (bridal, modern wear, close-up) are switched off until you add an AI provider."
        return f"Cut-out mode (free): photos keep the customer's own pixels on a clean scene; {edges}.{extra}"
    if settings.provider == "mock":
        return "Demo mode: photos are only cropped and colour-graded. Set PROVIDER=gemini and GEMINI_API_KEY for real photoshoots."
    if not settings.qa_enabled or not settings.gemini_api_key:
        return "The match check is off (needs GEMINI_API_KEY and QA_ENABLED=1), so drifted renders will not be caught."
    return None


def supports_style(style_key: str) -> bool:
    """True when at least one provider in the chain (or the hybrid AI) can make this look."""
    chain = provider_chain() + (reconstruction_chain() if hybrid_active() else [])
    return any(p.supports(style_key) for p in chain)


def hybrid_active() -> bool:
    """AI draws first only when there is an AI renderer and the match check can run."""
    return bool(settings.gemini_api_key and settings.qa_enabled and reconstruction_chain())


def ai_services() -> list[str]:
    """Outside AI services that receive customer photos with the current settings, for the privacy line."""
    labels = {"gemini": "Google's AI", "fal": "fal.ai"}
    chain = reconstruction_chain() if hybrid_active() else provider_chain()
    return [labels[p.name] for p in chain if p.name in labels]


def exact_available(style_key: str) -> bool:
    cutout = _REGISTRY["cutout"]
    return cutout.available() and cutout.supports(style_key)


def provider_chain() -> list[ImageProvider]:
    """Primary provider first, then any configured fallbacks. Unavailable providers are skipped."""
    names = [settings.provider, *settings.provider_fallback]
    chain: list[ImageProvider] = []
    for name in names:
        provider = _REGISTRY.get(name)
        if provider and provider.available() and provider not in chain:
            chain.append(provider)
    if not chain:
        chain.append(_REGISTRY["mock"])
    return chain


def reconstruction_chain() -> list[ImageProvider]:
    """Configured generative providers for stand/tag/hand removal.

    Cut-out mode is intentionally excluded: it is faithful only when the
    jewellery itself is already visible and separable. Gemini is preferred in
    auto mode because it accepts every supplied reference angle.
    """
    preferred = [settings.reconstruction_provider] if settings.reconstruction_provider in {"gemini", "fal"} else ["gemini", "fal"]
    names = [*preferred, *settings.provider_fallback, settings.provider]
    chain: list[ImageProvider] = []
    for name in names:
        provider = _REGISTRY.get(name)
        if provider and provider.name not in {"cutout", "mock"} and provider.available() and provider not in chain:
            chain.append(provider)
    return chain
