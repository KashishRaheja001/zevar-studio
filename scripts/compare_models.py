"""Pick the image model: turn your own photos into studio pictures with each model and compare them side by side.

    python scripts/compare_models.py samples --dry-run      # shows the cost, makes no calls
    python scripts/compare_models.py samples
    python scripts/compare_models.py --score out/compare/results.csv

Put each piece in its own folder, named after the jewellery type, with 2 or 3 photos of it:

    samples/ring_1/1.jpg            the whole piece from the front
    samples/ring_1/2.jpg            from the side, or a close-up of the stones
    samples/ring_1/target.jpg       optional: a picture you like. Shown beside the results, never sent to an AI service

Without --models it tries four: Nano Banana 3, Gemini 3 Pro, Seedream 4.5 and FLUX 2 pro. `--models all` adds Gemini 2.5,
Seedream 5 Lite, FLUX 3, Qwen Image Edit and GPT Image 2. You can also name any fal.ai edit model by its id.
Models are tried only when their key is in .env: GEMINI_API_KEY (Google) and FAL_KEY (all the others, and 4K enlarging).
Add @1K, @2K or @4K to a Google model to choose the size it draws, e.g. gemini-nano-banana-3@4K.
"""
from __future__ import annotations

import argparse
import csv
import html
import io
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "apps" / "api"))

from PIL import Image  # noqa: E402

from app.catalog import FORMAT_BY_KEY, STYLE_BY_KEY, TYPE_BY_KEY  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import init_db  # noqa: E402
from app.pipeline import preprocess, qa  # noqa: E402
from app.pipeline.providers import ProviderError, fal  # noqa: E402
from app.pipeline.providers.base import ImageProvider  # noqa: E402
from app.pipeline.providers.gemini import GeminiProvider  # noqa: E402
from app.prompts import build_prompt, get_scene  # noqa: E402

SEEDREAM = "fal-ai/bytedance/seedream/v4.5/edit"
FLUX = "fal-ai/flux-2-pro/edit"
DEFAULT_MODELS = ["gemini-nano-banana-3", SEEDREAM, FLUX, "gemini-3-pro-image"]
ALL_MODELS = [*DEFAULT_MODELS, "gemini-2.5-flash-image", "fal-ai/bytedance/seedream/v5/lite/edit",
              "blackforestlabs/flux-3/edit-image", "fal-ai/qwen-image-edit-2511", "openai/gpt-image-2/edit"]
# US dollars per picture, December 2026: aistudio.google.com/docs/pricing and each model's page on fal.ai.
PRICES = {
    "gemini-nano-banana-3@1K": 0.0336, "gemini-nano-banana-3@2K": 0.0504, "gemini-nano-banana-3@4K": 0.113,
    "gemini-3-pro-image@1K": 0.134, "gemini-3-pro-image@2K": 0.134, "gemini-3-pro-image@4K": 0.24,
    "gemini-2.5-flash-image": 0.039, SEEDREAM: 0.04,
    "fal-ai/bytedance/seedream/v5/lite/edit": 0.035, "blackforestlabs/flux-3/edit-image": 0.10,
    "fal-ai/nano-banana-pro/edit": 0.15,
    # Priced by size or by tokens, so these two are deliberately high estimates for the spending limit.
    "fal-ai/qwen-image-edit-2511": 0.15, "openai/gpt-image-2/edit": 0.40,
}
UPSCALE_PRICE = 0.013  # $0.001 per megapixel, up to 4096 px on the long side
MAX_PHOTOS = 3
WORKERS = 4
RETRY_WAIT = 5
COLUMNS = ["piece", "photos", "model", "style", "check", "score", "check_4k", "seconds", "price_usd", "verdict", "issues"]


@dataclass
class Piece:
    name: str
    jtype: str
    photos: list[Path]
    target: Path | None = None
    prepared: list[preprocess.Prepared] = field(default_factory=list)


def jewellery_type_for(name: str) -> str | None:
    """The type a file or folder is named after, e.g. necklace_set_2. The longest matching key wins."""
    stem = Path(name).stem.lower()
    for key in sorted(TYPE_BY_KEY, key=len, reverse=True):
        rest = stem[len(key):]
        if stem.startswith(key) and (not rest or not rest[0].isalpha()):
            return key
    return None


