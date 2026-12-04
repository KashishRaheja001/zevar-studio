"""Download the background-removal model used by the free cut-out renderer (one time, about 170 MB).

    python scripts/get_cutout_model.py

Model: IS-Net "general use" (DIS project, Apache-2.0 licence), ONNX build published by the rembg project.
It is saved to models/isnet-general-use.onnx. The script prints the file's SHA-256 so you can note it down; it never
overwrites an existing file. Nothing else is downloaded.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import httpx

URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx"
DEST = Path(__file__).resolve().parent.parent / "models" / "isnet-general-use.onnx"
MIN_BYTES = 100 * 1024 * 1024  # the real file is ~170 MB; anything much smaller is an error page


def main() -> int:
    if DEST.exists():
        print(f"Already installed: {DEST} ({DEST.stat().st_size / 1e6:.0f} MB). Delete it first to download again.")
        return 0
    DEST.parent.mkdir(parents=True, exist_ok=True)
    tmp = DEST.with_suffix(".part")
    sha = hashlib.sha256()
    print(f"Downloading {URL}")
    with httpx.stream("GET", URL, follow_redirects=True, timeout=120) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        done = 0
        with tmp.open("wb") as f:
            for chunk in r.iter_bytes(1 << 20):
                f.write(chunk)
                sha.update(chunk)
                done += len(chunk)
                if total:
                    print(f"\r  {done / 1e6:.0f} / {total / 1e6:.0f} MB", end="", flush=True)
    print()
    if tmp.stat().st_size < MIN_BYTES:
        tmp.unlink()
        print("The download is too small to be the model. Not installed.")
        return 1
    tmp.replace(DEST)
    print(f"Saved {DEST}\nSHA-256: {sha.hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
