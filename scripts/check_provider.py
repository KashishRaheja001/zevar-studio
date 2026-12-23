"""Check that your image-model setup works before you open the app.

    python scripts/check_provider.py            # validates keys and lists usable Gemini image models
    python scripts/check_provider.py --render   # also makes one small test render (costs one provider call)

Keys are read from .env / the environment and are never printed.
"""
from __future__ import annotations

import argparse
import io
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "apps" / "api"))

import httpx  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from app.config import settings  # noqa: E402
from app.pipeline import engine, providers, qa  # noqa: E402
from app.prompts import build_prompt  # noqa: E402


def ok(msg: str) -> None:
    print(f"  [ok]   {msg}")


def bad(msg: str) -> None:
    print(f"  [FAIL] {msg}")


def is_image_model(name: str) -> bool:
    return "image" in name or "banana" in name  # e.g. gemini-3-pro-image, gemini-nano-banana-3


def check_gemini() -> bool:
    print("Gemini")
    if not settings.gemini_api_key:
        bad("GEMINI_API_KEY is not set")
        return False
    try:
        resp = httpx.get(
            "https://generativelanguage.googleapis.com/v1beta/models",
            headers={"x-goog-api-key": settings.gemini_api_key},
            params={"pageSize": 1000},
            timeout=30,
        )
    except httpx.HTTPError as exc:
        bad(f"could not reach Google ({exc.__class__.__name__})")
        return False
    if resp.status_code in (400, 401, 403):
        bad(f"the key was rejected (HTTP {resp.status_code}). Check GEMINI_API_KEY.")
        return False
    if resp.status_code >= 400:
        bad(f"unexpected response (HTTP {resp.status_code})")
        return False
    ok("API key accepted")

    models = resp.json().get("models", [])
    names = {m["name"].removeprefix("models/") for m in models}
    image_models = sorted(
        n for n in (m["name"].removeprefix("models/") for m in models if "generateContent" in m.get("supportedGenerationMethods", []))
        if is_image_model(n)
    )
    if image_models:
        print("  image-capable models on this key:")
        for n in image_models:
            mark = "  <- GEMINI_IMAGE_MODEL" if n == settings.gemini_image_model else ""
            print(f"      {n}{mark}")
    else:
        print("  no image-capable models were listed for this key (billing may need enabling).")

    good = True
    if settings.gemini_image_model in names:
        ok(f"GEMINI_IMAGE_MODEL '{settings.gemini_image_model}' exists")
    else:
        bad(f"GEMINI_IMAGE_MODEL '{settings.gemini_image_model}' was not found. Pick one from the list above.")
        good = False
    if settings.gemini_qa_model in names:
        ok(f"GEMINI_QA_MODEL '{settings.gemini_qa_model}' exists (match check)")
    else:
        bad(f"GEMINI_QA_MODEL '{settings.gemini_qa_model}' was not found. No AI picture can pass without the match check, so fix this first.")
        good = False
    return good


def check_fal() -> bool:
    print("fal.ai")
    if not settings.fal_key:
        bad("FAL_KEY is not set")
        return False
    ok(f"FAL_KEY is set, model '{settings.fal_model}' (validated by the test render)")
    return True


def test_render() -> bool:
    print("Test render")
    img = Image.new("RGB", (900, 1200), (214, 210, 202))
    d = ImageDraw.Draw(img)
    d.polygon([(220, 1200), (260, 820), (450, 720), (640, 820), (680, 1200)], fill=(53, 80, 74))
    d.arc((260, 560, 640, 1000), 15, 165, fill=(190, 148, 55), width=18)
    d.ellipse((380, 900, 520, 1040), fill=(190, 148, 55))
    d.ellipse((425, 945, 475, 995), fill=(163, 18, 60))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92)
    jpeg = buf.getvalue()
    prompt = build_prompt("necklace", "studio", "square", palette_names=["antique gold", "ruby red"])
    t0 = time.time()
    try:
        data, name = engine.render_test(jpeg, prompt, "1:1", "studio", "necklace")
    except engine.PipelineError as exc:
        bad(f"render failed: {exc.__cause__ or exc}")
        return False
    out = Path("out")
    out.mkdir(exist_ok=True)
    path = out / "check-render.png"
    Image.open(io.BytesIO(data)).convert("RGB").save(path)
    check = qa.inspect(jpeg, data)
    ok(f"{name} returned an image in {time.time() - t0:.1f}s -> {path}")
    if check.skipped:
        print(f"  [info] match check skipped: {check.note}")
    else:
        ok(f"match check score {check.score}/10 {check.issues or ''}")
    print("  (This used a placeholder drawing. Judge real quality with scripts/try_provider.py on your own photos.)")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--render", action="store_true", help="make one small test render")
    args = ap.parse_args()

    status = providers.status()
    print(f"PROVIDER={status['primary']}  fallback={status['fallback'] or '-'}  active chain={status['chain']}")
    if status["warning"]:
        print(f"  [warn] {status['warning']}")
    print()

    results = []
    if settings.provider == "gemini" or settings.gemini_api_key:
        results.append(check_gemini())
    if settings.provider == "fal" or settings.fal_key:
        results.append(check_fal())
    if not results:
        print("No provider keys found. Put PROVIDER=gemini and GEMINI_API_KEY=... in .env, then run this again.")
        return 1
    if args.render and all(results):
        results.append(test_render())
    elif args.render:
        print("Skipping the test render until the checks above pass.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
