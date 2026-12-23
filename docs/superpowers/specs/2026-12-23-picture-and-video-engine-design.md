# Picture and video engine: design and build order

Status: waiting for the owner's approval. Builds on `2026-12-23-hybrid-image-quality-design.md`.

## Goal

Studio-quality jewellery pictures (Gehna Photo is the inspiration, never copied), and later video, at the lowest cost per
picture that a customer actually accepts. No dependence on a single AI company. New workflows must be easy to add.

Not goals now: training our own model, buying a GPU, splitting into microservices.

## What the research says

- In Photoroom's test of 850 products, the best models kept every product detail in only 27-29% of pictures. The three
  best were within 2 points of each other. An open model (FLUX.2 Klein 9B) managed 16.8%. Adding a step that finds and
  corrects mistakes raised the best result from 29% to 38%. (Photoroom sells that step. Jewellery was included but not
  reported separately.) https://photoroom.com/blog/top-editing-image-models-maintain-product-details-only-28-of-the-time
- So the steps around the model matter more than which top model we pick, and rejected pictures cost more than AI calls.
- GPU rental: RTX 4090 at $1.34/hour serverless, $0.89/hour always on. https://www.runpod.io/pricing
- Licences: Qwen-Image-Edit-2511 is Apache 2.0. FLUX.2 dev, and reportedly Qwen-Image-2.1, need a paid licence or are
  non-commercial. Check the licence of every model and add-on before using it.

## Approaches

| | A. AI services by API | B. Our own ComfyUI on rented GPUs | C. Our engine, API first, ComfyUI can plug in |
|---|---|---|---|
| Cost at low volume | Pay per picture only | Low per picture, plus start-up time and upkeep | Same as A |
| Quality today | Best models | Open models; weaker in the test above | Best models |
| New workflows | Limited to what the service offers | Very flexible | Flexible: steps are our code, ComfyUI can be one step |
| Main risk | Tied to one company | Upkeep, licences, slow first picture | A little more code of ours |

**Chosen: C.**

ComfyUI is added later as one more provider class, called through its API with a saved JSON workflow. Add it when one of
these is true:
- about 12,000 or more AI pictures a month (an always-on 4090 is about $640 a month, the price of about 12,700 Gemini
  2K pictures);
- we need something no service offers, such as a trained house style;
- a test on our own photos shows an open model passing the check about as often as the paid one.

## The picture engine

Each look is a **recipe**: data that names the steps and the model for each step.

    clean photo -> draw -> check -> fix -> check -> finish (size, white background, colour)
                                      \-> exact piece (product looks) or refund (looks with a person)

1. **Model per look.** One table, editable by an admin: for example a low-cost model for product looks, a premium model for
   bridal. The model test decides the values.
2. **Fix instead of redraw.** Today a rejected picture is redrawn from nothing. Instead, send the rejected picture, the
   customer's photo and the exact faults, and ask for only those faults to be corrected. Redraw when the piece is badly
   wrong. Same number of AI calls as today.
3. **Real detail up to 4K.** Today the app takes the default 1K picture and stretches it to 2048 or 3072 px. Instead: draw
   at 2K, check, then enlarge to 4K with an AI upscaler (SeedVR, $0.001 per megapixel, about $0.013 for a 3072x4096
   picture), and check again because an upscaler can invent stone detail. Compare with drawing at 4K directly.
4. **A second AI company.** Bring the fal.ai connection up to date so it accepts several reference photos and today's edit
   models. If Google is down, raises prices or closes the account, one setting changes.
5. **Cost record.** Save every AI call: look, model, price, seconds, passed or not. The admin page shows cost per accepted
   picture and pass rate per look and model.
6. **Spending limit.** A daily limit. When it is reached, new AI jobs are refused before the customer is charged.

### Models to test, with two photos of each piece

| Model | Where | Price for one picture | Photos accepted |
|---|---|---|---|
| Gemini Nano Banana 3 | Google | $0.0504 at 2K, $0.113 at 4K | up to 14 in total |
| Seedream 4.5 edit | fal.ai | $0.04, up to 4096 px (its page is inconsistent on the maximum) | 10 |
| FLUX.2 pro edit | fal.ai | about $0.105 at 2K 3:4 with two photos | 9 |
| Gemini 3 Pro Image | Google | $0.134 at 2K, $0.24 at 4K | up to 14 in total |

Sources: https://aistudio.google.com/docs/pricing, https://aistudio.google.com/docs/image-generation and each model's page on
fal.ai. `gemini-2.5-flash-image`, the current default, is limited to about 1K and is reported to shut down in March 2027.

## Video

Always start from a picture that already passed the check. Never go straight from a phone photo to video.

- **Motion clip, no AI:** slow zoom, pan and light sweep made with ffmpeg. No AI cost, and the piece cannot change.
- **AI clip:** 5 seconds, image-to-video. Test Wan 3.0 ($0.05/s) and Kling 2.6 ($0.07/s) first; Kling 3 Pro ($0.14/s) as
  premium. https://fal.ai/pricing. Several frames go through the same check. Refund if it fails.

## Build order

| Phase | What | Ready when |
|---|---|---|
| 0. Model test | Extend `scripts/compare_models.py` to take 2-3 photos per piece and fal.ai models; owner adds keys and photos | A model is chosen per look |
| 1. Picture engine | The six items above | Pass rate and cost per accepted picture are visible in admin |
| 2. Workers and storage | Job list in Postgres, separate worker process, private signed picture links | Two workers never take the same job |
| 3. Models and brand kit | AI-made men and women, saved poses; logo, colours, backgrounds; logo and text added by code | Same model looks the same across a set |
| 4. Video | Motion clip first, then AI clip | A clip from an approved picture, priced in credits |
| 5. ComfyUI | Only when a condition above is met | Beats the paid model on our own photos and cost |

Phase 1 can be built with fake AI, but its settings can only be tuned with a real key. Each phase gets its own plan.

## Decisions left to the owner

- Video credit prices. Proposal: motion clip 1 credit, 5-second AI clip 3 credits.
- Refund policy stays as it is: no accepted picture, no charge.
