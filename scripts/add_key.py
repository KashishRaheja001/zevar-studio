"""Put an API key into .env. The key is typed hidden, so it never shows on screen or in your command history.

    python scripts/add_key.py          # Google (GEMINI_API_KEY)
    python scripts/add_key.py fal      # fal.ai (FAL_KEY)
"""
from __future__ import annotations

import argparse
import getpass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAMES = {"google": "GEMINI_API_KEY", "fal": "FAL_KEY"}


def ask(name: str) -> str:
    prompt = f"Paste your {name} (right-click or Ctrl+V), then press Enter: "
    try:
        return getpass.getpass(prompt, echo_char="*")  # Python 3.14+: shows stars, so you can see the paste worked
    except TypeError:
        return getpass.getpass(prompt)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("service", nargs="?", default="google", choices=sorted(NAMES))
    name = NAMES[ap.parse_args(argv).service]

    key = ask(name).strip()
    if not key or not key.isprintable() or " " in key:
        print("That does not look like a key, so nothing was changed. Run it again and paste with a right-click.")
        return 1

    env = ROOT / ".env"
    source = env if env.exists() else ROOT / ".env.example"
    lines = source.read_text(encoding="utf-8-sig").splitlines() if source.exists() else []
    line = f"{name}={key}"
    found = [i for i, text in enumerate(lines) if text.strip().startswith(f"{name}=")]
    for i in found:
        lines[i] = line
    if not found:
        lines.append(line)
    env.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved {name} to {env} ({len(key)} characters). Do not share this file.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
