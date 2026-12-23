# Image pipeline: from phone photo to 4K studio picture

23 December 2026. Research and recommendation. The first fixes in section 7 have since been made.

**What this is based on:** published papers, model pages and price pages, plus a reading of our own code. Nothing was run
on our photos and no paid service was called. Steps marked *(our judgement)* have no direct published proof.
Prices are list prices before tax, at Rs 92.40 to the dollar. Full notes and every source are in [notes/](notes/).

## 1. The answer

**Keep the customer's real jewellery pixels, and let AI make everything around them.** Redraw the piece with AI only when
the shot makes that unavoidable, such as a ring on a finger.

- AI models often change the product. In [Photoroom's December 2026 test](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop)
  the best of 15 models kept it correct in 42.9% of pictures. With several jewellery pieces on a person, the average was
  4.8% and the best 9.4%. (Photoroom sells a fix, the scoring was by machine, and the set was deliberately hard.)
- Pasting the real piece keeps its stones and design by construction, and costs far less because few pictures are rejected.
- A 12-megapixel phone photo already has almost as many pixels as a 4K picture. Drawing the piece again at 2K throws that away.

**The trade-off:** a pasted piece keeps the light and reflections of the shop photo, so it can look stuck on. A poor photo
stays poor. That is why photos are graded first (step 1), and why the test in section 7 comes before building everything.

### Your proposed steps, one by one

| Your idea | Verdict | Why |
|---|---|---|
| Remove the background first | **Yes** | But find and crop the piece first, then cut it out at high resolution |
| Improve the product image | **Yes, gently** | White balance, exposure and light noise removal only. Strong AI "enhancers" invent detail |
| Recover missing parts of the product | **Ask for another photo** | AI guesses hidden parts. Never let it invent stones, motifs, clasps or hallmarks |
| Make a 3D render | **No, not in the main pipeline** | See section 4 |
| Enhance quality after that | **Yes, near the end** | Enlarge the background freely, the jewellery carefully |
| Add an influencer | **Yes** | Use a library of ready-made AI people, not a new person each time |
| Style gallery | **Yes** | Use a library of ready-made backgrounds. This is the biggest cost saving |

## 2. The pipeline

```text
 phone photo(s)
      |
 1. CHECK      blur, glare, size of piece in pixels ----- bad -----> ask for a new photo
      |
 2. KEEP       store the full-size original, never overwrite it
      |
 3. FIND       locate the piece; mark hand / bust / tag; crop from the FULL-SIZE photo
      |
 4. CORRECT    white balance, exposure, light noise removal (same change over the whole piece)
      |
 5. CUT OUT    2048 px cut-out on the crop, clean the edges  ----->  MASTER CUT-OUT (saved, reused for every look)
      |
      +-------------------------------+--------------------------------+
      |                               |                                |
 ROUTE A: no person              ROUTE B: person,                ROUTE C: person,
 white, studio, macro,           piece faces the camera          piece wraps the body
 flat lay, shop display          pendant, front necklace,        ring, bangle, bracelet
      |                          studs, drops, maang tikka              |
 ready-made background           ready-made AI person            ready-made AI person
 + real piece                    + real piece                    + AI draws the piece
 + shadow, reflection            + AI paints only shadow         + strict check
      |                            and contact edge              + repair only the faulty crop
      |                               |                                |
      +-------------------------------+--------------------------------+
      |
 6. CHECK      compare with the master cut-out ---- fail ----> repair once, then Route A or refund
      |
 7. 4K         enlarge the scene; the real piece goes in at its own full resolution
      |
 8. FINISH     check again, colour profile, AI label on person looks, save JPG / PNG
```

Steps 1 to 5 run **once per upload**. Every extra look then reuses the master cut-out.

## 3. Which tool for each step

| Step | Use | Licence | Price |
|---|---|---|---|
| 1. Check | OpenCV (partly built in `preprocess.py`) | free | 0 |
| 3. Find | [SAM 3](https://github.com/facebookresearch/sam3) with a word such as "necklace"; separate prompts for hand, bust, tag | SAM License, no commercial ban found | [$0.005](https://fal.ai/models/fal-ai/sam-3/image) |
| 4. Correct | OpenCV; white balance from a white sheet of paper in the photo | free | 0 |
| 5. Cut out | [BiRefNet_HR](https://huggingface.co/ZhengPeng7/BiRefNet_HR) at 2048 px, or fal's BiRefNet to start without a GPU | MIT | about $0.003 (estimate) |
| 5. Clean edges | [PyMatting](https://github.com/pymatting/pymatting) foreground estimation, on edge pixels only | MIT | 0, runs on CPU |
| A. Backgrounds | Made once with any good image model, approved by a person, then reused | n/a | about $15 once for 300 candidates |
| B. Contact and shadow | [FLUX 3.1 with a mask](https://docs.bfl.ai/flux_3_1/flux31_image_edit): its guide says masked areas stay pixel-identical. Compare with Nano Banana 3's mask | paid API | $0.06 at 2K |
| C. Draw the piece | Test Seedream 5.0 Flash first, then Nano Banana 3, Seedream 5.0 Pro, GPT-Image-2.5 | paid API | $0.027 on fal; $0.0504 at 2K |
| 7. Enlarge the scene | [SeedVR2](https://fal.ai/models/fal-ai/seedvr/upscale/image) | Apache-2.0 | about $0.013 |
| 7. Enlarge the piece, if needed | Ordinary resize up to 2x; [Topaz Precision](https://fal.ai/models/topaz/upscale/image/precision/llms.txt) above that | paid API | $0.08, rarely needed |

**Do not use commercially without a licence** (non-commercial terms): self-hosted BRIA RMBG-2.0 and 3.0, ZIM, SAM2Matting,
FlowDIS, SUPIR, HYPIR, LBM relighting, IC-Light V2, Qwen-Image-2.1 weights, Afifi's white-balance code.

**Check ours too:** the code of IS-Net, our current cut-out model, is Apache-2.0, but we could not confirm the terms of the
"general use" weights that `scripts/get_cutout_model.py` downloads.

### Cutting the piece out carefully

This step decides the quality of everything after it.

1. **Crop before shrinking.** A 4000 px photo squeezed to 1024 px turns a 3 px chain link into less than 1 px.
2. **Use SAM 3 only to find the piece**, not for the final edge. The SAM family is [measurably weak on thin, branching
   shapes](https://arxiv.org/abs/2412.04243) (earlier SAM versions; SAM 3 was not tested).
3. **Cut at 2048 px.** BiRefNet_HR scores .925 at 2048 px against .876 at 1024 px. Our current IS-Net type scores .799 on a
   related test set, so the two are not exactly comparable.
4. **Check the holes.** Openings in jaali work and chain loops must show the new background, not the old one.
5. **Keep stones solid.** Do not make diamonds semi-transparent; they look washed out on a new background *(our judgement)*.
6. **Replace colour only on the edge**, to remove skin or velvet tint. Leave the inside exactly as photographed.
7. **Give the customer a keep / erase brush** for the hard cases.

### Better light without changing the piece

Take only the soft, blurred brightness from an AI-relit copy and add it to the real photo. Keep the real photo's fine detail
and colour. The idea is published as [Hi-Light](https://arxiv.org/html/2601.23167v1) for video; using it on jewellery is
*our judgement*. It adds about $0.03. It cannot create new sparkle or fix blown-out glare.

### Honest 4K

Divide the width of the piece in the final picture by its width in the original photo:

| Enlargement | What to do *(cut-offs are our judgement)* |
|---|---|
| up to 1x | True 4K |
| 1x to 2x | Ordinary resize |
| 2x to 4x | Topaz Precision, and tell the customer |
| above 4x | Do not call it 4K; ask for a closer photo |

SeedVR2's authors warn that it ["tends to overly generate details"](https://arxiv.org/html/2506.05301) on inputs that are
already fairly clean. Use it on backgrounds and people, and on the piece only in Route C, followed by a second check.

## 4. Why not 3D?

With 1 to 3 photos, a 3D model is a guess. It would put invented shapes between the real photo and the final picture.

- The makers of two leading models, [TRELLIS.2](https://arxiv.org/abs/2512.14692) and [SAM 3D](https://arxiv.org/abs/2511.16624),
  say small or thin detail gets lost.
- They do not reproduce how a diamond bends light. That needs a real gem material in a ray tracer.
- Proper photo-based 3D used about 80 to 230 controlled photos in the studies we found, and still struggles with polished metal.
- It adds roughly $0.20 to $1.20 per piece and still needs an AI edit afterwards.

We found no measured test on jewellery, so this rests on nearby evidence. It would change if a model kept 9 of 10 real pieces correct.

**Sell 3D and 360 separately instead:**
1. **Slow turntable video from a phone.** Take 24 to 36 frames and show a drag-to-spin viewer. Real, and almost free.
2. **The jeweller's CAD file.** Render it in Blender with real gem materials. Here 3D is the best option.
3. **Short AI video** from an approved picture, labelled as illustrative.

## 5. Influencers and styles

**Build two libraries once, then reuse them.**

- **People:** about 48 approved pictures (8 invented people, 3 looks, 2 framings) with bare neck, ears and hands. About $24
  of generation at 10 candidates each. Never base a face on a real person.
- **Backgrounds:** about 30 approved scenes covering the five looks without a person, each in the camera angles jewellery is
  photographed from (straight on, 45 degrees, top-down). About $15.

Store with each one: where the piece goes, pixels per millimetre, light direction, and which jewellery types suit it.
Ask the jeweller for one real measurement so size on the body is right.

**One piece per picture on a person.** For a necklace set, add the necklace and earrings one at a time.

**Checking**
- Do not trust one "count the stones" question. In a [2025 test](https://arxiv.org/pdf/2510.04401), vision models counted 1 to 20
  plain shapes exactly right at most 60% of the time.
- Compare enlarged, lined-up crops of the original and the result. Ask narrow questions such as "is the clasp the same?".
- In Routes A and B the check is mostly arithmetic: the pasted pixels must still be there.
- Repair only the faulty crop, not the whole picture. A full redraw can fix one stone and break another.

**Labels in India** (get a lawyer's view)
- [ASCI's guidelines](https://www.ascionline.in/wp-content/uploads/2026/09/Guidelines-for-Responsible-Labelling-of-Synthetically-Generated-Content-in-Advertising.pdf)
  make a label mandatory for AI influencers in ads. Decorative backgrounds and light or colour correction need none. They
  start three months after publication; [one law firm](https://www.khaitanco.com/sites/default/files/2026-10/Ergo_ASCI%20Guidelines%20on%20SGC%20Labelling_12%2010%202026.pdf)
  gives **29 December 2026**.
- The [IT Rules](https://www.meity.gov.in/static/uploads/2026/02/550681ab908f8afb135b0ad42816a1c9.pdf) also require labels and
  embedded data on realistic AI people, for tools they cover. Whether they cover us is a legal question.
- For marketplace main pictures, use Route A on white. We could not find official Flipkart or Meesho rules on AI pictures.

## 6. Cost

Cost per **accepted** 4K picture, including rejected attempts. Excludes GST, payment fees and storage.

| Route | 70% pass | 50% pass | 30% pass |
|---|---|---|---|
| **A.** Real piece on a ready-made background | Rs 0.7 | Rs 0.7 | Rs 0.7 |
| **A+.** Real piece on a new AI background each time | Rs 6.6 | Rs 6.6 | Rs 6.6 |
| **B.** Person, real piece pasted | Rs 10 | Rs 13.5 | Rs 21 |
| **C.** Person, AI draws the piece (Seedream 5.0 Flash) | Rs 6 | Rs 7.5 | Rs 11 |
| **C.** Same with Nano Banana 3 | Rs 10 | Rs 13 | Rs 21 |
| *Drawing directly at 4K, for comparison* | *Rs 20* | *Rs 27* | *Rs 43* |

- Route A assumes a usable cut-out. The pass rate does not apply because the piece is not redrawn.
- B should pass more often than C because the piece is locked, but nobody has measured this on jewellery. If C passes
  often enough it is cheaper than B, and the test will tell us.
- Our cheapest pack earns Rs 40 per credit. Gehna Photo charges [Rs 40 to 75 per picture](https://gehnaphoto.com/).
- Weakest inputs: fal's BiRefNet price (its page currently shows $0; a fal guide says $0.000575 per second) and whether
  SeedVR2 bills input or output pixels (we assumed output).

**Keeping it cheap, biggest saving first**
1. Reuse backgrounds and people instead of generating them for each picture.
2. Reuse the master cut-out for every look.
3. Enlarge only pictures that passed the check.
4. Use Google's batch mode for overnight bulk orders: half price, up to 24 hours.
5. Stay on APIs. Our own GPU only pays off at roughly 19,000 pictures a month.

## 7. What to change in our code, in order

**First fixes (done on 23 December 2026, committed as `3133319`)**

| # | Change | Where |
|---|---|---|
| 1 | The piece keeps its full detail, up to 4096 px. The browser shrank photos to 2560 px and the upload saved a 2048 px copy, so the full photo was lost before the pipeline ran | `shrink.ts`, `preprocess.py` |
| 2 | Phone photos up to 65 megapixels and 30 MB are accepted | `config.py`, `studio.tsx` |
| 3 | No more warming gold, cooling silver or boosting saturation | `preprocess.py`, `scenes.py` |
| 4 | Approved photo backgrounds in `assets/backgrounds/<look>/` replace the drawn ones. **No photos exist yet**: making them costs about $15 once | `scenes.py` |
| 5 | Cut-outs are built at their delivery size, 2048 or 4096 px, not stretched from 2400 px | `scenes.py`, `cutout.py` |

Stored uploads are now larger, and a 4K cut-out takes more time and memory than before. White balance still adjusts each
photo from its own bright areas, which can shift gold when the piece fills the frame.

**Then**

| # | Change |
|---|---|
| 6 | SAM 3 and BiRefNet at 2048 px, with the edge clean-up |
| 7 | Make Route A the default for looks without a person. This reverses today's order, where AI draws first and the cut-out is the fallback |
| 8 | People library, then Route B, then Route C with crop repair |
| 9 | AI label and embedded data on person looks |
| 10 | Move off `gemini-2.5-flash-image`: Google lists its shutdown as 15 March 2027 at the earliest. Drop GPT Image 2 from the test list: it ends 10 February 2027 |

### The test that decides it

**Use real shop photos.** The pictures we opened in `samples/` are clean, professional shots, so every method will look better
on them than it will for customers. Collect about 40 pieces, 10 each of necklace or pendant, earrings, ring and bangle, shot on
phones: in a hand, on a bust, on a tray, with a tag.

| Question | Compare | Rough cost |
|---|---|---|
| Which cut-out is best? | IS-Net now, BiRefNet_HR, SAM 3 + BiRefNet_HR, RMBG-3.0 | $1 to 2 |
| Does a pasted piece look like a studio photo? | Route A against today's AI drawing | $5 to 10 |
| Which model for people? | Five models drawing the piece, two pasting it | $14 to 25 |

Let two jewellers judge without knowing which is which: *same piece? would you post it?*

**If jewellers say Route A looks stuck on**, add the soft relight from section 3. If that still fails, keep AI drawing for the
styled looks and use Route A for marketplace white only.

## 8. Reading list

**Cutting out**
- [BiRefNet-V2](https://arxiv.org/abs/2611.11272) (2026) and [BiRefNet code](https://github.com/ZhengPeng7/BiRefNet): our recommended family. V2 has no general-use weights yet
- [SAM 3](https://arxiv.org/html/2511.16719) (2025): find objects by name
- [Highly Accurate Dichotomous Image Segmentation](https://arxiv.org/abs/2203.03041) (2022): the DIS5K benchmark, and IS-Net, our current model
- [LawDIS](https://arxiv.org/html/2508.01152v1) (ICCV 2025): evidence for refining close-up windows
- [Quantifying the Limits of Segmentation Foundation Models](https://arxiv.org/abs/2412.04243) (WACV 2026): why thin shapes fail
- [Fast Multi-Level Foreground Estimation](https://arxiv.org/abs/2006.14970) (2020): removes background colour from edges
- [TOM-Net](https://arxiv.org/abs/1803.04636) (CVPR 2018): cutting out transparent objects

We found no paper on cutting out jewellery specifically.

**Restoring, lighting and 4K**
- [The Perception-Distortion Tradeoff](https://arxiv.org/abs/1711.06077) (CVPR 2018): proof that "prettier" and "more faithful" pull apart
- [SeedVR2](https://arxiv.org/html/2506.05301) (2025): the enlarger, including its own warning
- [Hallucination Score](https://arxiv.org/html/2507.14367v2) (2025): measuring invented detail
- [Hi-Light](https://arxiv.org/html/2601.23167v1) (2026): relighting that keeps fine detail

**Jewellery on people, and repair**
- [Shining Yourself](https://arxiv.org/html/2503.16065v1) (CVPR 2025): jewellery try-on; necklaces are hardest
- [OmniTry](https://arxiv.org/html/2508.13632v1) (NeurIPS 2025): 12 wearable types without masks
- [Virtual Ring Try-On](https://arxiv.org/pdf/2606.28792) (2026): places the real ring pixels on a hand
- [RefineAnything](https://arxiv.org/html/2604.06870) (2026): repairing an enlarged crop
- [awesome-jewelry-ai](https://github.com/formanova-ai/awesome-jewelry-ai): a vendor's list of jewellery AI work

**3D**
- [TRELLIS.2](https://arxiv.org/abs/2512.14692) (2025) and [SAM 3D](https://arxiv.org/abs/2511.16624) (2025): leading photo-to-3D models and their stated limits
- [3DReflecNet](https://arxiv.org/abs/2605.10204) (CVPR 2026): how shiny and clear objects break 3D reconstruction

**Existing products**
- [Photoroom's product accuracy test](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop) and [its check-and-repair loop](https://www.photoroom.com/blog/introducing-photoroom-fidelity-layer-for-image-editing)
- [Gehna Photo](https://gehnaphoto.com/): publishes no AI model, output size or accuracy promise, so its pipeline is unknown
- [GehnaFrame](https://gehnaframe.in/) and [Jewels AI](https://jewelsai.in/pricing): Indian rivals, roughly Rs 30 to 56 per picture

## Detailed notes

[Extraction](notes/01-extraction.md) · [Restoring, light and 4K](notes/02-restore-relight-4k.md) · [3D](notes/03-3d.md) ·
[People and scenes](notes/04-models-and-scenes.md) · [Competitors and cost](notes/05-competitors-and-cost.md)