def find_pieces(root: Path) -> list[Piece]:
    pieces = []
    for path in sorted(root.iterdir()):
        jtype = jewellery_type_for(path.name)
        if jtype is None:
            print(f"skipped {path.name}: start the name with the jewellery type ({', '.join(sorted(TYPE_BY_KEY))})")
            continue
        files = sorted(p for p in path.iterdir() if p.is_file()) if path.is_dir() else [path]
        targets = [p for p in files if p.stem.lower().startswith(("target", "gehna"))]
        photos = [p for p in files if p not in targets]
        for extra in photos[MAX_PHOTOS:]:
            print(f"{path.name}: {extra.name} is not used, {MAX_PHOTOS} photos are enough")
        piece = Piece(path.stem if path.is_file() else path.name, jtype, [], targets[0] if targets else None)
        for photo in photos[:MAX_PHOTOS]:
            try:
                piece.prepared.append(preprocess.prepare(photo.read_bytes()))
                piece.photos.append(photo)
            except preprocess.InputRejected as exc:
                print(f"{path.name}: skipped {photo.name}: {exc}")
        if piece.photos:
            pieces.append(piece)
        else:
            print(f"skipped {piece.name}: no usable photo")
    return pieces


def full_spec(spec: str) -> str:
    """Known Google models draw at 2K unless a size is given; gemini-2.5 has no size setting."""
    return f"{spec}@2K" if f"{spec}@2K" in PRICES else spec


def chosen_models(asked: list[str]) -> list[str]:
    return list(ALL_MODELS) if asked == ["all"] else asked


def uses_fal(spec: str) -> bool:
    return "/" in spec  # fal.ai model ids are paths; Google model names are not


def renderer_for(spec: str) -> ImageProvider:
    if uses_fal(spec):
        return fal.FalProvider(spec)
    model, _, size = spec.partition("@")
    return GeminiProvider(model, size)


def price_of(spec: str, photos: int, overrides: dict[str, float]) -> float | None:
    if spec in overrides:
        return overrides[spec]
    if spec == FLUX:  # $0.03 for the first output megapixel, $0.015 for each further one, photos included
        return 0.03 + 0.015 * (math.ceil(fal.DRAW_PIXELS / 1024**2) - 1 + photos)
    return PRICES.get(full_spec(spec))


def score_labels(rows: list[dict]) -> tuple[int, float]:
    """(changed pieces the check passed, share of good pieces it rejected)."""
    verdicts = [(r.get("verdict", "").strip().lower(), r.get("check") == "True") for r in rows]
    missed = sum(1 for verdict, passed in verdicts if verdict == "changed" and passed)
    good = [passed for verdict, passed in verdicts if verdict == "same"]
    return missed, (good.count(False) / len(good) if good else 0.0)


def _read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _score_file(path: Path) -> int:
    rows = _read(path)
    for model in sorted({r["model"] for r in rows}):
        mine = [r for r in rows if r["model"] == model]
        marked = [r for r in mine if (r.get("verdict") or "").strip().lower() in ("same", "changed")]
        if not marked:
            print(f"{model}: no verdicts yet. Write same or changed in the verdict column first.")
            continue
        same = sum(1 for r in marked if r["verdict"].strip().lower() == "same")
        missed, rejected = score_labels(mine)
        ok = "check is reliable" if missed == 0 and rejected <= 0.15 else "check needs tuning"
        print(f"{model}: you marked {same} of {len(marked)} as the same piece; changed pieces the check passed={missed}, "
              f"good pieces it rejected={rejected:.0%} -> {ok}")
    return 0


def _has_verdicts(path: Path) -> bool:
    return path.exists() and any((r.get("verdict") or "").strip() for r in _read(path))


def _figure(file: str, caption: str) -> str:
    src = html.escape(file)
    return f'<figure><a href="{src}" target="_blank"><img src="{src}" loading="lazy"></a><figcaption>{caption}</figcaption></figure>'


