# Design: hybrid image pipeline

Date: 2026-12-23. Status: draft, waiting for approval.

## Intent

Pictures from the studio are not good enough. A jeweller should be able to upload an ordinary shop
snapshot (in a hand, on a bust, in bad light) and get a picture at the level of the examples on
gehnaphoto.com, without the jewellery turning into a different piece. Gehna Photo is inspiration
for the kinds of picture, not something to copy: no reuse of their images, wording or brand.

## Goals

- AI draws the picture by default, for every look.
- A picture that fails the match check is never delivered as a success.
- The exact-pixels cut-out stays available when the piece must not change.
- The model and prompts are chosen by testing on the owner's own photos.

## Non-goals

- Video, virtual try-on, training our own model.
- Changing credit prices or packs.

## Would make this a failure

- Beautiful pictures with changed stone counts, colours, metal or shape.
- A customer paying for a picture the check rejected.
- A standard job costing more to make than the credit earns.

## Approaches

1. **Better cut-out only.** Free, exact piece. Cannot fix angle, light, blur or hands. Too low a ceiling.
2. **AI for everything.** Best looks. Details can change, with nothing to fall back on.
3. **Hybrid (chosen by the owner).** AI draws, a check compares, cut-out is the exact option and the fallback.

## How it works today

- `apps/api/app/pipeline/engine.py` asks the configured provider chain. With `PROVIDER=cutout`,
  the nine scene looks are cut-outs and only the looks with a person use AI.
- A Gemini renderer, layered prompts (`prompts.py`), a vision match check (`pipeline/qa.py`),
  retries and multi-angle input already exist.
- A render that fails the check but scores 5 or more is still delivered (`QA_FAIL_FLOOR = 5`,
  `QA_MIN_SCORE = 7`).
- If the check itself cannot run, the render passes unchecked.
- The fallback provider is used only when the first one errors, not when the check fails.

## Design

### Stage 1: choose the model (before any product change)

- A script renders a folder of 5 to 10 real photos through each candidate model and writes one
  side-by-side page: original, each result, match score, seconds, estimated cost.
  Build on `scripts/try_provider.py`.
- Candidates come from the model list the API key can use (`scripts/check_provider.py`):
  the current `gemini-2.5-flash-image`, the newest Flash image model, the newest Pro image model.
- Owner picks by eye. Record the choice and the measured cost.
- Stop here if no model keeps the pieces faithful enough; revisit the design.

Needs: a Gemini API key with billing, in `.env`, and the photos in `samples/` (gitignored).

### Stage 2: hybrid routing and the check

- Every look goes to the AI renderer first. New job option **Exact piece** (scene looks only)
  goes straight to the cut-out.
- AI render: check it. Fail: retry once with the listed problems. Fail again: use the cut-out for
  scene looks and tell the customer; for looks with a person, fail the job and refund.
- Remove the "deliver anything scoring 5+" path.
- Check cannot run: retry the check once, then treat as a failed check.
- AI service down: same fallback as a failed check.
- Check compares larger crops (above today's 1024 px) and answers stone count, stone colour,
  metal colour, shape and missing or added parts separately; any one "no" fails.
- (Builder's call) The check may answer "can't tell" for stone count on dense work; that alone
  does not fail. For the other questions, "can't tell" fails.
- (Builder's call) The check is tested too: the owner marks each stage 1 result "same piece" or
  "changed". Target on that set: no changed piece passes, and at most 15% of good ones are rejected.
- (Builder's call) Where the cut-out cannot separate the piece (bust, model, busy background),
  the job fails with a refund and the usual retake advice. No AI clean-up before a cut-out,
  because the result would no longer be the exact pixels. Exact piece behaves the same way.
- When the cut-out replaces a failed AI picture, the customer pays 1 credit (owner's decision).
  (Builder's call) A Premium job therefore gets 1 of its 2 credits back.
- Without an AI key the app behaves as it does now.

### Stage 3: recipes

Rewrite the scene text of four existing looks, taking directions from the examples seen.
No new looks (builder's call):

| Existing look | Direction |
|---|---|
| `macro` | black with edge lighting |
| `flatlay` | ivory silk |
| `white` | white with reflection |
| `closeup` | model cropped to neck, ear or hand |


- Keep the viewing angle of the reference unless extra angle photos were supplied. Gehna turns
  pieces to new angles; that is where invented detail comes from.
- Tune against the same test photos. Admin prompt overrides keep working.

### Stage 4: full set and before/after

- One button makes those four looks from one upload,
  one credit each, each checked on its own.
- The result screen shows the original against the result with the existing
  `apps/web/components/Compare.tsx`.

## Cost limits

- Standard: at most 2 AI renders per job. Premium: at most 4.
- 2K output by default. 4K only if stage 1 shows that premium still makes money with it.

## Testing

Unit tests with a fake provider and fake check for each routing path: pass, retry then pass,
fail then cut-out, fail then refund, check unavailable, exact option. Real models are judged in
stage 1 and 3 by the owner, not by automated tests.

## Left to the builder

Script output layout, field names, database migration for the job option, screen wording.

## Privacy

Customer photos go to Google under this design for every look unless Exact piece is chosen.
The privacy page should say so.
