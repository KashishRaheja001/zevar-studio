# On-model and styled jewellery pictures: models, methods, rules (checked 23 December 2026)

Reading guide: prices are list prices in USD, before tax. "Vendor" means the source sells something related. Items marked **unverified** could not be confirmed on a primary page. Most web pages were read through a summarising fetch tool, so re-check any price on its page before putting it in code. The ASCI and MeitY PDFs, the ring try-on paper, the counting paper, the BytePlus tutorial and the GitHub licence files were read directly as text.

## 1. Which image-edit models are current, and what do they cost?

### Takeaway
The planned test list is out of date. GPT Image 2 shuts down on 10 February 2027, and Seedream 5.0 Pro/Flash/5.5, FLUX 3.1 and GPT-Image-2.5/2.6 now exist. The strongest first candidates are Seedream 5.0 Flash and Pro, Nano Banana 3, FLUX 3.1 Image and GPT-Image-2.5 Sunburst.

### Cited Findings

**Price per output picture**

| Model (ID) | 1K | 2K | 4K | Reference photos | Reference charge | Status |
|---|---|---|---|---|---|---|
| Nano Banana 3 (`gemini-nano-banana-3`) | $0.0336 | $0.0504 | $0.113 (8K $0.3402) | 14 in total: up to 10 objects + 4 characters | $1.50 per 1M input tokens | Released 8 Dec 2026, no shutdown date |
| Nano Banana 2.1 (`gemini-nano-banana-2.1`) | $0.0336 | $0.0504 | $0.113 | same as above | $1.50 per 1M | Released 6 Oct 2026, no shutdown date |
| Nano Banana 2 (`gemini-3.1-flash-image`) | $0.067 | $0.101 | $0.151 | same as above | $0.50 per 1M | Google says use Nano Banana 3 for new projects |
| Gemini 3 Pro Image (`gemini-3-pro-image`) | $0.134 | $0.134 | $0.24 | 14 in total: up to 6 objects, 5 characters, 3 style | about $0.0011 each | No shutdown date |
| Seedream 5.5 (`dola-seedream-5-5-261028`) | $0.020 | $0.035 | not offered; tops out at 2880x2880 for $0.079 | up to 10 | $0.008 each | Current |
| Seedream 5.0 Pro (`dola-seedream-5-0-pro-260628`) | $0.045 | $0.09 above 2.61M px | not offered; max about 2048x2048 x 1.1025 | up to 10 | first free, then $0.003 | Current |
| Seedream 5.0 Flash (`dola-seedream-5-0-flash-260915`) | $0.018 | $0.018 | not offered; same cap as Pro | limit not confirmed | free | Current |
| Seedream 5.0 Lite (`seedream-5-0-lite-260128`) | n/a | $0.035 | $0.035 (up to 4096x4096) | up to 14 | free | Current in ap-southeast-1; switched off in eu-west-1 on 10 Sep 2026 |
| Seedream 4.5 (`seedream-4-5-251128`) | n/a | $0.04 | $0.04 (up to 4096x4096) | up to 14 | free | No retirement date found |
| FLUX 3.1 Image Fast | $0.015 | $0.04 | $0.11 | 10 (9 with a mask) | free | Released 3 Dec 2026; 25% off until 31 Dec |
| FLUX 3.1 Image Quality | $0.03 | $0.06 | $0.28 | 10 (9 with a mask) | free | as above |
| FLUX 3 Image | $0.048 | $0.10 | $0.607 | 10 | free | Superseded on price by 3.1 |
| FLUX 3 Image Klein (API) | $0.009 | $0.014 | $0.036 | 10 | free | Current, open weights |
| FLUX.2 [pro] | $0.03 first MP | +$0.015 per extra MP | max 4 MP | 8 by API | $0.015 per MP each | No shutdown date |
| GPT-Image-2.6 Sunburst/Flare, 1024x1024 | medium $0.04347, high $0.05268, max $0.21072 | see gaps | up to 8.29M px (3840x2160) | 16 on the edits endpoint | $8 per 1M image tokens | Current |
| GPT-Image-2.5 Sunburst/Flare, 1024x1024 | medium $0.01317, high $0.05268, max $0.21072 | see gaps | above 2560x1440 is "experimental" | 16 | $8 per 1M | Current |
| GPT-Image-2, 1024x1024 | medium $0.05268, high $0.21072 | see gaps | up to 8.29M px | 16 | $8 per 1M | **Shuts down 10 Feb 2027** |
| Qwen-Image-2.1-Turbo (hosted) | $0.016 per image, Singapore | not split by size in what I saw | native 2K | up to 10 (model README) | not checked | Current |