def _write_results(out: Path, pieces: list[Piece], rows: list[dict]) -> None:
    order = {p.name: i for i, p in enumerate(pieces)}
    rows = sorted(rows, key=lambda r: (order[r["piece"]], r["style"], r["model"]))
    with (out / "results.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    summary = []
    for model in sorted({r["model"] for r in rows}):
        mine = [r for r in rows if r["model"] == model]
        checked = [r for r in mine if r["check"]]
        passed = sum(r["check"] == "True" for r in checked)
        cost = sum(float(r["price_usd"] or 0) for r in mine)
        summary.append(f"<tr><td>{html.escape(model)}<td>{passed} of {len(checked)}<td>${cost / len(mine):.3f}"
                       f"<td>{sum(r['seconds'] for r in mine) / len(mine):.0f}s</tr>")
    body = ["<table><tr><th>Model<th>Passed the check<th>Cost per picture<th>Time</tr>", *summary, "</table>"]
    for piece in pieces:
        body.append(f"<h2>{html.escape(piece.name)}</h2><section>")
        body += [_figure(f"{piece.name}.photo{i + 1}.jpg", f"Your photo {i + 1}") for i in range(len(piece.photos))]
        if piece.target:
            body.append(_figure(f"{piece.name}.target{piece.target.suffix}", "Your target"))
        body.append("</section>")
        for style in dict.fromkeys(r["style"] for r in rows if r["piece"] == piece.name):
            body.append(f"<h3>{html.escape(STYLE_BY_KEY[style]['label'])}</h3><section>")
            for r in rows:
                if r["piece"] == piece.name and r["style"] == style:
                    state = {"True": "passed", "False": "FAILED"}.get(r["check"], "not checked")
                    note = f"<b>{html.escape(r['model'])}</b><br>check {state} {r['score']} · ${r['price_usd'] or '?'} · {r['seconds']}s"
                    if r["_4k"]:
                        state_4k = {"True": "passed", "False": "FAILED"}.get(r["check_4k"], "not checked")
                        note += f'<br><a href="{html.escape(r["_4k"])}" target="_blank">open in 4K</a> (check {state_4k})'
                    if r["issues"]:
                        note += f"<br><small>{html.escape(r['issues'])}</small>"
                    body.append(_figure(r["_file"], note))
            body.append("</section>")
    (out / "index.html").write_text(
        "<!DOCTYPE html><meta charset='utf-8'><title>Model comparison</title><style>"
        "body{font:14px sans-serif;margin:16px}section{display:flex;gap:12px;overflow-x:auto;margin-bottom:16px}"
        "figure{margin:0;flex:0 0 320px}img{width:320px}td,th{padding:4px 16px 4px 0;text-align:left}</style>" + "\n".join(body),
        encoding="utf-8",
    )


def _verify(piece: Piece, hero: preprocess.Prepared, picture: bytes, scene: str) -> tuple[str, object, str]:
    extras = [p.ai_jpeg_bytes for p in piece.prepared if p is not hero]
    try:
        check = qa.verify(hero.ai_jpeg_bytes, picture, extra_references=extras or None, scene=scene)
        return str(check.passed), check.score, "; ".join(check.issues)
    except qa.CheckUnavailable as exc:
        return "", "", str(exc)


def _make(piece: Piece, spec: str, style: str, prompt: str, scene: str, price: float | None, enlarge: bool, out: Path) -> dict:
    """One picture: draw, check, enlarge when it was not rejected, check again."""
    hero = max(piece.prepared, key=lambda p: p.quality_score)  # same choice as the app
    extras = [p.ai_jpeg_bytes for p in piece.prepared if p is not hero]
    renderer = renderer_for(spec)
    ratio = FORMAT_BY_KEY["catalogue"]["ratio"]
    started = time.time()
    for attempt in (1, 2):
        try:
            data = renderer.render(hero.ai_jpeg_bytes, prompt, ratio, style=style, jewellery_type=piece.jtype,
                                   extra_images=extras or None)
            break
        except ProviderError as exc:
            if attempt == 2 or not exc.retryable:
                raise
            time.sleep(RETRY_WAIT)
    base = f"{piece.name}.{style}.{spec}".replace("/", "_").replace("@", "_")
    Image.open(io.BytesIO(data)).convert("RGB").save(out / f"{base}.jpg", quality=95)
    seconds = round(time.time() - started, 1)
    passed, score, issues = _verify(piece, hero, data, scene)

    big, check_4k = "", ""
    if enlarge and passed != "False":
        try:
            large = fal.upscale(data)
            Image.open(io.BytesIO(large)).convert("RGB").save(out / f"{base}.4k.jpg", quality=95)
            big = f"{base}.4k.jpg"
            price = None if price is None else price + UPSCALE_PRICE
            check_4k, _, issues_4k = _verify(piece, hero, large, scene)
            issues = "; ".join(filter(None, [issues, issues_4k and f"4K: {issues_4k}"]))
        except (ProviderError, OSError) as exc:
            issues = "; ".join(filter(None, [issues, f"could not enlarge: {exc}"]))
    return {"piece": piece.name, "photos": len(piece.photos), "model": spec, "style": style, "check": passed, "score": score,
            "check_4k": check_4k, "seconds": seconds, "price_usd": "" if price is None else round(price, 4), "verdict": "",
            "issues": issues, "_file": f"{base}.jpg", "_4k": big}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path, nargs="?")
    ap.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    ap.add_argument("--styles", nargs="+", default=["white", "bridal"], choices=sorted(STYLE_BY_KEY))
    ap.add_argument("--dry-run", action="store_true", help="show what would be made and the cost, then stop")
    ap.add_argument("--max-usd", type=float, default=5.0, help="stop before starting if the estimate is higher (default 5)")
    ap.add_argument("--no-4k", action="store_true", help="do not enlarge pictures to 4K")
    ap.add_argument("--price", action="append", default=[], metavar="MODEL=USD")
    ap.add_argument("--out", type=Path, default=Path("out/compare"))
    ap.add_argument("--score", type=Path, metavar="RESULTS_CSV")
    args = ap.parse_args(argv)

    if args.score:
        return _score_file(args.score)
    if not args.folder:
        ap.error("give a photo folder")
    if not args.folder.is_dir():
        print(f"{args.folder} is not a folder. Make it and add your photos first.")
        return 1

    specs = []
    for spec in dict.fromkeys(full_spec(m) for m in chosen_models(args.models)):
        key, value = ("FAL_KEY", settings.fal_key) if uses_fal(spec) else ("GEMINI_API_KEY", settings.gemini_api_key)
        if value:
            specs.append(spec)
        else:
            print(f"left out {spec}: {key} is not set in .env")
    if not specs:
        return 1
    if not settings.gemini_api_key:
        print("GEMINI_API_KEY is not set, so the match check cannot run. Compare the pictures yourself.")
    if _has_verdicts(args.out / "results.csv"):
        print(f"{args.out / 'results.csv'} already has your verdicts. Use another --out so they are kept.")
        return 1

    init_db()
    pieces = find_pieces(args.folder)
    if not pieces:
        print("No usable photos found.")
        return 1

    prices = {full_spec(k): float(v) for k, v in (p.split("=", 1) for p in args.price)}
    enlarge = bool(settings.fal_key) and not args.no_4k
    jobs = [(piece, spec, style, price_of(spec, len(piece.photos), prices)) for piece in pieces for style in args.styles for spec in specs]
    unknown = sorted({spec for _, spec, _, price in jobs if price is None})
    estimate = sum((price or 0) + (UPSCALE_PRICE if enlarge else 0) for *_, price in jobs)
    print(f"{len(pieces)} pieces x {len(args.styles)} looks x {len(specs)} models = {len(jobs)} pictures, about ${estimate:.2f} "
          "plus small checking fees")
    if unknown:
        print(f"price not known, so not counted: {', '.join(unknown)} (add --price MODEL=USD)")
    if args.dry_run:
        return 0
    if estimate > args.max_usd:
        print(f"That is over the limit of ${args.max_usd:.2f}. Use fewer pieces, or allow it with --max-usd {math.ceil(estimate)}")
        return 1

    args.out.mkdir(parents=True, exist_ok=True)
    for piece in pieces:
        for i, prepared in enumerate(piece.prepared):
            (args.out / f"{piece.name}.photo{i + 1}.jpg").write_bytes(prepared.source_jpeg_bytes)
        if piece.target:
            (args.out / f"{piece.name}.target{piece.target.suffix}").write_bytes(piece.target.read_bytes())

    rows: list[dict] = []
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {}
        for piece, spec, style, price in jobs:
            palette = list(dict.fromkeys(name for p in piece.prepared for name in p.palette_names))[:4]
            prompt = build_prompt(piece.jtype, style, "catalogue", palette_names=palette, num_references=len(piece.prepared))
            future = pool.submit(_make, piece, spec, style, prompt, get_scene(piece.jtype, style), price, enlarge, args.out)
            futures[future] = f"{piece.name}  {style}  {spec}"
        for done, future in enumerate(as_completed(futures), 1):
            label = f"[{done}/{len(jobs)}] {futures[future]}"
            try:
                row = future.result()
            except Exception as exc:  # noqa: BLE001 - one failed picture must not stop the run
                print(f"{label}  FAILED: {exc}")
                continue
            rows.append(row)
            print(f"{label}  check={row['check'] or '?'}  {row['seconds']}s")
            _write_results(args.out, pieces, rows)  # after every picture: these cost money

    if not rows:
        print("No picture could be made.")
        return 1
    print(f"\nOpen {args.out / 'index.html'}, then mark each row of {args.out / 'results.csv'} as same or changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
