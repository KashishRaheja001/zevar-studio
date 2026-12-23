# Competitors and compute cost for a jewellery photo pipeline

Checked 23 December 2026. Prices exclude tax unless stated. USD converted at Rs 92.40.
Labels used below: **[primary]** = read on the vendor's own page. **[search summary]** = seen only in a search result summary, page not opened, treat as a lead. **[assumption]** = my modelling input, not a sourced fact.

## Gehna Photo: what does it offer, and how does it work?

### Takeaway
Gehna Photo sells one-photo-in, one-styled-photo-out credits at Rs 40 to Rs 75 each. It publishes no output resolution, names no AI model and makes no promise that the piece stays accurate. Its real promise is a refund, and that is narrower in the terms than on the home page.

### Cited Findings
**Offer and flow (stated)**
- Three steps: upload a plain photo; choose jewellery type, backdrop, tone and size; download — [gehnaphoto.com](https://gehnaphoto.com/) [primary]
- Nine jewellery types: sets, necklaces, earrings, pendants, payals, maang teekas, rings, bracelets, bangles — [FAQ](https://gehnaphoto.com/) [primary]
- Input guidance: a clear, well-lit photo on a plain background; phone is fine; JPG, PNG, WEBP, HEIC — [FAQ](https://gehnaphoto.com/) [primary]
- Speed: usually seconds, up to 2 minutes under load — [FAQ](https://gehnaphoto.com/) [primary]
- The site claims 9,600+ Indian jewellers (self-reported, unverified) — [home page](https://gehnaphoto.com/) [primary]

**Price (stated)**

| Pack | Price | Credits | Per image |
|---|---|---|---|
| Solo | Rs 1,499 | 20 | Rs 74.95 |
| Signature | Rs 3,999 | 75 | Rs 53.32 |
| Studio | Rs 19,999 | 500 | Rs 40.00 |

- Source for the table: [gehnaphoto.com pricing section](https://gehnaphoto.com/) [primary]. First 2 images are free after adding a phone number. Bulk and custom work is quoted.
- One credit is one generated photo; credits do not expire while the account is active; prices include applicable taxes — [Terms, updated 24 May 2026](https://gehnaphoto.com/terms) [primary]

**Guarantees (stated)**
- Home page: a 100% refund if not satisfied — [home page](https://gehnaphoto.com/) [primary]
- Terms: full refund on *unused* credits within 30 days; for quality complaints, write within 7 days of generation and the team decides the "appropriate" refund; gateway fees may be deducted — [Terms 5.1 to 5.4](https://gehnaphoto.com/terms) [primary]
- Failed generations: credit restored automatically — [Terms](https://gehnaphoto.com/terms) [primary]
- Terms say outputs are automatic, may vary in quality, and are not warranted to meet a creative standard — [Terms 3 and 9](https://gehnaphoto.com/terms) [primary]

**Technology and data (stated)**
- Only "machine learning" / "AI-powered". No model, segmentation, relighting or checking step is described — [Terms 3](https://gehnaphoto.com/terms), [home page](https://gehnaphoto.com/) [primary]
- The listed vendor types are hosting, sign-in, payment, email and analytics. No AI model provider is listed — [Privacy, updated 19 Oct 2026](https://gehnaphoto.com/privacy) [primary]
- Images made on free credits by accounts that never bought may be shown publicly beside the upload; paid accounts are excluded — [Privacy 3](https://gehnaphoto.com/privacy) [primary]

### Inferences
- **Guess:** "seconds" per photo and one credit per output fit a single call to a hosted image-edit model. Nothing on the site proves this.
- The site offers no accuracy statement. "Your piece unchanged, or the credit comes back" would be a clear point of difference.
- Its Rs 40 to 75 range is almost the same as the client's Rs 40 to 83, so price is not a differentiator against it.

### Gaps
- Output pixel size: not published ("High Quality Exports" only). 4K: not mentioned.
- Names of looks and on-model options: the studio is behind sign-in, which I did not enter.
- No independent reviews of Gehna Photo found.

## Which other tools do jewellery or serve Indian sellers?

### Takeaway
Indian jewellery tools charge about Rs 30 to Rs 75 per picture, mostly at 2K. Only one tool I found (FormaNova) publishes a measured-looking preservation score, and it is self-reported.

### Cited Findings

| Tool | Price | Per picture | Output | Method / accuracy claim |
|---|---|---|---|---|
| [GehnaFrame](https://gehnaframe.in/) (India; separate brand and contact details from Gehna Photo) | Rs 899/20, Rs 2,499/65, Rs 5,999/180; trial Rs 149/3 | Rs 33 to 45 | "Native 2K" | AI identifies type, metal, stones, writes a shot plan, then generates using the photo as reference. Model is *instructed* to keep the design; user compares side by side. Payments final. |
| [Jewels AI](https://jewelsai.in/pricing) (India) | Rs 5,599/1,000 credits, Rs 7,999/2,000, Rs 11,999/4,000, per year | 10 credits = Rs 30 to 56; [4K = 20 credits](https://jewelsai.in/pricing), Enterprise plan only (about Rs 60) | 2K default, 4K on Enterprise | Model shots, product shots, jewellery swap; 30% batch discount on Professional. No accuracy figure. |
| [FormaNova](https://formanova.ai/pricing) | $9/100 credits to $99/1,500 | [8 credits per 1K photo](https://formanova.ai/ai-jewelry-photoshoot/), about $0.53 to $0.75 (Rs 49 to 69) | 1K priced | Claims zero alterations; [home page](https://formanova.ai/) shows precision 97.5%, recall 97.9%, IoU 95.6% for a sample. Self-reported. |
| [Caspa](https://www.caspa.ai/pricing) | $59 / $99 / $249 a month | about $0.20 to $0.24 at 2K | 1K=1, 2K=2, 4K=4 credits | None found |
| [Pebblely](https://pebblely.com/pricing/) | $9/30, $19/200, $39/500 a month | about $0.08 to $0.30 | Not stated | Background themes |
| [Flair](https://flair.ai/pricing) | $8 / $26 / $38 a month | Pro+ 80 images, Scale 150: about $0.25 to $0.33 | Not stated | Custom models |
| [Photoroom API](https://www.photoroom.com/api/pricing) | $0.02 cut-out; $0.10 AI edit | $0.02 / $0.10 | Up to [6,000 px input side](https://www.photoroom.com/api/remove-background) | Returns an uncertainty score per cut-out |
| [Claid API](https://claid.ai/api-pricing) | $59 per 1,000 credits | $0.059/credit: cut-out 2, AI background 3, AI edit 2, upscale 1 to 11 | Upscale to 559 MP | None stated |

All rows [primary]; the "per picture" figures are my division of the listed prices.

- JewelViz (India): Rs 15 per image, starter plans from Rs 199; claims to preserve lustre and clarity, no evidence given — [founder's Product Hunt post](https://www.producthunt.com/p/jewelviz/why-i-built-an-ai-studio-specifically-for-indian-jewelry-brands). Own site not found, so price is unverified at source.
- jewelshoot.ai: done-for-you service, 48-hour delivery, no public price — [services page](https://newjewelshoot.pages.dev/services) [primary]
- A directory lists Jewels AI at Rs 10 per image [search summary, [stork.ai](https://www.stork.ai/en/jewels-ai)]; this **conflicts** with Jewels AI's own page (Rs 3 to 5 per credit, 10 credits per image). Use the vendor page.

**Reviews on fidelity**
- One jewellery-photo blog warns that a setting with 14 small stones can come back with 12 or 16 [search summary, [aivideobootcamp.com](https://aivideobootcamp.com/blog/ai-jewelry-photography-ring-details/)]
- A review of Photta advises using it for lifestyle images, not as the reference photo of a product, and calls it weak on pavé, clustered stones and complex prongs [search summary, [omidsaffari.com](https://omidsaffari.com/blog/photta-review-for-jewelry-photos); page returned 404 when opened]

### Inferences
- At the client's price, 2K standard and 4K as a paid extra matches the market: Jewels AI charges double for 4K and Caspa charges double its 2K rate.

### Gaps
- No independent, jewellery-only accuracy comparison found. No Reddit threads surfaced.
- Photoroom app plan prices were not shown on the [page I read](https://www.photoroom.com/pricing); only its Ultra plan includes 4K.

## Have such companies written about their pipelines?

### Takeaway
Yes, Photoroom, and its data is the most useful evidence here. Leading edit models keep a product fully accurate in only about 25 to 43% of outputs, so a check-and-retry loop is part of the product and its cost, not an extra.

### Cited Findings
- July 2026 benchmark: 850 real products, 3,400 generations, 10 annotators. Only 25.3% had no fidelity issue; the best base model passed 29% — [Photoroom, 14 Sep 2026](https://www.photoroom.com/blog/automate-product-image-quality-assurance-at-scale)
- By model: Nano Banana 2 29.0%, Nano Banana Pro 28.2%, GPT Image 2 Medium 27.2%, FLUX.2 Klein 9B 16.8%. The set includes jewellery, but no jewellery-only rate is given — [Photoroom, 6 Jul 2026](https://www.photoroom.com/blog/top-editing-image-models-maintain-product-details-only-28-of-the-time)
- Common faults: logo/text 20.1%, missing elements 12.5%, pattern changes 11.4%, colour shift 8.1% — [same source](https://www.photoroom.com/blog/top-editing-image-models-maintain-product-details-only-28-of-the-time)
- November 2026 update: best pass rate 42.9% (Seedream 5.0 Pro fast), 41.1% (Seedream 5.0 Flash), 38.8% (GPT-Image-2.5 Sunburst). AI judges, which agreed with humans on 59% of images — [Photoroom leaderboard](https://www.photoroom.com/blog/which-ai-image-model-makes-the-least-ai-slop)
- Their loop: study the source, generate, compare, locate the fault, repair that area or regenerate, check again. It raised the pass rate from 29.0% to 38.2% — [Fidelity Layer post, 6 Aug 2026](https://www.photoroom.com/blog/introducing-photoroom-fidelity-layer-for-image-editing)
- Images failing at the retry limit go to a person; a source photo that keeps failing triggers a request for a new photo; one customer uses a 3-retry limit — [Photoroom, 14 Sep 2026](https://www.photoroom.com/blog/automate-product-image-quality-assurance-at-scale)
- Food photos, an easier case: 70 to 80% passed first time and about 80% of the rest on the second try (100 images) — [Photoroom, 11 Nov 2026](https://www.photoroom.com/blog/how-visual-agents-fix-ai-product-images)
- Cloudflare chose BiRefNet for background removal: IoU 0.87 against 0.82 for IS-Net and 0.39 for U²-Net on hard objects (DIS5K). BiRefNet averaged 821 ms on a 23 GB GPU and 351 ms on a 94 GB GPU — [Cloudflare, 28 Aug 2025](https://blog.cloudflare.com/background-removal/) (0.87 and 0.82 average two datasets; 0.39 is DIS5K alone)
- Photoroom moved cut-out serving from T4 to A10g: p50 fell from roughly 450-500 ms to 150 ms at about the same cost — [Photoroom, 12 Oct 2022](https://www.photoroom.com/inside-photoroom/switching-from-t4-to-a10) (old)
- A curated list by FormaNova says latent-diffusion compression can erase facet edges and prongs before generation starts, and that plain SAM struggles with reflective items — [awesome-jewelry-ai](https://github.com/formanova-ai/awesome-jewelry-ai) (vendor-maintained)

### Inferences
- 30% is a realistic planning pass rate for whole-image regeneration of jewellery; 50 to 70% needs help, such as keeping the original product pixels and generating only the scene.

### Gaps
- Photoroom sells the fix it measures, so treat its figures as vendor evidence.
- No jewellery company was found publishing its full pipeline.

## What do serverless and always-on GPUs cost now?

### Takeaway
For the small models, a 24 GB serverless GPU costs $0.0002 to $0.0004 per second. The main waste is cold start and idle time, not the work itself.

### Cited Findings

**Serverless (per second; hourly prices divided by 3,600)**

| Provider | 24 GB class | 48 GB (L40S) | 80 GB+ | Source |
|---|---|---|---|---|
| RunPod | L4/A5000/3090 $0.000208; 4090 $0.000372 | $0.000525 | A100 $0.000831; H100 $0.001636 | [pricing](https://www.runpod.io/pricing) |
| Modal | L4 $0.000206; A10 $0.000275 | $0.000553 | A100-80 $0.000747; H100 $0.001192 | [pricing](https://modal.com/pricing) |
| Cerebrium | L4 $0.000222; A10 $0.000306 | $0.000542 | A100-80 $0.000583; H100 $0.000944 | [pricing](https://www.cerebrium.ai/pricing) |
| Beam | 4090 $0.000192 | not listed serverless | H100 $0.000972 | [pricing](https://www.beam.cloud/pricing) |
| Replicate | T4 16 GB $0.000225 | $0.000975 | A100 $0.0014; H100 $0.001525 | [pricing](https://replicate.com/pricing) |
| fal Serverless | none listed | none listed | H100 $0.00125 list ("from" $0.000692) | [pricing](https://fal.ai/pricing) |

All [primary]. CPU and memory are charged on top at Modal, Cerebrium and Beam.

**Cold start and minimums**
- RunPod: loading weights into the GPU is billed; pulling the container and cached model is not; default 5 s idle after a job is billed; rounded up to the second — [docs](https://docs.runpod.io/serverless/pricing)
- Modal: 60 s default idle after the last input is billed (configurable); Starter plan has $30 a month of compute free; non-preemptible runs cost 3x and region choice 1.15 to 1.75x — [pricing](https://modal.com/pricing)
- Beam: server spin-up and image load free, app load billed; Developer plan $20 a month with $20 usage — [pricing](https://www.beam.cloud/pricing)
- Cerebrium: Hobby plan free plus usage; Standard has a $100 a month minimum — [pricing](https://www.cerebrium.ai/pricing)
- Replicate: private models bill setup and idle time; public models bill only processing — [pricing](https://replicate.com/pricing)
- fal: runners bill setup and idle; image pull and queue are free — [pricing](https://fal.ai/pricing)

**Always-on**
- E2E Networks (India), before 18% GST: L4 Rs 49/h, L40S Rs 102/h, A100-80 Rs 189/h, H100 Rs 379.05/h. Spot: A100-80 Rs 66, H100 Rs 70. Metered per minute — [pricing](https://www.e2enetworks.com/pricing), [pricing.md](https://www.e2enetworks.com/pricing.md)
- RunPod pods: 3090 $0.50/h, 4090 $0.89/h, L40S $1.09/h, H100 PCIe $2.89/h — [pricing](https://www.runpod.io/pricing)
- IndiaAI portal sample rates: L4 Rs 44.86/h, H100 SXM Rs 153/h, before GST; subsidy up to 40% subject to approval — [price page](https://compute.indiaai.gov.in/indiaaipricecalculator)
- IndiaAI startup criteria: DPIIT recognition, AI/ML experience, and Rs 50 lakh annual revenue or Rs 1 crore funding. The [eligibility page](https://compute.indiaai.gov.in/eligibilitycriteria) does not say whether all are required; the [home page](https://compute.indiaai.gov.in/) reads as all.
- IndiaAI process: apply between the 1st and 25th; requests under 5,000 GPU-hours are auto-approved; start within 30 days — [portal](https://compute.indiaai.gov.in/)

### Inferences
- E2E L4 all month: Rs 49 × 730 h = Rs 35,770 (about $387) plus GST.
- IndiaAI suits a planned training job more than a live service; the criteria may exclude a small firm.

### Gaps
- RunPod's page shows one serverless rate; the flex/active split was not visible.
- Whether IndiaAI compute may be used for commercial live serving: not found. A search summary says subsidised requests need committee review even when small.
- Vast.ai live prices did not load. Media reports of Rs 65 to 92/h for IndiaAI differ from the portal; use the portal.

## Can BiRefNet, SAM or Real-ESRGAN run on CPU?

### Takeaway
Real-ESRGAN: yes, about 6 s for a 4K result on a strong 8-core server CPU with OpenVINO. SAM: light prompted versions, probably. BiRefNet: "seconds per image", but I found no trustworthy exact timing.

### Cited Findings
- Real-ESRGAN x4plus, 1024→4096: 5.96 s with OpenVINO, 79.4 s with PyTorch, on 8 cores of a Xeon Platinum 8581C. x2plus, 1024→2048: 1.62 s — [model card](https://huggingface.co/ibrhr/Real-ESRGAN-OpenVINO) (author's own test)
- BiRefNet on CPU is measured in seconds per image; hardware not named — [blog, Apr 2026](https://ice-ice-bear.github.io/posts/2026-04-15-birefnet/) (weak source)
- BiRefNet on GPU at 1024: 57.7 ms and 3.45 GB on a 4090 (FP16); 69.4 ms on an A100. MIT licence, commercial use allowed — [official repo](https://github.com/ZhengPeng7/BiRefNet)
- MobileSAM: 482 ms encoder plus 12 ms decoder at 1024 on a MacBook M1 Pro through Core ML; ViT-B SAM 6,250 ms — [RepViT-SAM paper, Table 1](https://arxiv.org/pdf/2312.05760) (Core ML may use the GPU or neural engine, so not a pure CPU figure)
- SAM2-t 43.8 s and MobileSAM 45.5 s per image on 8 EPYC 9655 cores, but in segment-everything mode, which is far heavier than one prompt — [Ultralytics](https://docs.ultralytics.com/ja/models/mobile-sam)

### Inferences
- CPU is workable for background jobs with BiRefNet and Real-ESRGAN, not for instant previews.
- Real-ESRGAN on CPU is a fallback upscaler, costing server time instead of an API fee.

### Gaps
- No measured CPU time for BiRefNet at 1024 or 2048, or for SAM 3. Two OpenVINO model cards claim 3x and 7x speed-ups [search summary] but returned 401. **Benchmark on the client's own server before deciding.**

## What does each accepted picture cost, and when does self-hosting pay?

### Takeaway
A finished 4K picture costs about Rs 13 to Rs 17 through APIs at a 50% pass rate, and Rs 21 to Rs 25 at 30%. The edit call and the pass rate drive cost; self-hosting the small models saves only about Rs 1, and self-hosting the edit model does not pay at these volumes.

### Cited Findings
**Unit prices used**

| Step | Price | Source |
|---|---|---|
| Matting, Bria RMBG 2.0 | $0.018 | [fal](https://fal.ai/models/fal-ai/bria/background/remove/llms.txt) |
| Matting, Cloudflare Images (runs BiRefNet) | $0.0005; first 5,000 a month included | [price](https://developers.cloudflare.com/images/pricing/), [billed as a normal transformation](https://developers.cloudflare.com/images/optimization/features/) |
| Segmentation, SAM 3 | $0.005 | [fal](https://fal.ai/models/fal-ai/sam-3/image/llms.txt) (SAM 3.1 is $0.05 [search summary]) |
| Edit, Gemini Nano Banana 3, 2K / 4K | $0.0504 / $0.113; batch $0.0252 / $0.0567 | [Google](https://aistudio.google.com/docs/pricing) |
| Edit, Seedream 5.0 Flash | $0.027, max 4.6 MP | [fal](https://fal.ai/models/bytedance/seedream/v5/flash/edit/llms.txt) |
| Edit, Qwen-Image-Edit-2511 | $0.03 per MP | [fal](https://fal.ai/models/fal-ai/qwen-image-edit-2511/llms.txt) |
| Upscale, SeedVR2 | $0.001 per MP | [fal](https://fal.ai/models/fal-ai/seedvr/upscale/image/llms.txt) |
| Check, Gemini 3.8 Flash | $1.50 in / $7.50 out per 1M from 1 Jan 2027 (half until then) | [Google](https://aistudio.google.com/docs/pricing) |
| Check, Gemini 3.5 Flash-Lite | $0.30 / $2.50 per 1M | [Google](https://aistudio.google.com/docs/pricing) |

- Nano Banana 3 is Google's recommended image model for new projects, outputs up to 8K, and all outputs carry a SynthID watermark — [Google docs](https://aistudio.google.com/docs/image-generation). It also lists native transparency, layer splitting and object segmentation — [pricing page](https://aistudio.google.com/docs/pricing)
- Older Nano Banana 2 costs $0.101 at 2K and $0.151 at 4K, and Pro $0.134 and $0.24 — [Google](https://aistudio.google.com/docs/pricing)
- SeedVR2 4K upscale: about 8 s (3B) to 15 s (7B), GPU not named — [review quoting fal](https://adam.holter.com/seedvr2-on-fal-ai-cheap-10k-image-and-4k-video-upscaling-with-a-catch/) (weak; it also warns of an over-sharpened, smoothed look)
- Qwen-Image, 1536², 35 steps: 23.6 s on one H100, 65 GB. Qwen-Image-Edit, 512², 20 steps: 8.84 s, or 3.47 s with caching — [vLLM-Omni report, Tables 9 and 10](https://arxiv.org/pdf/2610.09307)
- Qwen-Image-Edit single edit: 35.3 s on a B200, about 47 GB; steps and size not stated — [SGLang cookbook](https://lmsysorg.mintlify.app/cookbook/diffusion/Qwen-Image/Qwen-Image-Edit.md)
- USD/INR closed at 92.40 on 21 December 2026 — [The Print](https://theprint.in/economy/rupee-falls-2-paise-to-close-at-92-40-against-us-dollar/3132935/). Another outlet reported 92.42 [search summary].

**Assumptions**
- Matting and segmentation run once per upload. Edit and check run on every attempt. Upscale runs once, after a pass. Cost per accepted = fixed + (edit + check) ÷ pass rate.
- Retries are independent and unlimited. With a 3-attempt cap, 66%, 88% and 97% of jobs succeed at 30%, 50% and 70%.
- Edit call: 2 input images at [1,120 tokens](https://aistudio.google.com/docs/media-resolution), 500 prompt tokens, 500 thinking tokens. Check: 2 images at 2,240 tokens, 500 prompt, 600 output tokens.
- Upscale output 4096 × 4096 = 16.8 MP, assumed billed on output (fal does not say).
- Self-hosted small models: 18 s in total per picture (matting 2, segmentation 1, upscale 15) on a RunPod 4090 at $1.34/h.
- Self-hosted edit: 30 s on a RunPod H100 at $5.89/h, at about 1.5K size.
- Cold start and idle: 35 s (4090) and 95 s (H100), hitting every picture at 1,000 a month, 1 in 5 at 10,000, 1 in 50 at 100,000.
- Excluded: storage, bandwidth, GST, payment fees, staff time, failed uploads.

**Cost per accepted 4K picture**

| Route | 70% pass | 50% pass | 30% pass |
|---|---|---|---|
| A. Standard API: Bria + SAM 3 + 2K edit + 3.8 Flash check + SeedVR2 | $0.140 / Rs 12.9 | $0.180 / Rs 16.7 | $0.274 / Rs 25.3 |
| B. As A, but native 4K edit, no upscaler | $0.213 / Rs 19.7 | $0.289 / Rs 26.7 | $0.466 / Rs 43.0 |
| C. Lean API: Cloudflare matting + SAM 3 + 2K edit + Flash-Lite check + SeedVR2 | $0.110 / Rs 10.1 | $0.145 / Rs 13.4 | $0.226 / Rs 20.9 |
| D. As C, with Google batch (up to 24 h) | $0.066 / Rs 6.1 | $0.084 / Rs 7.7 | $0.124 / Rs 11.5 |
| F. Small models self-hosted, 2K edit by API, 10,000/month | $0.097 / Rs 8.9 | $0.132 / Rs 12.2 | $0.213 / Rs 19.7 |
| G. All self-hosted, Qwen edit, 10,000/month (check by API) | $0.115 / Rs 10.6 | $0.145 / Rs 13.4 | $0.214 / Rs 19.8 |

**Monthly bill at 50% pass**

| Route | 1,000 | 10,000 | 100,000 |
|---|---|---|---|
| A. Standard API | $180 | $1,802 | $18,024 |
| C. Lean API | $145 | $1,448 | $14,479 |
| D. Lean, batch | $84 | $835 | $8,353 |
| F. Small models self-hosted | $142 | $1,318 | $12,947 |
| G. All self-hosted | $279 | $1,445 | $11,422 |

**Cost per picture by step, single attempt**

| Step | API | Self-hosted, warm |
|---|---|---|
| Matting | $0.0005 to $0.018 | $0.0007 |
| Segmentation | $0.005 | $0.0004 |
| Edit, 2K with input tokens | $0.058 (4K: $0.121) | $0.049 at about 1.5K |
| Check | $0.003 to $0.012 | not modelled |
| Upscale to 4K | $0.017 | $0.0056 |

### Inferences
- **Order matters.** Upscaling only accepted pictures costs $0.180 against $0.220 on route A when every step is repeated each time (50% pass).
- **Pass rate beats hosting.** On route C, going from 30% to 50% saves $0.081 a picture. Self-hosting the small models saves $0.013 at 10,000 a month.
- **Small models, serverless.** Savings of $0.016 (against route C) to $0.033 (against route A) per picture, warm. If upkeep costs $300 a month [assumption], break-even is about 19,000 pictures a month against C and 9,000 against A.
- **Small models, always-on E2E L4 (about $387 a month).** Break-even is about 17,400 pictures against route C's helper steps and 9,700 against route A's, if the L4 keeps up (not tested; it is slower than a 4090).
- **Edit model.** At RunPod's H100 price a self-hosted edit must finish in under 31 s to match the $0.0504 output price; published times sit around that. An always-on H100 PCIe pod ($2.89/h, about $2,110 a month) breaks even near 42,000 edit attempts a month, and can do about 88,000 at 30 s each. That is roughly 21,000 accepted pictures at 50% pass, before engineering time, at lower native size and with unproven jewellery fidelity.
- **Margin.** At Rs 40 revenue per credit, route C at 30% pass (Rs 21) leaves about Rs 19 before GST and fees. Route B at 30% (Rs 43) loses money, so native 4K should be a paid extra or run by batch.
- **Seedream 5.0 Flash** is about half the edit price and scored 41.1% on Photoroom's test. Worth a side-by-side trial.

### Gaps
- No sourced timing for SeedVR2 on a named GPU at 4K. If it takes 60 s rather than 15 s, self-hosted upscale costs about $0.022, more than the API.
- Cloudflare's size limits and matting quality on fine chains are not published; test before relying on it.
- fal's own BiRefNet endpoint bills by A100 compute time, and its rate did not show ("$0 per compute second") — [page](https://fal.ai/models/fal-ai/birefnet/v2)
- Actual thinking tokens per edit are unknown; read them from the client's own API usage.
- SeedVR2 can alter detail. A second check after upscaling adds about $0.003 to $0.012.

## Which discounts, free tiers and credits apply?

### Takeaway
Google batch is the largest sure saving: half price for jobs that can wait up to a day. For a self-funded firm, realistic credits are about $1,000 to $10,000 per programme, not the headline $350,000.

### Cited Findings
- **Google batch:** 50% off; 24-hour target; jobs expire after 48 hours; supports Nano Banana image models — [batch docs](https://aistudio.google.com/docs/batch-api). Batch prices are listed for Nano Banana 3, 2.1 and 2 Lite; none was visible for Nano Banana 2 or Pro — [pricing](https://aistudio.google.com/docs/pricing)
- **Google caching:** 3.8 Flash cached input is $0.15 per 1M from 2027, a tenth of the normal rate, plus storage — [pricing](https://aistudio.google.com/docs/pricing). It helps only a long repeated prompt.
- **Google free tier:** none for image models. Text models are free, but free-tier data may be used to improve Google products — [pricing](https://aistudio.google.com/docs/pricing). Not suitable for customer photos.
- **Google price rise:** Gemini 3.8 Flash and 3.6 Flash double on 1 January 2027 — [pricing](https://aistudio.google.com/docs/pricing). `gemini-2.5-flash-image` shuts down 15 March 2027 — [pricing](https://aistudio.google.com/docs/pricing)
- **Google for Startups:** Start tier, up to $2,000, valid one year, for unfunded firms founded in the past 2 years with an MVP — [FAQ](https://cloud.google.com/startup/faq), [benefits](https://cloud.google.com/startup/benefits). The up-to-$350,000 AI tier needs venture funding — [AI programme](https://cloud.google.com/startup/ai)
- **AWS Activate Founders:** starts at $1,000, selected firms up to $5,000; self-funded, pre-Series B, under 10 years old — [AWS](https://aws.amazon.com/startups/credits)
- **Cloudflare for Startups:** $10,000 for self-funded firms that raised under $1M; R2 storage capped at $2,500 of it; Workers AI not covered from 1 December 2026 — [Cloudflare](https://www.cloudflare.com/startups/)
- **Modal:** $30 a month of free compute on Starter; separate startup credits, amount not listed — [pricing](https://modal.com/pricing)
- **Photoroom API sandbox:** 1,000 watermarked calls a month free — [pricing](https://www.photoroom.com/api/pricing)

### Inferences
- $30 of Modal credit covers at most about 109,000 seconds of an A10 GPU at $0.000275/s (less once CPU and memory are charged), enough to benchmark all three small models before spending.
- Batch suits bulk catalogue orders and overnight re-runs. Offer it as a slower, cheaper option.
- Cache matting and segmentation results per upload, so each extra look costs only an edit and a check.

### Gaps
- Whether Google's $2,000 Start credits cover the Gemini API is not confirmed on the pages read.
- Whether Cloudflare credits cover Images transformations was not checked.
- I did not check Indian GST treatment of imported API services; ask the accountant.
