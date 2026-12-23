"""Static product catalogue: jewellery types, looks (styles), output formats, quality tiers, credit packs.

`placement`, `frame`, `camera` and `keep` feed the prompt builder. `needs_model` / `flat` on styles decide
whether the scene features a person or only the piece.
"""
from __future__ import annotations

JEWELLERY_TYPES: list[dict] = [
    {
        "key": "necklace_set", "label": "Necklace set", "sub": "Necklace with matching earrings", "hindi": "हार सेट",
        "placement": "worn by the model, the necklace resting naturally on the collarbone with the matching earrings visible",
        "flat": "the necklace laid in a natural curve with the matching earrings placed beside it",
        "frame": "the head, neck and upper chest",
        "camera": "waist-up portrait, 85mm lens, shallow depth of field, the necklace sharp from centre pendant to clasp",
        "keep": "every pendant, drop, link and clasp of the necklace and the exact shape and size of both earrings",
    },
    {
        "key": "necklace", "label": "Necklace", "sub": "Long or short, on its own", "hindi": "हार",
        "placement": "worn by the model, draped naturally on the neckline",
        "flat": "laid in a graceful curve showing the full length of the chain and the centre piece",
        "frame": "the neck and upper chest",
        "camera": "chest-up portrait, 85mm lens, shallow depth of field, focus locked on the centre motif",
        "keep": "the full length, the number of strands, every motif, bead and drop",
    },
    {
        "key": "earrings", "label": "Earrings", "sub": "A pair or a single piece", "hindi": "झुमके / बाली",
        "placement": "worn by the model, ear turned toward the camera, hair swept back so the earrings are fully visible",
        "flat": "the pair arranged symmetrically, front-facing",
        "frame": "one ear, the jaw and the neck",
        "camera": "tight head-and-shoulder profile, 100mm macro-portrait lens, earring in razor focus",
        "keep": "the shape, size, drop length, every stone and every hanging element of the earrings",
    },
    {
        "key": "ring", "label": "Ring", "sub": "Finger jewellery", "hindi": "अंगूठी",
        "placement": "worn on a elegant, well-manicured hand, finger relaxed",
        "flat": "the ring standing upright on its band so the top face is visible",
        "frame": "the hand",
        "camera": "100mm macro lens, the ring top and stone facets in razor focus",
        "keep": "the setting, the number, cut, colour and arrangement of stones, and the band profile",
    },
    {
        "key": "bangles", "label": "Bangles", "sub": "A stack or a single bangle", "hindi": "चूड़ियाँ / कंगन",
        "placement": "worn on a graceful wrist and forearm, hand softly posed",
        "flat": "the bangles stacked neatly, slightly fanned so each one is readable",
        "frame": "the wrist and hand",
        "camera": "85mm lens, three-quarter view of wrist, the bangle pattern in sharp focus",
        "keep": "the exact count of bangles, their widths, patterns, stones and finish",
    },
    {
        "key": "bracelet", "label": "Bracelet", "sub": "Wrist jewellery", "hindi": "ब्रेसलेट",
        "placement": "worn on a graceful wrist, hand softly posed",
        "flat": "the bracelet laid open in a loose curve with the clasp visible",
        "frame": "the wrist and hand",
        "camera": "85mm lens, three-quarter view of the wrist, clasp and links in sharp focus",
        "keep": "every link, charm, stone and the clasp design",
    },
    {
        "key": "pendant", "label": "Pendant", "sub": "Chain with a charm or locket", "hindi": "पेंडेंट",
        "placement": "worn by the model, hanging at the centre of the collarbone",
        "flat": "the pendant lying flat with its chain looped around it",
        "frame": "the neck and collarbone",
        "camera": "100mm macro-portrait lens, the pendant face in razor focus, shallow depth of field",
        "keep": "the pendant's exact shape, surface detail, stones and the bail and chain",
    },
    {
        "key": "anklet", "label": "Anklet (payal)", "sub": "Ankle jewellery", "hindi": "पायल",
        "placement": "worn on a slender ankle, foot gracefully posed",
        "flat": "the anklet coiled loosely with its bells or charms facing the camera",
        "frame": "the ankle and foot",
        "camera": "85mm lens, low angle on the ankle, the charm and chain detail sharp",
        "keep": "every link, bell, bead and the clasp",
    },
    {
        "key": "maang_tikka", "label": "Maang tikka", "sub": "Forehead jewellery", "hindi": "मांग टीका",
        "placement": "worn by the model at the centre parting, forehead and hairline visible",
        "flat": "the tikka laid flat with its chain fanned out to show the full length",
        "frame": "the forehead and face",
        "camera": "tight front portrait, 100mm lens, the tikka in razor focus on the forehead",
        "keep": "the central pendant, the chain length, every stone and the hook",
    },
]

