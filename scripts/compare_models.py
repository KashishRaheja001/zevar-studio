"""Pick the image model: render your own photos with each model and compare them side by side.

    python scripts/compare_models.py samples --models MODEL_A MODEL_B --price MODEL_A=0.04
    python scripts/compare_models.py --score out/compare/results.csv

Name each photo after the jewellery type: ring_1.jpg, necklace_set_2.jpg, earrings_3.png.
Open out/compare/index.html, then fill the `verdict` column of results.csv with `same` or `changed`.
Each render is a paid API call. Needs GEMINI_API_KEY in .env.
"""
from __future__ import annotations

import argparse
import csv
import html
import io
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "apps" / "api"))

from PIL import Image  # noqa: E402

from app.catalog import FORMAT_BY_KEY, STYLE_BY_KEY, TYPE_BY_KEY  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import init_db  # noqa: E402
from app.pipeline import preprocess, providers, qa  # noqa: E402
from app.prompts import build_prompt, get_scene  # noqa: E402

COLUMNS = ["photo", "model", "style", "check_passed", "score", "seconds", "price_usd", "verdict"]
FORMAT = "square"


def jewellery_type_for(name: str) -> str | None:
    """The type a file is named after, e.g. necklace_set_2.jpg. The longest matching key wins."""
    stem = Path(name).stem.lower()
    for key in sorted(TYPE_BY_KEY, key=len, reverse=True):
        rest = stem[len(key):]
        if stem.startswith(key) and (not rest or not rest[0].isalpha()):
            return key
    return None


def score_labels(rows: list[dict]) -> tuple[int, float]:
    """(changed pieces the check passed, share of good pieces it rejected)."""
    verdicts = [(r.get("verdict", "").strip().lower(), r.get("check_passed") == "True") for r in rows]
    missed = sum(1 for verdict, passed in verdicts if verdict == "changed" and passed)
    good = [passed for verdict, passed in verdicts if verdict == "same"]
    return missed, (good.count(False) / len(good) if good else 0.0)


def _score_file(path: Path) -> int:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for model in sorted({r["model"] for r in rows}):
        missed, rejected = score_labels([r for r in rows if r["model"] == model])
        ok = "meets the target" if missed == 0 and rejected <= 0.15 else "does NOT meet the target"
        print(f"{model}: changed pieces passed={missed}, good pieces rejected={rejected:.0%} -> {ok}")
    return 0


def _has_verdicts(path: Path) -> bool:
    if not path.exists():
        return False
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return any((r.get("verdict") or "").strip() for r in csv.DictReader(fh))


def _write_page(out: Path, cards: list[tuple[str, list[dict]]]) -> None:
    body = []
    for photo, rows in cards:
        figures = [f'<figure><img src="{html.escape(photo)}.original.jpg"><figcaption>{html.escape(photo)} (original)</figcaption></figure>']
        for r in rows:
            label = (f"{r['model']} · {r['style']} · check {r['check_passed'] or 'unavailable'} {r['score']} · "
                     f"{r['seconds']}s · ${r['price_usd'] or '?'}")
            figures.append(f'<figure><img src="{html.escape(r["_file"])}"><figcaption>{html.escape(label)}</figcaption></figure>')
        body.append(f"<section>{''.join(figures)}</section>")
    (out / "index.html").write_text(
        "<!DOCTYPE html><meta charset='utf-8'><title>Model comparison</title><style>"
        "body{font:14px sans-serif;margin:16px}section{display:flex;gap:12px;overflow-x:auto;margin-bottom:24px}"
        "figure{margin:0;min-width:320px}img{width:320px}</style>" + "".join(body),
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path, nargs="?")
    ap.add_argument("--models", nargs="+")
    ap.add_argument("--styles", nargs="+", default=["white", "macro", "flatlay", "closeup"], choices=sorted(STYLE_BY_KEY))
    ap.add_argument("--price", action="append", default=[], metavar="MODEL=USD")
    ap.add_argument("--out", type=Path, default=Path("out/compare"))
    ap.add_argument("--score", type=Path, metavar="RESULTS_CSV")
    args = ap.parse_args(argv)

    if args.score:
        return _score_file(args.score)
    if not args.folder or not args.models:
        ap.error("give a photo folder and --models")

    provider = providers._REGISTRY["gemini"]
    if not provider.available():
        print("GEMINI_API_KEY is not set. Put it in .env first.")
        return 1
    if _has_verdicts(args.out / "results.csv"):
        print(f"{args.out / 'results.csv'} already has your verdicts. Use another --out so they are kept.")
        return 1

    init_db()
    args.out.mkdir(parents=True, exist_ok=True)
    prices = dict(p.split("=", 1) for p in args.price)
    ratio = FORMAT_BY_KEY[FORMAT]["ratio"]
    original_model = settings.gemini_image_model
    cards: list[tuple[str, list[dict]]] = []

    try:
        for path in sorted(p for p in args.folder.iterdir() if p.is_file()):
            jtype = jewellery_type_for(path.name)
            if jtype is None:
                print(f"skipped {path.name}: start the name with the jewellery type ({', '.join(sorted(TYPE_BY_KEY))})")
                continue
            try:
                prepared = preprocess.prepare(path.read_bytes())
            except preprocess.InputRejected as exc:
                print(f"skipped {path.name}: {exc}")
                continue
            (args.out / f"{path.name}.original.jpg").write_bytes(prepared.source_jpeg_bytes)
            rows: list[dict] = []
            for model in args.models:
                settings.gemini_image_model = model
                for style in args.styles:
                    prompt = build_prompt(jtype, style, FORMAT, palette_names=prepared.palette_names)
                    started = time.time()
                    try:
                        data = provider.render(prepared.ai_jpeg_bytes, prompt, ratio, style=style, jewellery_type=jtype)
                        image = Image.open(io.BytesIO(data)).convert("RGB")
                    except Exception as exc:  # noqa: BLE001 - one failed render must not stop the run
                        print(f"skipped {path.name} with {model} / {style}: {exc}")
                        continue
                    seconds = round(time.time() - started, 1)
                    name = f"{path.name}.{model}.{style}.jpg".replace("/", "_")
                    image.save(args.out / name, format="JPEG", quality=95)
                    try:
                        check = qa.verify(prepared.ai_jpeg_bytes, data, scene=get_scene(jtype, style))
                        passed, score = str(check.passed), check.score
                    except qa.CheckUnavailable as exc:
                        print(f"  {exc}")
                        passed, score = "", ""
                    rows.append({"photo": path.name, "model": model, "style": style, "check_passed": passed,
                                 "score": score, "seconds": seconds, "price_usd": prices.get(model, ""),
                                 "verdict": "", "_file": name})
                    print(f"{path.name}  {model}  {style}  check={passed or '?'}  {seconds}s")
            cards.append((path.name, rows))
    finally:
        settings.gemini_image_model = original_model

    with (args.out / "results.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for _, rows in cards:
            writer.writerows(rows)
    _write_page(args.out, cards)
    print(f"\nOpen {args.out / 'index.html'}, then mark each row of {args.out / 'results.csv'} as same or changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