Sources for the table:
- Google prices — [Gemini pricing](https://aistudio.google.com/docs/pricing). Dates — [Gemini deprecations](https://aistudio.google.com/docs/deprecations). Reference limits — [Gemini image guide](https://aistudio.google.com/docs/image-generation)
- Seedream prices — [ModelArk pricing](https://ai.byteplus.com/ark/region:ap-southeast-1/docs/model-pricing). Sizes and features — [ModelArk image tutorial](https://docs.byteplus.com/docs/en/modelark/image-generation-tutorial.md). Deprecations — [ModelArk deprecations](https://ai.byteplus.com/ark/region:ap-southeast-1/docs/model-deprecation-notice). The 10- and 14-photo limits come from search extracts of [the ModelArk docs](https://docs.byteplus.com/en/docs/modelark/image-generation-api); I could not open that table myself.
- FLUX prices — [BFL pricing](https://bfl.ai/pricing). Limits and release dates — [BFL release notes](https://docs.bfl.ai/release-notes). Sizes — [FLUX 3.1 overview](https://docs.bfl.ai/flux_3_1/flux31_image_overview)
- OpenAI per-image estimates and sizes — [image guide](https://developers.openai.com/api/docs/guides/image-generation). Token prices — [pricing](https://developers.openai.com/api/docs/pricing). 16-image limit — [edits reference](https://developers.openai.com/api/reference/resources/images/methods/edit/)
- Qwen hosted price — search extract of [Alibaba Cloud model page](https://www.alibabacloud.com/help/en/model-studio/qwen-image-2-1-turbo)

**Shutdowns to act on**
- `gpt-image-2` ends 10 Feb 2027; replacement is GPT-Image-2.6 Sunburst or Flare. `gpt-image-1.5` and `gpt-image-1-mini` ended 1 Dec 2026, and `gpt-image-1` ended 23 Oct 2026 — [OpenAI deprecations](https://developers.openai.com/api/docs/deprecations)
- `gemini-2.5-flash-image` ends 15 Mar 2027. All Imagen 4 models ended 17 Aug 2026. The `gemini-3-pro-image-preview` and `gemini-3.1-flash-image-preview` IDs ended 25 June 2026 — [Gemini deprecations](https://aistudio.google.com/docs/deprecations)

**Batch discounts**
- Google Batch halves Nano Banana 3 to $0.0252 at 2K and $0.0567 at 4K — [Gemini pricing](https://aistudio.google.com/docs/pricing)
- OpenAI Batch halves image output to $15 per 1M tokens — [OpenAI pricing](https://developers.openai.com/api/docs/pricing)

**Edit features that matter for jewellery**
- FLUX 3.1 masks: black pixels are locked to the first image "so those pixels stay identical to the source"; grey blends; wide grey bands can ghost. Bounding boxes (1 to 32) control where objects go, but are not a pixel lock — [FLUX 3.1 edit guide](https://docs.bfl.ai/flux_3_1/flux31_image_edit), [overview](https://docs.bfl.ai/flux_3_1/flux31_image_overview)
- Nano Banana 3 has a hard mask: edits stay in the white area and black pixels are preserved. PNG mask only, base picture 512x512 up to 2K, v1beta API. The page does not say whether extra reference photos are allowed with a mask — [Gemini image guide](https://aistudio.google.com/docs/image-generation)
- GPT Image masking is "entirely prompt-based", so it may not follow the mask shape exactly — [OpenAI image guide](https://developers.openai.com/api/docs/guides/image-generation)
- Seedream 5.0 Pro/Flash and 5.5 offer marker-based editing, layer decomposition and transparent output; Lite and 4.5 do not — [ModelArk tutorial](https://docs.byteplus.com/docs/en/modelark/image-generation-tutorial.md)

**Open-weight licences**

| Model | Licence | Usable in a paid service? |
|---|---|---|
| Qwen-Image-Edit-2511 | Apache 2.0 — [model card](https://huggingface.co/Qwen/Qwen-Image-Edit-2511) | Yes |
| FLUX.2 [klein] 4B | Apache 2.0, about 13 GB VRAM — [model card](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) | Yes |
| FLUX.2 [klein] 9B | FLUX Non-Commercial — [release notes](https://docs.bfl.ai/release-notes) | No, unless licensed |
| FLUX 3 Image Klein | FLUX Kommunity v1.0: commercial output allowed under US$5M yearly revenue including affiliates; not blanket permission for commercial fine-tuning or distribution; 25 to 31 GB VRAM — [model card](https://huggingface.co/black-forest-labs/flux-3-image-klein) | Probably for outputs; read the licence first |
| Qwen-Image-2.1 | Qwen Research Licence, non-commercial only — [LICENSE](https://raw.githubusercontent.com/QwenLM/Qwen-Image-2.1/main/LICENSE) | Not self-hosted. Hosted API is separate |

### Inferences
- Drop GPT Image 2 from the test plan and use GPT-Image-2.5 Sunburst instead. Section 2 shows it scoring slightly above 2.6, and its medium setting is about a third of the 2.6 price.
- Replace "Seedream 4.5 and 5 Lite" as lead candidates with Seedream 5.0 Flash and 5.0 Pro. Keep 5.0 Lite only for its flat $0.035 price up to 4096x4096.
- Replace FLUX.2 pro with FLUX 3.1. At 2K with three references, FLUX.2 pro works out at about $0.12 (0.03 + 3 x 0.015 + 3 x 0.015) against $0.06 for FLUX 3.1 Quality, and it has no documented mask lock in what I read.
- Generate at 2K, check, then enlarge only the approved picture. Paying for 4K on pictures that will be rejected is waste.

### Gaps
- GPT Image prices at 2K and 4K are not in the published table; use OpenAI's calculator.
- Maximum references for Seedream 5.0 Flash not confirmed.
- Nano Banana 3 and FLUX 3.1 are weeks old. I found no independent fidelity test of either.
- The FLUX 3 Image 4K price ($0.607) looks out of line with the other tiers; re-check it.

## 2. How well do these models keep product details?

### Takeaway
No model is reliable. In the best public test the top model passed 42.9% overall, and only 4.8% on average (9.4% at best) when several jewellery pieces were put on a person. The tests come from a company that sells a fix, and none gives a jewellery-only ranking.

### Cited Findings

**Photoroom, July 2026 (human-reviewed)**
- 850 products across clothing, footwear, bags, jewellery and accessories; flat-lay photo turned into a virtual-model picture; same prompt; 2K — [Photoroom](https://photoroom.com/blog/top-editing-image-models-maintain-product-details-only-28-of-the-time)
- Pass rates: Nano Banana 2 29.0%, Nano Banana Pro 28.2%, GPT Image 2 Medium 27.2%, FLUX.2 Klein 9B 16.8%. With Photoroom's own Fidelity Layer: 38.2% — [same](https://photoroom.com/blog/top-editing-image-models-maintain-product-details-only-28-of-the-time)
- Ten trained annotators, at least three per picture, one flag means fail — [same](https://photoroom.com/blog/top-editing-image-models-maintain-product-details-only-28-of-the-time)
- Faults across base models: logo/text 20.1%, missing or changed parts 12.5%, pattern 11.4%, colour 8.1%, added parts 4.8%, material 3.1%, shape 1.5% — [same](https://photoroom.com/blog/top-editing-image-models-maintain-product-details-only-28-of-the-time)
- Limits: no jewellery breakdown, no public data, and the page gives both 3,400 and 4,250 generations without explaining the difference — [same](https://photoroom.com/blog/top-editing-image-models-maintain-product-details-only-28-of-the-time)
- Photoroom itself says 38.2% is "still far from the level of reliability required for fully automated production" (6 Aug 2026) — [Photoroom](https://www.photoroom.com/blog/introducing-photoroom-fidelity-layer-for-image-editing)

**Photoroom, published 1 December 2026 (machine-scored, about 5,700 requests, 15 models)**

| Model | Overall score | Fidelity pass rate |
|---|---|---|
| Seedream 5.0 Pro (fast) | 54.5 | 42.9% |
| GPT-Image-2.5 Sunburst | 54.4 | 38.8% |
| GPT-Image-2.6 Sunburst | 53.4 | 38.2% |
| Seedream 5.0 Flash | 52.3 | 41.1% |
| Nano Banana 2.1 | 49.9 | 29.4% |
| FLUX 3 Image | 49.8 | 33.9% |
| Qwen-Image-2.1-Turbo | 48.6 | 37.8% |
| Nano Banana 2 | 47.8 | 27.1% (set partly chosen to be hard for it) |
| FLUX 3 Image Klein | 46.5 | 31.3% |
| FLUX.2 Klein 4B | 33.4 | 19.8% |

— [Photoroom](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop)

- Jewellery: "on try-on with several pieces of jewelry, one photo each, the average pass rate is 4.8%, and the best model reaches 9.4%." One product with one photo is the easiest case, at 56% to 61% on try-on — [same](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop)
- Named jewellery faults: a dark silver medallion came back bright gold; hand-bent wire links became a standard chain with a clasp the piece never had — [same](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop)
- Speed: Seedream 5.0 Flash about 18 seconds, 5.0 Pro (fast) about 45 seconds — [same](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop)
- Weakness of the scorer: it agreed with annotators on 59% of pictures, and annotators disagreed with each other on 39%. It is too lenient on try-on. The set is deliberately hard, so real rates should be higher — [same](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop)
- July and November numbers must not be compared; requests, tools and pass rules differ — [same](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop)

**Other tests**
- ProductConsistency (June 2026): 174 packaged products in 8 categories, no jewellery. Judge scores out of 10 for product consistency: GPT-Image-1 High 9.01, Nano Banana 8.83, Qwen-Image-Edit-2511 8.46. Mostly tests printed text on packs, and models are old — [arXiv 2606.19103](https://arxiv.org/html/2606.19103)
- Virtual Ring Try-On (June 2026): compares a few examples by eye. Google's "Banana Pro" kept the hand but redrew the ring so it differed from the reference; ChatGPT redrew the whole picture — [arXiv 2606.28792](https://arxiv.org/pdf/2606.28792)

### Inferences
- Price divided by pass rate, as a rough guide only: Seedream 5.0 Flash $0.018 / 0.411 = about $0.044 per passing picture; Seedream 5.0 Pro at 1K $0.045 / 0.429 = $0.105; GPT-Image-2.5 Sunburst high $0.053 / 0.388 = $0.136 (the quality level Photoroom used is unknown). Flash is the obvious cheap first attempt.
- One piece per picture should be a hard product rule for looks with a person. Sets (necklace plus earrings) are where models collapse; build them one piece at a time.
- An automatic fallback to real pixels is not an edge case for jewellery. Plan for it as a normal route.

### Gaps
- No independent jewellery benchmark found. A curated jewellery-AI list also says a standard jewellery fidelity benchmark does not exist — [awesome-jewelry-ai](https://github.com/formanova-ai/awesome-jewelry-ai)
- **Unverified:** a search extract described a small vendor test of nine rings (Nano Banana Pro 88.9% accuracy, Seedream 4.5 58% rejected, stone-count trouble with ByteDance models). [The page](https://asset-manager-marketing.pages.dev/research/head-to-head-comparison) now shows only a placeholder. Do not quote it. It does conflict with Photoroom's Seedream result, so test Seedream on stone counts first.
- Photoroom does not say how extra reference photos change the result.

## 3. Which papers and open systems cover jewellery try-on and faithful insertion?

### Takeaway
Research confirms the task is feasible but not exact, and necklaces are the hardest type. Most open systems sit on FLUX.1 dev weights that are not free for commercial use, so they are useful for ideas rather than as a drop-in part.

### Cited Findings

**Jewellery-specific**

| Work | Year | Key points | Code licence |
|---|---|---|---|
| [Shining Yourself](https://arxiv.org/html/2503.16065v1) (CVPR) | 2025 | Bracelets, rings, earrings, necklaces; about 64k training triplets; needs a rough box; predicts the wearing area. DINO similarity to the reference piece only 38.7, against 35.9 for AnyDoor. Necklaces hardest because chains are often hidden | No code release found |
| [OmniTry](https://arxiv.org/html/2508.13632v1) (NeurIPS) | 2025 | 12 wearable types with no mask; benchmark of 360 pairs; jewellery-only figures appear only in one ablation. Learns size from data, with no size control. Sometimes loses object consistency | Apache 2.0 — [repo](https://github.com/Kunbyte-AI/OmniTry); base-weight licence not checked |
| [Virtual Ring Try-On](https://arxiv.org/pdf/2606.28792) | 2026 | Hand landmarks + ring cut-out + rotate + scale + blend. Uses the real ring pixels. No numeric quality score | None found |
| [PM-Jewelry](https://neurips.cc/virtual/2024/104989) (NeurIPS 2024 listing) | 2024 | Latent diffusion for rings, earrings, necklaces | Not stated |
| [GlamTry](https://arxiv.org/pdf/2409.14553) | 2024 | Try-on for jewellery and watches (listed, not read in full) | Not stated |

**General insertion and product pictures**

| Work | Year | Key points | Code licence |
|---|---|---|---|
| [AnyDoor](https://github.com/ali-vilab/AnyDoor) | 2023 (repo) | Common baseline for object insertion | MIT |
| [IMPRINT](https://arxiv.org/abs/2403.10701) (CVPR) | 2024 | Learns identity first, then compositing | No code confirmed |
| [Insert Anything](https://arxiv.org/pdf/2504.15009) | 2025 | Person, object and garment insertion; needs FLUX.1 Fill and Redux dev weights | MIT code — [repo](https://github.com/song-wensong/insert-anything); weights carry FLUX dev terms |
| [ACE++](https://huggingface.co/ali-vilab/ACE_Plus) | 2025 (repo) | Depends on FLUX.1 Fill dev — [README](https://github.com/ali-vilab/ACE_plus) | No licence file detected in the repo |
| [HiFi-Inpaint](https://arxiv.org/html/2603.02210) (CVPR) | 2026 | Puts a product into a masked person picture; DINO 91.9, against 90.7 ACE++, 89.8 Insert Anything, 63.1 FLUX Kontext. Bottles and jars, not jewellery | Apache 2.0 — [repo](https://github.com/Correr-Zhou/HiFi-Inpaint); built on FLUX.1 dev |
| [ProductConsistency](https://arxiv.org/html/2606.19103) | 2026 | Fine-tuning cut Qwen-Image-Edit-2511 text error from 1.07 to 0.21 | Not stated |

**Ready-made toolkit**
- `libcom` (Apache 2.0, updated 12 Dec 2026) bundles pasting, blending, harmonising, shadow and reflection generation, placement scoring, and insertion modes that keep the pose and view of the pasted object — [repo](https://github.com/bcmi/libcom). Some bundled models have their own terms: its Qwen mode uses Qwen-Image-2.1, which is non-commercial — [Qwen LICENSE](https://raw.githubusercontent.com/QwenLM/Qwen-Image-2.1/main/LICENSE)
- Jewellery masks for training: 4,807 pictures under CC BY 4.0, as described by the list — [awesome-jewelry-ai](https://github.com/formanova-ai/awesome-jewelry-ai)

### Inferences
- Do not train or host an insertion model now. The published gains are on bottles and packs, and the commercial-licence position is poor. Revisit Qwen-Image-Edit-2511 (Apache 2.0) with a jewellery fine-tune once there are a few thousand approved pairs.

### Gaps
- No 2026 paper found that scores commercial models on jewellery try-on.
- FLUX.1 dev licence text was not opened in this pass; treat its commercial use as needing a licence until read.

## 4. When should the customer's real pixels be pasted back?

### Takeaway
Paste-back is the only method that keeps the piece exact by construction, and current APIs now support it through hard masks. It suits pieces seen flat and from the front. It does not suit pieces that wrap around the body or must turn to a new angle.

### Cited Findings
- FLUX 3.1 keeps black-masked pixels identical to the source, and allows up to 9 references alongside the mask — [edit guide](https://docs.bfl.ai/flux_3_1/flux31_image_edit), [release notes](https://docs.bfl.ai/release-notes)
- Blended-mask paste-back works in a published system: RefineAnything reports background error of 0.000 and similarity of 0.9997 outside the edited area, against 0.9061 for Gemini 3 Pro Image Preview and 0.7530 for Qwen-Edit editing the whole frame — [arXiv 2604.06870](https://arxiv.org/html/2604.06870)
- For rings, one paper rotates and scales the real ring cut-out to the finger and says neither ring nor hand is recreated. It describes simple overlays as unrealistic, notes that a compared overlay method cannot handle occlusion, and gives no measured quality score — [arXiv 2606.28792](https://arxiv.org/pdf/2606.28792)
- Necklace chain parts are often invisible on the body, and wearing direction is not precisely controlled, for example a part can end up hidden behind the wrist — [Shining Yourself](https://arxiv.org/html/2503.16065v1)
- Earrings: one try-on vendor notes position shifts at some angles, and hair or face covering the ear as a limit — [BytePlus AR docs](https://docs.byteplus.com/en/docs/byteplus-ar/ar-try-on-features) (search extract)
- Harmonising light while keeping detail is an active topic: R2R aims to preserve original foreground detail (AAAI 2026) — [arXiv 2508.09746](https://arxiv.org/pdf/2508.09746v1.pdf); joint shadow and relighting — [arXiv 2602.21820](https://arxiv.org/html/2602.21820)

### Inferences (engineering judgement, not measured evidence)

| Piece | Paste real pixels? | Why |
|---|---|---|
| Flat pendant | Yes, first choice | One plane, front view; generate the chain or paste it too |
| Front necklace or choker photographed on a bust or laid in a curve | Yes, with a gentle warp | Hide the ends behind neck or hair; needs a matching front base picture |
| Long flexible chain laid flat | Partly | Paste the pendant and front section; the drape must be generated |
| Stud earrings | Yes | Small, front facing; use a base picture with the ear uncovered |
| Drop earrings, jhumka | Yes if photographed hanging | Need a contact shadow and correct ear angle |
| Maang tikka | Yes, front view only | Flat on the forehead; the chain sits in the hair line |
| Ring | Not by default | The band wraps the finger; the reference angle rarely matches. Use generation with checks, or a top view on a flat hand |
| Bangle, kada, bracelet | No | The back half must disappear behind the wrist |
| Nose ring | Test only | Tiny and partly hidden |

Suggested order for a paste-back picture:
1. Pick an approved base picture with a marked anchor point and scale.
2. Place the clean cut-out by a rotate, scale and mild warp.
3. Build a mask: jewellery black (locked), a thin ring around it plus the shadow area white, everything else black.
4. Ask FLUX 3.1 to paint only contact shadow, skin contact and hidden chain ends.
5. Paste the original jewellery pixels once more and apply at most one overall brightness and warmth change to the piece. Never use a generative relight on it.
6. Compare the final jewellery area with the cut-out; if they differ beyond the allowed tone change, reject.

- The same method covers all styled looks without a person: place the cut-out and generate only the scene, shadow and reflection around it. This removes the fidelity problem for marketplace white, studio, black macro, flat lay and shop display when the original camera angle is acceptable.
- Real risk: polished metal reflects its old surroundings, so a pasted piece can look stuck on. This needs a visual test on real pieces before launch.

### Gaps
- No controlled study found comparing paste-back with full generation for jewellery, either on fidelity or buyer preference.
- FLUX's pixel lock is a vendor statement; verify by subtracting output from input.

## 5. Do correction passes work, and what do they cost?

### Takeaway
Yes. Fixing a small enlarged crop beats regenerating the whole picture, because the model gets more pixels to work with and everything else stays untouched. Simply generating more copies and picking the best helps less for its cost.

### Cited Findings
- RefineAnything crops and enlarges the faulty region, repairs it, then pastes it back. Against Gemini 3 Pro Image Preview on reference-based repair: error 0.020 against 0.031, DINO 0.793 against 0.771. Removing the crop step made detail worse (LPIPS 0.177 against 0.155). Small test: 67 cases — [arXiv 2604.06870](https://arxiv.org/html/2604.06870)
- The same paper says very small target regions remain hard — [arXiv 2604.06870](https://arxiv.org/html/2604.06870)
- OmniRefiner (Nov 2025) uses a reference crop to repair local detail: DINOv2 0.946 against 0.872 for Nano Banana and 0.879 for Seedream 4.0. A person must choose the region and reference patch — [arXiv 2511.19990](https://arxiv.org/html/2511.19990)
- Neither repo shows a detected licence ([OmniRefiner](https://github.com/yaoliliu/OmniRefiner), [RefineAnything](https://github.com/limuloo/RefineAnything)), so use the idea, not the code. RefineAnything is built on Qwen-Image-Edit-2509 — [arXiv 2604.06870](https://arxiv.org/html/2604.06870)
- Photoroom's inspect, diagnose, correct loop raised passes from 29.0% to 38.2% (vendor figure, human-reviewed) — [Photoroom](https://www.photoroom.com/blog/introducing-photoroom-fidelity-layer-for-image-editing)
- Best of four: human reviewers passed 49% of a best-of-four system against 43% for the same system with one attempt. Best of five models scored 66.3% by machine, but the same scorer picked and graded, so it is inflated — [Photoroom](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop)

### Inferences
- Four times the generation cost for about 6 points (human-checked) is poor value. Prefer one cheap attempt, one targeted crop repair, then paste-back.
- Example repair cost: a 1K crop edit is $0.0336 on Nano Banana 3, $0.03 on FLUX 3.1 Quality or $0.018 on Seedream 5.0 Flash (prices in section 1).
- Example worst-case looks-with-a-person cost: Seedream 5.0 Flash first attempt $0.018 + crop repair $0.0336 + FLUX 3.1 Quality 2K masked fallback $0.06 = about $0.11 in generation, before checks and enlargement.
- Change today's retry. Sending the fault list with a full new generation can fix one stone and break another. Send only the crop, with the matching crop of the customer's photo.

### Gaps
- No published result for crop repair on gemstones or prongs.

## 6. How should reusable AI people and piece size be handled?

### Takeaway
Create a small library of approved base pictures once, with bare ears, neck and hands, and reuse them. Store the scale and anchor points with each picture, because no current model accepts a size in millimetres.

### Cited Findings
- Nano Banana 3 accepts up to 4 character references alongside 10 object references — [Gemini image guide](https://aistudio.google.com/docs/image-generation)
- OpenAI lists keeping recurring characters consistent as a known weakness — [OpenAI image guide](https://developers.openai.com/api/docs/guides/image-generation)
- FLUX 3.1 bounding boxes set where an object goes and how large it is — [edit guide](https://docs.bfl.ai/flux_3_1/flux31_image_edit)
- Size-aware try-on research covers garments, not jewellery: [FitVTON, 2026](https://arxiv.org/html/2606.12012v1). OmniTry has no size control — [arXiv 2508.13632](https://arxiv.org/html/2508.13632v1)
- The ring paper scales by finger width divided by ring width — [arXiv 2606.28792](https://arxiv.org/pdf/2606.28792)

### Inferences
- Suggested library: 8 people x 3 looks x 2 framings = 48 approved pictures. At 10 candidates each, 480 pictures at Nano Banana 3 2K cost about $24 once. Reuse then needs only a masked edit per customer picture, not a new person.
- Fixing the base picture also fixes identity, skin, clothes and pose, so the only thing left to check is the jewellery.
- Store for each base picture: anchor points (ear lobes, neck curve, finger, wrist, forehead), pixels per millimetre at each anchor, light direction, allowed piece types, and a hair/clothing layer that sits in front of the piece.
- Ask the jeweller for one real measurement (height of pendant or earring, inner diameter of bangle, ring size). Then size in pixels = millimetres x pixels per millimetre. If no measurement is given, use a normal range for that type and mark the picture "size indicative".
- Use wholly invented faces. Do not base them on a real person or celebrity: ASCI bars use of a likeness without consent (section 7).
- Keep a record of prompts, dates and approver for each base picture, to show the person is synthetic.

### Gaps
- No source found for how accurately any model keeps jewellery size on a body. Measure it in the pilot.

## 7. What do Indian rules and marketplaces require? (not legal advice)

### Takeaway
Plan to label every picture that shows an AI person, both visibly and in the file data. Ads with AI-made influencers must be labelled under ASCI rules taking effect about now. For main marketplace pictures, use a true product-only photo on white made from the customer's own pixels.

### Cited Findings

**IT Rules (MeitY)**
- The amendment was notified on 10 Feb 2026 as G.S.R. 120(E) and applied from 20 Feb 2026 — [MeitY consolidated Rules](https://www.meity.gov.in/static/uploads/2026/02/550681ab908f8afb135b0ad42816a1c9.pdf), [MeitY FAQ](https://www.meity.gov.in/static/uploads/2025/10/065b6deb585441b5ccdf8be42502a49c.pdf)
- Synthetic content means audio or visuals made or altered by computer that appear real and depict "any individual or event" in a way likely to be taken as a natural person or real-world event (Rule 2(1)(wa)) — [Rules](https://www.meity.gov.in/static/uploads/2026/02/550681ab908f8afb135b0ad42816a1c9.pdf)
- Routine good-faith editing, colour adjustment and noise reduction are excluded if they do not materially alter or misrepresent the content — [Rules](https://www.meity.gov.in/static/uploads/2026/02/550681ab908f8afb135b0ad42816a1c9.pdf)
- Rule 3(3): an intermediary whose tool can create such content must label it prominently and embed permanent metadata with a unique identifier where feasible, and must not allow the label or metadata to be removed — [Rules](https://www.meity.gov.in/static/uploads/2026/02/550681ab908f8afb135b0ad42816a1c9.pdf)
- FAQ examples of synthetic content include an AI-generated realistic image of a person taking part in an event. The FAQ has no product-picture example — [FAQ](https://www.meity.gov.in/static/uploads/2025/10/065b6deb585441b5ccdf8be42502a49c.pdf)
- The draft's fixed 10% label size was dropped — [Nishith Desai Associates](https://www.nishithdesai.com/research-and-articles/hotline/technology-law-analysis/deepfakes-disclosure-and-due-diligence-unpacking-indias-sgi-amendments-15532)
- A further draft would require the label to be shown continuously. Comments were open until 7 May 2026 — [MeitY notice, 21 Apr 2026](https://www.meity.gov.in/static/uploads/2026/04/ec197f1206279efb4964965f0dede6c1.pdf)

**ASCI**
- Final guidelines signed 17 Sep 2026, in force three months after publication — [ASCI guidelines, copy hosted by Fox Mandal](https://foxmandal.in/wp-content/uploads/2026/09/Guidelines-for-Responsible-Labelling-of-Synthetically-Generated-Content-in-Advertising.pdf). Press dates the release 29 Sep 2026 — [MediaNews4U](https://www.medianews4u.com/asci-issues-guidelines-for-labelling-ai-generated-content-in-advertising/). The start date is therefore between 17 Dec 2026 and about 1 Jan 2027
- Label mandatory for "synthetically generated influencers and ambassadors" (2A), and for synthetic settings that may affect understanding of product performance (2C) — [ASCI](https://foxmandal.in/wp-content/uploads/2026/09/Guidelines-for-Responsible-Labelling-of-Synthetically-Generated-Content-in-Advertising.pdf)
- No label for routine colour or light correction (3A) or purely decorative backgrounds (3B) — [ASCI](https://foxmandal.in/wp-content/uploads/2026/09/Guidelines-for-Responsible-Labelling-of-Synthetically-Generated-Content-in-Advertising.pdf)
- Exaggerating product features through visuals, fake endorsements and using a likeness without consent are prohibited even with a label — [ASCI](https://foxmandal.in/wp-content/uploads/2026/09/Guidelines-for-Responsible-Labelling-of-Synthetically-Generated-Content-in-Advertising.pdf)
- Suggested wording: "Audio/Video created using AI" or another accurate label — [ASCI](https://foxmandal.in/wp-content/uploads/2026/09/Guidelines-for-Responsible-Labelling-of-Synthetically-Generated-Content-in-Advertising.pdf)

**Amazon**
- Pictures with photorealistic, wholly AI-generated people need the keyword `contains-synthetic-performer` in the XMP `dc:subject` field before upload, in "any of our worldwide stores". India is not named — [Amazon announcement, 2026](https://sellercentral.amazon.com/seller-forums/discussions/t/aa0aee06-aff4-497a-a4b6-9b2ebe06f715)
- Staff say it has been mandatory since 6 June 2026 and applies to partly visible people if they still read as a photorealistic AI human — [Amazon forum](https://sellercentral.amazon.com/seller-forums/discussions/t/0a4cc223-413e-4d1f-b8d7-d614aa047e9a). Other threads give a different date and a different answer on older pictures
- Amazon.in main pictures: pure white background, a photo not a drawing — [Amazon.in seller forum](https://sellercentral.amazon.in/seller-forums/discussions/t/04805fc7-b165-472c-9339-725d1c2b52dc). At least 85% fill — [About Amazon India](https://www.aboutamazon.in/news/small-business/how-to-start-selling-on-amazon) (both read as search extracts)
- Amazon's Australian jewellery guide says the main picture must be a true photograph on pure white, 1,000 px or larger, shot flat, with no human model or visible mannequin, and colour matching the product — [Amazon AU guide](https://m.media-amazon.com/images/G/35/rainier/help/Jewellery_Style_Guide_AU.pdf). I found no Amazon.in version

**Flipkart and Meesho**
- No official public rule on AI pictures found for either. Vendor blogs claim AI pictures are accepted if accurate, and that Meesho keeps its image rules inside the Supplier Panel. **Unverified** — [vendor blog on Flipkart](https://getkoro.app/blog/ai-product-photoshoot-for-flipkart-sellers-complete-2026-guide-for-indian-brands), [third-party guide](https://remove-bg-io.pages.dev/blog/flipkart-meesho-myntra-seller-image-guide-2026/)

### Inferences
- AI-person looks most likely count as synthetic content, since they show a realistic individual. A product-only picture on a plain background most likely does not, because it shows no person or event. Neither point is stated officially for product pictures; get a lawyer's view, including whether this service is an "intermediary".
- Build now: a small visible "AI-generated model" label on person looks, embedded provenance data with a unique picture ID, and the Amazon keyword on every person picture. Do not offer a control that removes them.
- Offer marketplace white only from the customer's own pixels. "True photograph" wording makes a regenerated main picture risky.
- Any change to stone count, size or colour could be a misleading claim under ASCI rules, whatever the label. Fidelity checks are therefore a compliance control too.

### Gaps
- Whether the April 2026 draft was finalised: no notification found.
- Amazon.in jewellery category guide, Flipkart Seller Hub image rules and Meesho Supplier Panel rules need a check from a logged-in seller account.

## 8. Can checking be automated?

### Takeaway
Partly. Vision models are poor at counting many small items, and whole-image similarity scores barely track real detail errors. Check enlarged, aligned crops with several simple tests, and use the vision model as one voter rather than the judge.

### Cited Findings
- Counting 1 to 20 plain shapes of one type: Qwen2.5 72B 60% exactly right, Gemini 2.5 Flash 58%, GPT-4o 44%. With three types mixed: 45%, 30% and 23% — [arXiv 2510.04401](https://arxiv.org/pdf/2510.04401) (Table 2, exact-match accuracy)
- Small objects (June 2026): counting accuracy, averaged over 4 to 48 px objects, was 51% for Gemini 2.5 Flash and 49% for GPT-4o. Perception levels off at about 12 px, but reasoning stays limited even at larger sizes. Counting errors rose from 10.9% with 2 objects to 30.1% with 6 — [arXiv 2606.07861](https://arxiv.org/html/2606.07861)
- Correlation with real visual inconsistency on generated pictures (Pearson): CLIP 0.156, DINO 0.164, GPT-4o 0.079, and 0.405 for a point-matching method that can also show where the fault is — [Mind-the-Glitch, arXiv 2509.21989](https://arxiv.org/html/2509.21989v1). No licence detected on [its repo](https://github.com/abdo-eldesokey/mind-the-glitch)
- Breaking identity into feature-by-feature questions is proposed because general prompts give shallow answers — [arXiv 2511.08087](https://arxiv.org/html/2511.08087v1) (search extract)
- Even a purpose-built product scorer agreed with people on only 59% of pictures, about the same as people agree with each other — [Photoroom](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop)
- Licences: DINOv2 Apache 2.0 — [repo](https://github.com/facebookresearch/dinov2); DINOv3 has its own licence — [repo](https://github.com/facebookresearch/dinov3); LPIPS BSD-2 — [repo](https://github.com/richzhang/PerceptualSimilarity)

### Inferences
Suggested check order, cheapest first:
1. Cut out the piece in both pictures, align them, enlarge so each stone is well above 16 px.
2. Compare outline overlap and width-to-height ratio.
3. Compare colour of metal and stones separately, in a perceptual colour space, after correcting for scene light.
4. Count stones with a detector on tiles of both pictures and compare the two counts. The difference matters more than the absolute number.
5. Match points between the pictures (DINOv2 patches) and flag areas with no good match. Use this to choose the crop to repair.
6. Ask the vision model narrow yes/no questions on matching crop pairs, for example "is the clasp the same?", never "count all stones".
7. Fail if any test fails. Send borderline cases to a person or to paste-back.

- Do not rely on a single VLM stone count for pieces with more than about five stones. This is the weakest part of today's check.
- Tune thresholds on about 200 hand-marked pairs, and track missed faults separately from false alarms. Missed faults cost refunds and trust.
- For paste-back pictures, checking becomes simple arithmetic: compare pixels.

### Gaps
- No study found on VLM accuracy for gemstones, prongs or clasps.
- Both counting papers test models older than today's; newer ones may be better. Test the one in use.

## 9. Recommended method by look, and first test

### Takeaway
Use real pixels wherever the camera angle allows, generate only what surrounds the piece, and reserve full generation for rings, bangles and new angles.

### Cited Findings
- The facts behind this section are cited in sections 1, 2, 4, 5 and 8. No new sources are used here.

### Inferences

| Look | Main route | Model | Fallback |
|---|---|---|---|
| Marketplace white | Customer's pixels on white, no generation | none | Refund or ask for a better photo |
| Studio, black macro, flat lay, shop display | Locked cut-out, generated surroundings | FLUX 3.1 Quality with mask | Plain cut-out on a stock background |
| Indian bridal, modern wear, close-up: pendant, front necklace, studs, drops | Approved base picture + paste-back + edge pass | FLUX 3.1 Quality with mask; compare with Nano Banana 3 hard mask | Look without a person |
| Same looks: ring, bangle, bracelet | Approved base picture + generated piece + checks + crop repair | Seedream 5.0 Flash first, then 5.0 Pro or GPT-Image-2.5 Sunburst | Look without a person, or refund |

First test, about 40 pieces (10 each of necklace/pendant, earring, ring, bangle), one piece per picture:
- Full generation: Seedream 5.0 Flash, Seedream 5.0 Pro, Nano Banana 3, GPT-Image-2.5 Sunburst, FLUX 3.1 Quality.
- Paste-back: FLUX 3.1 mask against Nano Banana 3 mask.
- Two people mark each picture for stone count, stone colour, metal colour, shape, parts, size and "looks stuck on".
- Generation cost: 40 pieces x 7 arms x about $0.05 to $0.09 is roughly $14 to $25.
- Gemini 3 Pro Image is optional: it costs more than Nano Banana 3 at 2K ($0.134 against $0.0504), and the older test showed no lead over Nano Banana 2. Keep Qwen-Image-Edit-2511 as the self-hosting option only.

### Gaps
- This routing is reasoned from the evidence above and has not been tested on real customer photos.