STYLES: list[dict] = [
    {
        "key": "white", "label": "Marketplace white", "desc": "Pure white background for Amazon, Flipkart, Meesho",
        "needs_model": False, "flat": False,
        "scene": "A flagship catalogue product photograph on a seamless pure white #FFFFFF studio sweep with a glossy white "
                 "acrylic surface. Isolate the jewellery completely: remove every display stand, velvet pad, paper price "
                 "tag, hand and background clutter, and complete only the small parts of the metal they were hiding. Large "
                 "diffused softboxes on both sides with black flags that give polished metal clean, defined edges, crisp "
                 "highlights and true colour, and natural fire in every stone. A soft contact shadow and a faint clean "
                 "mirror reflection directly beneath the piece. No props, no people, no text.",
    },
    {
        "key": "studio", "label": "Studio", "desc": "Clean studio product shot",
        "needs_model": False, "flat": False,
        "scene": "A royal luxury jewellery campaign product photograph ready for website banners and Instagram. The piece "
                 "sits on a warm champagne-ivory satin acrylic plinth against a seamless soft-pearl backdrop with a delicate "
                 "mirror reflection underneath. Sculpted softbox key light from the upper left, warm rim highlight, "
                 "crisp specular sparkle on polished metal and brilliant fire in every stone. Zero clutter, zero text.",
    },
    {
        "key": "macro", "label": "Macro", "desc": "Extreme detail, piece only",
        "needs_model": False, "flat": False,
        "scene": "A dramatic luxury jewellery photograph on a seamless matte black background, piece only, no person. The "
                 "piece fills most of the frame. Narrow strip softboxes from both sides and behind create a fine edge light "
                 "that traces the metal and separates it from the black, with one soft frontal light so every stone, "
                 "engraving and bead stays readable. Deep clean blacks, rich true metal colour, controlled sparkle, no "
                 "haze. The whole piece is in focus from front to back. A faint soft reflection on the black surface. No "
                 "props, no text.",
    },
    {
        "key": "flatlay", "label": "Flat lay", "desc": "Top-down on a styled surface",
        "needs_model": False, "flat": True,
        "scene": "An elegant editorial flat-lay photograph for catalogue lookbooks and Instagram. The piece rests on softly "
                 "draped ivory silk with a few gentle natural folds that never cover it. Warm diffused window light from "
                 "the upper left, soft long shadows that show the piece touching the fabric. At most one small out-of-focus "
                 "accent at the edge of the frame, such as a sprig of dried white flowers. Crisp focus across every stone "
                 "and link. No people, no text.",
    },
    {
        "key": "bridal", "label": "Indian bridal", "desc": "Traditional bridal editorial",
        "needs_model": True, "flat": False,
        "scene": "A traditional Indian bridal editorial. A beautiful Indian bride in rich red and gold bridal attire with "
                 "natural bridal make-up, standing in a sandstone palace archway at golden hour. Warm directional sunlight, "
                 "glowing skin, shallow depth of field. The jewellery is the focus of the image.",
    },
    {
        "key": "lifestyle", "label": "Modern wear", "desc": "Contemporary lifestyle styling",
        "needs_model": True, "flat": False,
        "scene": "A contemporary lifestyle fashion photograph. A stylish Indian model in a minimal modern outfit in neutral "
                 "tones, soft natural daylight in an airy interior, relaxed confident pose, clean background. The jewellery "
                 "is clearly the hero.",
    },
    {
        "key": "showroom", "label": "Shop display", "desc": "In-store display presentation",
        "needs_model": False, "flat": False,
        "scene": "A royal high-jewellery boutique showcase photograph. The piece sits on a sculptural deep emerald-green "
                 "velvet riser inside a warmly lit glass vitrine with soft antique-gold bokeh showroom lights behind, "
                 "rich glossy reflections, crisp diamond brilliance and luxury campaign polish. Zero clutter, zero text.",
    },
    {
        "key": "closeup", "label": "Close-up", "desc": "Tight crop on the detail",
        "needs_model": True, "flat": False,
        "camera": "100mm macro lens, tight crop with the piece filling about half the frame, the whole piece sharp",
        "scene": "A tight beauty close-up of the piece being worn by an Indian model. Crop to only the part of the body "
                 "that carries it: the neck and collarbone, the ear and jawline, the hand, the wrist, the ankle or the "
                 "forehead. The eyes and full face are out of frame unless the piece is worn on the forehead. Real skin "
                 "with visible natural texture, neutral plain clothing, soft directional daylight and a creamy blurred warm "
                 "background that complements the metal. The piece sits with believable weight and contact on the skin and "
                 "is razor sharp.",
    },
]

FORMATS: list[dict] = [
    {"key": "catalogue", "label": "Catalogue", "ratio": "3:4", "w": 3, "h": 4,
     "compose": "Vertical 3:4 composition with the piece slightly above centre and comfortable breathing room."},
    {"key": "square", "label": "Instagram", "ratio": "1:1", "w": 1, "h": 1,
     "compose": "Square 1:1 composition with the piece centred."},
    {"key": "landscape", "label": "Lookbook", "ratio": "16:9", "w": 16, "h": 9,
     "compose": "Wide 16:9 composition with the piece on the right third and negative space on the left."},
    {"key": "story", "label": "Story", "ratio": "9:16", "w": 9, "h": 16,
     "compose": "Tall 9:16 composition with the piece in the upper-middle and clear space above and below."},
]

QUALITY: dict[str, dict] = {
    "standard": {"label": "Standard", "credits": 1, "candidates": 1, "long_side": 2048, "image_size": "2K",
                 "blurb": "One render, delivered at 2048 px."},
    "premium": {"label": "Premium", "credits": 2, "candidates": 2, "long_side": 4096, "image_size": "4K",
                "blurb": "Two renders compared automatically, the best is delivered in 4K (4096 px)."},
}

PACKAGES: list[dict] = [
    {"key": "starter", "name": "Starter", "credits": 3, "amount_inr": 249, "badge": "First purchase", "intro": True},
    {"key": "solo", "name": "Solo", "credits": 20, "amount_inr": 1499, "badge": None, "intro": False},
    {"key": "signature", "name": "Signature", "credits": 75, "amount_inr": 3999, "badge": "Most chosen", "intro": False},
    {"key": "studio", "name": "Studio", "credits": 500, "amount_inr": 19999, "badge": "Brands and wholesalers", "intro": False},
]

TYPE_BY_KEY = {t["key"]: t for t in JEWELLERY_TYPES}
STYLE_BY_KEY = {s["key"]: s for s in STYLES}
FORMAT_BY_KEY = {f["key"]: f for f in FORMATS}
PACKAGE_BY_KEY = {p["key"]: p for p in PACKAGES}
