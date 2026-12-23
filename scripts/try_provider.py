"""Compare image providers on your own jewellery photos, from the command line.

    python scripts/try_provider.py photo.jpg --type necklace --style bridal --providers gemini,fal

For each provider it builds the exact prompt the app would use, renders the photo, runs the fidelity QA gate
(if GEMINI_API_KEY is set) and saves the results in ./out so you can judge quality and cost side by side.
Run this on 20-30 real photos before choosing a provider for production.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "apps" / "api"))

from app.catalog import FORMAT_BY_KEY, STYLE_BY_KEY, TYPE_BY_KEY  # noqa: E402
from app.pipeline import postprocess, preprocess, qa  # noqa: E402
from app.pipeline.providers import _REGISTRY  # noqa: E402
from app.prompts import build_prompt  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photo", type=Path)
    ap.add_argument("--extra", type=Path, action="append", default=[], help="optional extra angle photo(s) of the same piece (max 2)")
    ap.add_argument("--type", default="necklace", choices=sorted(TYPE_BY_KEY))
    ap.add_argument("--style", default="studio", choices=sorted(STYLE_BY_KEY))
    ap.add_argument("--format", default="catalogue", choices=sorted(FORMAT_BY_KEY))
    ap.add_argument("--providers", default="mock", help="comma separated: mock,gemini,fal")
    ap.add_argument("--out", type=Path, default=Path("out"))
    ap.add_argument("--show-prompt", action="store_true")
    args = ap.parse_args()

    prepared = preprocess.prepare(args.photo.read_bytes())
    extras_prepared = [preprocess.prepare(p.read_bytes()) for p in args.extra[:2]]
    print(f"input: {prepared.width}x{prepared.height}  sharpness={prepared.blur_score}  colours={prepared.palette_names}  angles={1 + len(extras_prepared)}")
    prompt = build_prompt(
        args.type, args.style, args.format,
        num_references=1 + len(extras_prepared),
    )
    if args.show_prompt:
        print("\n" + prompt + "\n")

    fmt = FORMAT_BY_KEY[args.format]
    args.out.mkdir(parents=True, exist_ok=True)
    for name in [p.strip() for p in args.providers.split(",") if p.strip()]:
        provider = _REGISTRY.get(name)
        if provider is None or not provider.available():
            print(f"[{name}] skipped (not configured)")
            continue
        t0 = time.time()
        ref_main = prepared.ai_jpeg_bytes if provider.uses_roi_crop else prepared.jpeg_bytes
        if provider.uses_full_detail:
            ref_main = prepared.cutout_jpeg_bytes
        ref_extra = [e.ai_jpeg_bytes if provider.uses_roi_crop else e.jpeg_bytes for e in extras_prepared] or None
        try:
            data = provider.render(
                ref_main, prompt, fmt["ratio"], style=args.style, jewellery_type=args.type, extra_images=ref_extra,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[{name}] FAILED: {exc}")
            continue
        elapsed = time.time() - t0
        result = qa.inspect(prepared.ai_jpeg_bytes, data, extra_references=ref_extra)
        finished = postprocess.finish(
            data, ratio_w=fmt["w"], ratio_h=fmt["h"], long_side=2048, out_dir=args.out, base=f"{args.photo.stem}-{name}",
            snap_white=(args.style == "white" and name not in ("cutout", "mock")),
        )
        score = "skipped" if result.score is None else f"{result.score}/10"
        print(f"[{name}] {elapsed:.1f}s  match={score}  issues={result.issues}  -> {finished.original_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
