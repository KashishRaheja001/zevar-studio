"""Turn the original stock photos in ./assets-src into the web-sized WebP files in web/img.

    python scripts/prepare_images.py

Sources and photographers are listed in docs/IMAGE-CREDITS.md.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets-src"
OUT = ROOT / "web" / "img"

# name -> (pexels id, max width)
MAP = {
    "hero-2": ("28347073", 1000), "hero-3": ("30780337", 1000), "hero-4": ("13595451", 1100),
    "cat-necklace-set": ("33154729", 700), "cat-earrings": ("41092281", 700), "cat-ring": ("12427696", 700),
    "cat-bangles": ("37485309", 700), "cat-pendant": ("18157530", 700), "cat-bracelet": ("38827895", 700),
    "look-studio": ("4735888", 900), "look-macro": ("12290109", 900), "look-flatlay": ("19480676", 900),
    "look-bridal": ("13048652", 900), "look-lifestyle": ("14355033", 900), "look-showroom": ("29043373", 900),
    "look-closeup": ("37601639", 900),
    "feature-detail": ("13595802", 1300), "closing": ("28976815", 1300),
}
# real photos used as sample *input* photos for the demo (what a jeweller might upload)
DEMO = {"sample-necklace-set": "33154729", "sample-earrings": "41092281", "sample-ring": "12290109"}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for name, (pid, width) in MAP.items():
        img = ImageOps.exif_transpose(Image.open(SRC / f"{pid}.jpg")).convert("RGB")
        if img.width > width:
            img = img.resize((width, round(img.height * width / img.width)), Image.Resampling.LANCZOS)
        path = OUT / f"{name}.webp"
        img.save(path, "WEBP", quality=80, method=6)
        total += path.stat().st_size
    demo_dir = ROOT / "demo"
    demo_dir.mkdir(exist_ok=True)
    for name, pid in DEMO.items():
        img = ImageOps.exif_transpose(Image.open(SRC / f"{pid}.jpg")).convert("RGB")
        img.thumbnail((1200, 1600))
        img.save(demo_dir / f"{name}.jpg", quality=90)
    print(f"{len(MAP)} web images, {total / 1024:.0f} KB total; {len(DEMO)} demo inputs in {demo_dir}")


if __name__ == "__main__":
    main()
