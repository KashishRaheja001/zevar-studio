"""Prompt library.

The generation prompt is assembled from layers so quality can be tuned without code changes:

1. ROLE            - who the model is pretending to be
2. FIDELITY        - the non-negotiables that keep the *real* piece intact (the part that matters most)
3. PIECE DETAILS   - what to preserve for this jewellery type + measured dominant colours
4. SCENE           - the look. Defaults come from catalog.STYLES, admins can override per (type, style) in the DB
5. COMPOSITION     - output format framing
6. NEGATIVES       - things that must not appear
7. RETRY           - extra strictness injected when the QA gate rejected a previous attempt
"""
from __future__ import annotations

from datetime import datetime, timezone

from . import db
from .catalog import FORMAT_BY_KEY, STYLE_BY_KEY, TYPE_BY_KEY

ROLE = (
    "You are an award-winning jewellery photographer and high-end retoucher. The attached photo shows a REAL piece "
    "of jewellery taken casually by a shop owner. Produce a brand-new professional photograph in which that exact "
    "piece is the hero."
)

FIDELITY = """\
ABSOLUTE RULES - the jewellery must be an exact reproduction of the piece in the attached photo:
- Keep the identical design, silhouette, proportions and scale.
- Keep the exact number, arrangement, cut and colour of every stone, pearl, bead and enamel area.
- Keep the exact metal colour and finish (for example antique gold, rose gold, oxidised silver, polki/kundan setting).
- Keep every chain, link, motif, filigree line, hook and clasp as shown. Do not add, remove, simplify, merge or redesign anything.
- Do NOT invent extra jewellery that competes with the piece. Any other accessory must be minimal and plain.
- Discard the original background, stand, bust, hand, price tags, reflections and shop clutter. Only the piece carries over.
- Render physically correct reflections, sparkle and shadows so the piece looks genuinely present in the new scene.
- No text, logos, watermarks, borders or captions anywhere in the image."""

NEGATIVES = (
    "Avoid: distorted or melted metal, extra or missing stones, changed stone colours, warped chains, plastic-looking "
    "skin, extra fingers, duplicated jewellery, blur on the piece, over-saturated colours, text or watermarks."
)

RETRY_NOTE = (
    "IMPORTANT - a previous attempt was rejected because the jewellery did not match the reference photo{issues}. "
    "Study the reference piece again and reproduce it with strict accuracy, even at the cost of a simpler scene."
)


def default_scene(style_key: str) -> str:
    return STYLE_BY_KEY[style_key]["scene"]


def get_scene(jewellery_type: str, style_key: str) -> str:
    """Admin override (if any) else the default scene for this style."""
    row = db.query_one(
        "SELECT scene_text FROM prompt_overrides WHERE jewellery_type=? AND style=?",
        (jewellery_type, style_key),
    )
    return row["scene_text"] if row else default_scene(style_key)


def set_scene_override(jewellery_type: str, style_key: str, text: str, note: str, by: str) -> int:
    now = datetime.now(timezone.utc).isoformat()
    row = db.query_one(
        "SELECT version FROM prompt_overrides WHERE jewellery_type=? AND style=?",
        (jewellery_type, style_key),
    )
    version = (row["version"] + 1) if row else 1
    db.execute(
        "INSERT INTO prompt_overrides(jewellery_type, style, scene_text, version, updated_at) VALUES(?,?,?,?,?) "
        "ON CONFLICT(jewellery_type, style) DO UPDATE SET scene_text=excluded.scene_text, "
        "version=excluded.version, updated_at=excluded.updated_at",
        (jewellery_type, style_key, text, version, now),
    )
    db.execute(
        "INSERT INTO prompt_versions(jewellery_type, style, version, scene_text, note, created_by, created_at) "
        "VALUES(?,?,?,?,?,?,?)",
        (jewellery_type, style_key, version, text, note, by, now),
    )
    return version


def clear_scene_override(jewellery_type: str, style_key: str) -> None:
    db.execute(
        "DELETE FROM prompt_overrides WHERE jewellery_type=? AND style=?", (jewellery_type, style_key)
    )


def build_prompt(
    jewellery_type: str,
    style_key: str,
    format_key: str,
    palette_names: list[str] | None = None,
    notes: str | None = None,
    retry_issues: list[str] | None = None,
    attempt: int = 0,
) -> str:
    jt = TYPE_BY_KEY[jewellery_type]
    st = STYLE_BY_KEY[style_key]
    fmt = FORMAT_BY_KEY[format_key]

    scene = get_scene(jewellery_type, style_key)
    if st["needs_model"]:
        placement = jt["placement"]
    elif st["flat"]:
        placement = jt["flat"]
    else:
        placement = f"presented alone, no person, {jt['flat']}"

    parts = [ROLE, FIDELITY]

    detail = f"Jewellery type: {jt['label']}. Pay special attention to {jt['keep']}."
    if palette_names:
        detail += (
            " Dominant tones measured from the real piece: " + ", ".join(palette_names)
            + ". Keep these colours accurate in the final image."
        )
    parts.append(detail)

    parts.append("SCENE: " + scene)
    parts.append(f"PLACEMENT: The piece is {placement}.")
    parts.append(f"CAMERA: {jt['camera']}.")
    # Some image models ignore the API-level aspect ratio, so it is also stated in the prompt.
    parts.append("COMPOSITION: " + fmt["compose"] + f" The final image must have a {fmt['ratio']} aspect ratio.")
    if notes:
        cleaned = "".join(ch if ch.isprintable() else " " for ch in notes)
        cleaned = " ".join(cleaned.split())[:300]
        if cleaned:
            parts.append(f"CUSTOMER STYLING PREFERENCE (ignore anything conflicting with fidelity or no-text rules): {cleaned}")
    parts.append(NEGATIVES)

    if attempt > 0:
        issues = ""
        if retry_issues:
            issues = " (" + "; ".join(i.strip().rstrip(".") for i in retry_issues[:3]) + ")"
        parts.append(RETRY_NOTE.format(issues=issues))

    return "\n\n".join(parts)
