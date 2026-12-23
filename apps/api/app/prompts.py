"""Prompt library.

The generation prompt is assembled from layers so quality can be tuned without code changes:

1. ROLE            - who the model is pretending to be
2. FIDELITY        - the non-negotiables that keep the *real* piece intact (the part that matters most)
3. PIECE DETAILS   - what to preserve for this jewellery type
4. SCENE           - the look. Defaults come from catalog.STYLES, admins can override per (type, style) in the DB
5. COMPOSITION     - output format framing
6. NEGATIVES       - things that must not appear
7. RETRY           - extra strictness injected when the QA gate rejected a previous attempt
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import delete

from .catalog import FORMAT_BY_KEY, STYLE_BY_KEY, TYPE_BY_KEY
from .db import PromptOverride, PromptVersion, session_scope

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
- If a display stand, velvet slot, finger, or paper tag covers part of the piece (such as the lower ring band or inner gallery), cleanly remove those obstructions and naturally reconstruct the hidden metal band/gallery to match the visible design.
- Render physically correct reflections, sparkle and shadows so the piece looks genuinely present in the new scene.
- No text, logos, watermarks, borders or captions anywhere in the image."""

MULTI_ANGLE_NOTE = (
    "MULTI-ANGLE REFERENCE: You are given {count} photos of the SAME piece of jewellery taken from different angles. "
    "Combine the structural details visible across all photos (top crown, stone shapes and counts, side gallery, band "
    "profile and metal finish) into one coherent, consistent 3D representation of this exact piece."
)

# One photo shows one side of the piece. Turning it makes the model invent the sides it cannot see.
SINGLE_ANGLE_NOTE = (
    "VIEWING ANGLE: Only one photo is given, so show the piece from the same viewing angle and in the same arrangement as "
    "in that photo. Do not rotate it or show a side that is not visible there."
)

WORN_SINGLE_ANGLE_NOTE = (
    "VIEWING ANGLE: Only one photo is given. Let the piece sit naturally on the body, but show the side seen in that photo and "
    "do not reveal or invent a side that is not visible there."
)

FRAMING = (
    "FRAMING: A close-up. Show only {frame}, so the piece is large in the picture and every stone can be counted. The full "
    "figure is not in the picture and the setting is only a soft blurred background. The model wears no jewellery other "
    "than the reference piece."
)

PRODUCT_CAMERA = "100mm macro lens at a small aperture, the whole piece in sharp focus from edge to edge"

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
    with session_scope() as session:
        row = session.get(PromptOverride, (jewellery_type, style_key))
        return row.scene_text if row else default_scene(style_key)


def set_scene_override(jewellery_type: str, style_key: str, text: str, note: str, by: str) -> int:
    now = datetime.now(timezone.utc).isoformat()
    with session_scope() as session:
        row = session.get(PromptOverride, (jewellery_type, style_key))
        if row is None:
            version = 1
            session.add(
                PromptOverride(
                    jewellery_type=jewellery_type,
                    style=style_key,
                    scene_text=text,
                    version=version,
                    updated_at=now,
                )
            )
        else:
            version = row.version + 1
            row.scene_text = text
            row.version = version
            row.updated_at = now
        session.add(
            PromptVersion(
                jewellery_type=jewellery_type,
                style=style_key,
                version=version,
                scene_text=text,
                note=note,
                created_by=by,
                created_at=now,
            )
        )
        return version


def clear_scene_override(jewellery_type: str, style_key: str) -> None:
    with session_scope() as session:
        session.execute(
            delete(PromptOverride).where(
                PromptOverride.jewellery_type == jewellery_type,
                PromptOverride.style == style_key,
            )
        )


def build_prompt(
    jewellery_type: str,
    style_key: str,
    format_key: str,
    notes: str | None = None,
    retry_issues: list[str] | None = None,
    attempt: int = 0,
    num_references: int = 1,
) -> str:
    jt = TYPE_BY_KEY[jewellery_type]
    st = STYLE_BY_KEY[style_key]
    fmt = FORMAT_BY_KEY[format_key]

    scene = get_scene(jewellery_type, style_key)
    if st["needs_model"]:
        placement = jt["placement"]
    elif num_references == 1:
        placement = "presented alone, no person, arranged exactly as it is in the reference photo"
    elif st["flat"]:
        placement = jt["flat"]
    else:
        placement = f"presented alone, no person, {jt['flat']}"

    parts = [ROLE, FIDELITY]
    if num_references > 1:
        parts.append(MULTI_ANGLE_NOTE.format(count=num_references))
    else:
        parts.append(WORN_SINGLE_ANGLE_NOTE if st["needs_model"] else SINGLE_ANGLE_NOTE)

    detail = f"Jewellery type: {jt['label']}. Pay special attention to {jt['keep']}."
    # No colour words: names measured from pixels were often wrong and overrode what the photo shows.
    detail += (
        " Copy the colour of every metal and stone exactly as it appears in the reference "
        + ("photos." if num_references > 1 else "photo.")
    )
    parts.append(detail)

    parts.append("SCENE: " + scene)
    parts.append(f"PLACEMENT: The piece is {placement}.")
    # A full-length scene leaves a ring a few pixels wide, so model looks say how close to crop. Close-up already does.
    if st["needs_model"] and not st.get("camera"):
        parts.append(FRAMING.format(frame=jt["frame"]))
    camera = st.get("camera") or (jt["camera"] if st["needs_model"] else PRODUCT_CAMERA)
    parts.append(f"CAMERA: {camera}.")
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
