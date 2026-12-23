# Jewellery image-quality pipeline

> **Hybrid mode (December 2026).** With `GEMINI_API_KEY` set and `QA_ENABLED=1`, AI now draws every look and a strict
> check (`qa.verify`) compares each picture with the customer's photo. A picture that fails twice is never delivered:
> looks without a person fall back to the cut-out (1 credit), looks with a person fail and are refunded. Customers can
> also choose **Exact piece** to go straight to the cut-out. Pick the AI model with `scripts/compare_models.py`.
> Design: `docs/superpowers/specs/2026-12-23-hybrid-image-quality-design.md`. The cut-out-first advice below applies
> only when hybrid is off.

The product should use two different production paths.  Trying to make every
look with a generative model is the main cause of changed stone counts, bent
chains and invented details.

```text
1. Upload gate
   orientation → resize → ROI detection → capture-readiness score
2. Choose the best reference
   sharpest / best-exposed angle becomes the hero; up to two other angles
   stay attached as structural references
3. Choose a render path
   static product look → preserve the original jewellery pixels (cut-out)
   worn / editorial look → image editor with every angle as a reference
4. Quality gate
   basic image sanity → Gemini visual fidelity check → retry with the issues
5. Finish and deliver
   exact crop → restrained sharpening → WebP preview + high-quality JPEG
```

## The quality rule

For marketplace, catalogue, studio, macro, flat lay and showroom work, use
`PROVIDER=cutout` as the primary provider.  It composites pixels from the
customer's real piece into the new scene, so the stone layout and metalwork
cannot drift.  This is the default live configuration in this project.

Use an image model only for looks that genuinely need new pixels: bridal,
lifestyle and close-up-on-person.  Those outputs should always pass the visual
fidelity gate before delivery.  A beautiful but altered piece is a failed
commerce photo.

## Current controls

- The upload API now returns a **capture readiness score** (0–100) and plain
  language warnings.  It measures focus, extreme exposure and subject framing.
  It guides customers rather than rejecting normal jewellery highlights.
- For multi-angle shoots, the backend now picks the highest-scoring angle as
  the render hero and keeps the remaining 1–2 photos for detail fusion and QA.
- The studio UI exposes the score immediately after upload.  At roughly 65 or
  above it is a good detail reference; below that, request a closer, steadier
  angle before spending a premium generation credit.

## Recommended live configuration

```dotenv
# Exact product outputs, lowest cost and lowest hallucination risk.
PROVIDER=cutout
PROVIDER_FALLBACK=fal
CUTOUT_ALLOW_FALLBACK=0

# Quality protection for AI-only worn/editorial looks.
QA_ENABLED=1
QA_MIN_SCORE=7
MAX_ATTEMPTS=2

# Use the largest image size your chosen Gemini model supports only for
# premium/editorial jobs.  Do not upscale a weak input and call it quality.
GEMINI_IMAGE_SIZE=2K
```

Keep `CUTOUT_ALLOW_FALLBACK=0` in production.  The model-free fallback is fine
for a local demo, but it is not reliable enough for white-metal jewellery or
busy customer backgrounds.

## What to optimise next, in order

1. **Build a 30–50 piece acceptance set.** Include rings, earrings, chains,
   kundan/polki, silver, gold, pearls and coloured stones; include clean,
   dim, flash and cluttered inputs.  Keep a simple human verdict for exact
   design, clean extraction and ready-to-post quality.
2. **Tune against that set, not against a few good examples.** Run
   `scripts/try_provider.py` on each representative item and record fidelity
   score, rejection rate, latency and cost.  Change one variable at a time:
   provider/model, prompt, image size or QA threshold.
3. **Use premium candidates selectively.** Two candidates are valuable for
   editorial/model looks, where composition varies.  They do not improve a
   deterministic cut-out path, so do not pay for them there.
4. **Add per-style success dashboards.** Track delivered QA score, retry
   count, refund rate, duration and customer reports by jewellery type and
   style.  Disable a style/model combination when its seven-day failure rate
   crosses your chosen limit.
5. **Improve the input guide.** Ask for a front view plus one side/back angle,
   soft daylight, no flash reflection, no fingers across the piece, and the
   full clasp/band visible.  This raises quality more reliably than a longer
   prompt.

## Useful operating targets

| Metric | Target |
| --- | --- |
| AI fidelity score | at least 7/10; aim for 8+ on the acceptance set |
| Jobs requiring a retry | under 15% |
| Customer refunds / quality reports | under 3% |
| Source capture readiness | 65+ for a main reference |
| Static product output path | cut-out, not generative editing |

The acceptance set matters most: it turns "looks good" into a repeatable
release check whenever you change an image model or a prompt.
