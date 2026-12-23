# Extracting jewellery from phone photos (segmentation, matting, completion)

Research date: 23 December 2026. Every page below was read on that date unless a different date is given.
Most pages were read through a summarising fetch tool, so re-check any figure you plan to publish. Nothing here was run on our own photos. No paid API was called.

**Reading guide.** "Cited findings" are what a source says. "Inferences" are our own reasoning. "Self-reported" means the model's authors measured it themselves.

## 1. Which models lead now, and which can we legally use?

### Takeaway
The best published scores belong to models we cannot use or that are not ready for general photos. The best option we can use commercially today is **BiRefNet v1 in its high-resolution (HR) versions, run at 2048 px on a crop**. BiRefNet-V2 (November 2026) scores higher, but its author has released benchmark weights only and still recommends v1 for practical use.

### Cited Findings

**Accuracy on DIS5K (fine-structure segmentation), test sets TE1–4, 1024 px input**

Higher is better for maxF, weighted F and S. Lower is better for MAE and HCE (HCE approximates the number of correction clicks).

| Model | maxF | wF | MAE | S | HCE | Source |
|---|---|---|---|---|---|---|
| IS-Net (architecture we use now) | .799 | .726 | .070 | .819 | 1016 | A |
| InSPyReNet | .891 | .838 | .039 | .900 | 806 | A |
| BiRefNet v1 | .896 | .858 | .035 | .901 | 916 | A |
| MVANet | .908 | .861 | .035 | .904 | 808 | A |
| PDFNet | .915 | .876 | .030 | .916 | 868 | A |
| LawDIS (ICCV 2025) | .918 | .884 | .030 | .916 | – | B |
| MHFNet (research system behind BEN3) | .922 | .905 | .026 | .923 | – | C |
| BiRefNet-V2 (8 Nov 2026) | .936 | .910 | .022 | .936 | 736 | A |
| FlowDIS, 2-step (CVPR 2026) | .959 | .938 | .016 | .951 | – | B |

- A = [BiRefNet-V2 paper, Zheng, Fan, Wang, Sebe, 8 Nov 2026](https://arxiv.org/html/2611.11272); B = [FlowDIS paper, Sargsyan and Navasardyan, v2 12 May 2026](https://arxiv.org/html/2605.05077); C = [BEN3 model card](https://huggingface.co/PramaLLC/BEN3). All are self-reported by the authors of the winning model.
- **Conflict:** the BiRefNet-V2 abstract claims state of the art on DIS5K ([abstract](https://arxiv.org/abs/2611.11272)), but FlowDIS reported higher scores six months earlier ([FlowDIS](https://arxiv.org/html/2605.05077)). FlowDIS did not appear in the V2 comparison table as we read it.
- The IS-Net row is the benchmark model, not the "general use" weights we run. The IS-Net authors ship those separately ([DIS repo](https://github.com/xuebinqin/DIS)).

**Licence, input size, memory and hosted price**

| Model | Code licence | Weights licence | Commercial use? | Native input | GPU memory | Hosted price |
|---|---|---|---|---|---|---|
| BiRefNet v1 General / HR / HR-matting / dynamic | [MIT](https://github.com/ZhengPeng7/BiRefNet) | MIT ([HR](https://huggingface.co/ZhengPeng7/BiRefNet_HR), [HR-matting](https://huggingface.co/ZhengPeng7/BiRefNet_HR-matting)) | **Yes** per author ("not legal advice") | 1024; HR 2048; dynamic 256–2304 | 1.6 GiB at 1024, 5.0 GiB at 2048, 18.8 GiB at 4096 ([V2 repo, RTX 5090, FP16](https://github.com/ZhengPeng7/BiRefNet-V2)) | fal: $0.000575 per compute second ([fal guide, updated 2 Dec 2026](https://fal.ai/learn/tools/best-background-remover-apis-2026)). Replicate: about [$0.0014 per run](https://replicate.com/men1scus/birefnet) |
| BiRefNet-V2 | [MIT](https://github.com/ZhengPeng7/BiRefNet-V2) | MIT **plus DINOv3 licence** | Yes per author, but no general-use weights yet | 1024 | 1.8 GiB at 1024, 5.3 at 2048, 19.2 at 4096 | none found |
| BEN2 (base) | – | [MIT](https://huggingface.co/PramaLLC/BEN2) | Yes for base; the better full model is sold | not stated | not stated | not found |
| BEN3 (open generator) | MIT | [MIT "subject to third-party terms"](https://huggingface.co/PramaLLC/BEN3); contains DINOv3 ([rembg](https://github.com/danielgatis/rembg)) | Yes, with DINOv3 terms | 1024 | not stated | not found |
| BRIA RMBG-2.0 | – | [CC BY-NC 4.0](https://huggingface.co/briaai/RMBG-2.0) | **No** without a paid deal; hosted API is fine | 1024 | not stated | [$0.018; $0.03 with a prompt](https://fal.ai/models/fal-ai/bria/background/remove/llms.txt) |
| BRIA RMBG-3.0 | – | [CC BY-NC 4.0](https://huggingface.co/briaai/RMBG-3.0) | **No** self-hosted without a deal; hosted API is fine | about 1 MP for the speed test | 28.5 GiB measured, 32 GB+ advised | [$0.018](https://fal.ai/models/bria/rmbg-3/llms.txt) |
| FlowDIS | [PicsArt licence](https://raw.githubusercontent.com/Picsart-AI-Research/FlowDIS/main/LICENSE) | same | **No**; non-commercial, evaluation allowed outside production | 1024 | [48 GB; 80 GB at 2048](https://github.com/Picsart-AI-Research/FlowDIS) | none |
| LawDIS | [MIT](https://github.com/XinyuYanTJU/LawDIS) | not separately stated; built on Stable Diffusion 2 | Unverified | 1024 | not stated | none found |
| MVANet | [MIT](https://github.com/qianyu-dlut/MVANet) | not separately stated | Unverified | not stated | not stated | none found |
| InSPyReNet (`transparent-background`) | [MIT](https://github.com/plemeri/transparent-background) | not separately stated | Unverified | 1024 base | not stated | none found |
| IS-Net general use (current) | [Apache-2.0](https://github.com/xuebinqin/DIS) | **not stated on the page** | Unverified | 1024 | runs on our CPU today | – |
| SAM 3 / SAM 3.1 | [SAM License, 19 Nov 2025](https://raw.githubusercontent.com/facebookresearch/sam3/main/LICENSE) | same | No commercial ban found; military, nuclear, weapons and similar uses banned | [1008 × 1008](https://raw.githubusercontent.com/facebookresearch/sam3/main/sam3/model_builder.py) | not stated; [848M parameters](https://github.com/facebookresearch/sam3) | [$0.005 per request](https://fal.ai/models/fal-ai/sam-3/image/llms.txt) |
| ViTMatte | [MIT](https://github.com/hustvl/ViTMatte) | [Apache-2.0 tag on Hugging Face](https://huggingface.co/hustvl/vitmatte-base-composition-1k) | **Grey area**, see below | needs a trimap | not stated | none found |
| MEMatte | [MIT](https://github.com/linyiheng123/MEMatte) | not separately stated | Grey area | high resolution, with a token cap to save memory | adjustable | none found |
| SDMatte / LiteSDMatte | [MIT](https://github.com/vivoCameraResearch/SDMatte) | not separately stated | Grey area | latency tested at 1K | not stated | none found |
| ZIM | [CC BY-NC 4.0](https://github.com/naver-ai/ZIM) | not separately stated | **No** | not stated | not stated | none |
| SAM2Matting (June 2026) | not confirmed | [CC BY-NC-SA 4.0](https://huggingface.co/FudanCVL/SAM2Matting) | **No** | – | not stated | none |
| FBA Matting | [MIT](https://github.com/MarcoForte/FBA_Matting) | Adobe dataset terms, non-commercial only | **No** | needs a trimap | – | none |

Other commercial APIs:
- Ideogram $0.01 and Pixelcut $0.016 per image on fal ([fal guide, 2 Dec 2026](https://fal.ai/learn/tools/best-background-remover-apis-2026)).
- Photoroom $0.02 per image, up to 6,000 px on the widest side, 25 MP recommended ([Photoroom](https://www.photoroom.com/api/pricing)).
- BRIA direct $0.018, or $0.025 with a prompt. Self-hosting is custom-priced ([BRIA](https://bria.ai/pricing)).

**BiRefNet details that affect implementation**
- BiRefNet_HR on DIS-VD: at 2048 px it scores maxF .925, wF .894, MAE .026, S .927. The same weights at 1024 px fall to .876 / .840 / .041 / .893. The standard model does better at 1024 than at 2048 ([model card](https://huggingface.co/ZhengPeng7/BiRefNet_HR)).
- The repo's model table gives HCE 881 for the general 2048 model and 1069 for the general 1024 model ([repo](https://github.com/ZhengPeng7/BiRefNet)).
- BiRefNet_HR-matting is trained at 2048 "with transparency"; maxF is .974 on AM-2k and .980 on P3M-500-NP at 2048 ([model card](https://huggingface.co/ZhengPeng7/BiRefNet_HR-matting)). Those test sets are animals and people.
- fal's `birefnet/v2` endpoint serves **BiRefNet v1**, not BiRefNet-V2 ([repo](https://github.com/ZhengPeng7/BiRefNet)). Its models are Light, Light 2K, Heavy, Matting, Portrait and Dynamic. It accepts 1024, 2048 or 2304 px, with 2304 for Dynamic only. `refine_foreground` is on by default and `mask_only` is available ([schema](https://fal.ai/models/fal-ai/birefnet/v2/llms.txt)). HR and HR-matting are not listed.
- Speed at 2048 px on an RTX 5090: v1 7.3 FPS, V2 4.1 FPS, V2-lite 11.8 FPS ([V2 repo](https://github.com/ZhengPeng7/BiRefNet-V2)). The v1 README quotes different V2 figures at 1024 (18.4 FPS and 3.2 GB, against 24.0 FPS and 1.8 GiB in the V2 repo), so treat speeds as approximate.
- BiRefNet-V2 timeline: paper 8 Nov, weights 4 Dec, ONNX 7 Dec 2026. Released weights are DIS5K, COD and HRSOD only. General-use models are "Not available yet" and no matting weights are listed ([V2 repo](https://github.com/ZhengPeng7/BiRefNet-V2)).
- `rembg` (MIT) runs BiRefNet variants, BEN3 and IS-Net through ONNX on CPU or GPU, with optional colour decontamination and ViTMatte refinement. Its **default model is BRIA RMBG, which needs a paid agreement for commercial use** ([rembg](https://github.com/danielgatis/rembg)).

**Matting scores (soft edges and transparency)**

| Model | Test set | SAD (lower is better) | Needs | Source |
|---|---|---|---|---|
| ViTMatte-B / -S | Composition-1k | 20.33 / 21.46 | trimap | [repo](https://github.com/hustvl/ViTMatte) |
| MEMatte-B / -S | Composition-1k | 21.06 / 21.90 | trimap | [repo](https://github.com/linyiheng123/MEMatte) |
| FBA | Composition-1k (dataset inferred from page) | 26.4 | trimap | [repo](https://github.com/MarcoForte/FBA_Matting) |
| Matte Anything (SAM + ViTMatte) | Composition-1k | 26.2 | click, box or text | [paper](https://ar5iv.labs.arxiv.org/html/2306.04121) |
| MEMatte-S, real-world weights | AIM-500 | 13.90 | trimap | [repo](https://github.com/linyiheng123/MEMatte) |
| SDMatte | AIM-500 | 19.45 | box | [paper, Huang et al. 2025](https://arxiv.org/html/2508.00443) |
| SmartMatting | AIM-500 | 25.33 | box | [same](https://arxiv.org/html/2508.00443) |

- SDMatte takes 1,014 ms and LiteSDMatte 366 ms for a 1K image on an H20 GPU ([paper](https://arxiv.org/html/2508.00443)).
- Trimap-based and box-based scores are not comparable: a trimap gives the model part of the answer.

**Vendor comparison (treat with caution)**
- BRIA's own test on 234 hard images ranks RMBG-3.0 first (average rank 1.51), then Photoroom 1.87, RMBG-2.0 2.16, remove.bg 2.22, Ideogram 2.76, BiRefNet via fal 3.56 ([RMBG-3.0 card](https://huggingface.co/briaai/RMBG-3.0)). BRIA sells the winner, and the card does not claim a jewellery subset.

### Inferences
- **Training-data licence risk.** FBA's author says weights trained on Adobe's matting dataset may be used only non-commercially ([FBA](https://github.com/MarcoForte/FBA_Matting)). ViTMatte's Composition-1k weights and SDMatte use the same data family, despite permissive tags. Keep them out of production until a lawyer or the authors confirm.
- BiRefNet is lower risk but not risk-free. Its matting and 2048 models list Distinctions-646, AM-2k and P3M-10k among training sets, and the author warns that dataset terms "may prohibit commercial use" of the *data* ([README](https://raw.githubusercontent.com/ZhengPeng7/BiRefNet/main/README.md)). He considers the *weights* usable.
- RMBG-3.0 is generative (an 8B flow-matching model working in a compressed latent space). Use only its alpha channel and keep RGB from the original photo, so metal and stones are never redrawn.
- At $0.000575 per second, a 2–5 second fal BiRefNet call costs about $0.001–$0.003. The duration is our assumption.

### Gaps
- No independent comparison of these models on jewellery was found.
- No CPU timing was found for BiRefNet at 2048 px. Expect it to be slow; measure it.
- IS-Net general-use weight terms are not stated on the repo page. The dataset terms sit in a PDF we did not read.

## 2. What is published about jewellery, thin, reflective or transparent objects?

### Takeaway
We found **no paper on jewellery cut-out or matting**. Jewellery papers cover recognition and virtual try-on. The nearest useful research is on tree-like thin objects (where the SAM family fails measurably) and transparent-object matting.

### Cited Findings
- **Shining Yourself: High-Fidelity Ornaments Virtual Try-on with Diffusion Model** — Miao, Huang, Han, Wang, Lin, Shen, CVPR 2025. About 64k image triplets across bracelets, rings, earrings and necklaces, with ornament masks. It does not name the masking tool or say the data will be released ([paper](https://arxiv.org/html/2503.16065v1)).
- **PM-Jewelry** — NeurIPS 2024 workshop, virtual try-on with latent diffusion ([listing](https://neurips.cc/virtual/2024/104989); search summary only).
- **Jewelry Recognition via Encoder-Decoder Models** — arXiv 2401.08003, recognition and captioning rather than segmentation ([paper](https://arxiv.org/pdf/2401.08003); search summary only).
- Public Roboflow jewellery datasets exist, such as [Bangle_Rings](https://universe.roboflow.com/bhavs-workspace/bangle_rings) and [segmentation for Jewelry images](https://universe.roboflow.com/piezee/segmentation-for-jewelry-images-jwpfx). Mask quality is unverified.
- **Quantifying the Limits of Segmentation Foundation Models** — Zhang, Konz, Kramer, Mazurowski, WACV 2026. SAM, SAM 2 and HQ-SAM get worse as objects become more tree-like or blend into the background, and fine-tuning did not fix it ([abstract](https://arxiv.org/abs/2412.04243)). On real data, one tree-likeness measure correlates with IoU at |ρ| = 0.79 on average ([full text](https://arxiv.org/html/2412.04243v3)). SAM 3 was not tested.
- **TOM-Net: Learning Transparent Object Matting from a Single Image** — Chen, Han, Wong, CVPR 2018. It treats clear objects as a mask plus an attenuation mask plus a refractive flow field, not a simple alpha ([abstract](https://arxiv.org/abs/1803.04636)).
- **TransMatting: Enhancing Transparent Objects Matting with Transformers** — Cai, Xue, Xu, Guo, ECCV 2022 ([abstract](https://arxiv.org/abs/2208.03007)). Its later version counts only 86, 79 and 76 transparent images in Composition-1k, Distinctions-646 and AIM-500 ([paper](https://arxiv.org/pdf/2303.06476); search summary only).
- **Matte Anything** — Yao, Wang, Ye, Liu, 2023. Uses a text detector to mark glass-like regions as "unknown" so the matting model solves them as semi-transparent ([paper](https://ar5iv.labs.arxiv.org/html/2306.04121)).

### Inferences
- A chain or jaali pattern is close to the "tree-like, low contrast" case, so a SAM mask should **locate** the piece, never serve as the final edge.
- Faceted stones in a closed metal setting should be kept opaque (alpha = 1). The stone shows its own facets and reflections, and making it semi-transparent would look washed out on a new background. Reserve partial alpha for true see-through glass or open-set clear stones.
- Alpha cannot remove skin or cloth colour refracted or reflected *inside* a stone or polished metal. That is a retouching or re-shoot problem.

### Gaps
- Nothing found on kundan, polki, filigree or jaali specifically.
- No 2025–26 paper on transparent-object *alpha matting* surfaced; the search was not exhaustive.

## 3. Is coarse-to-fine supported, and can SAM 3 exclude the hand or bust?

### Takeaway
Yes, with decent but indirect evidence: published results improve when the model works at its trained high resolution and when local windows are refined. SAM 3 supports text plus negative boxes, so "necklace, but not this region" is a supported prompt. How well it works on Indian jewellery in a hand or on a bust is **untested**.

### Cited Findings
**Evidence for crop and high resolution**
- BiRefNet_HR gains .049 maxF going from 1024 to 2048 px (.876 to .925) ([card](https://huggingface.co/ZhengPeng7/BiRefNet_HR)).
- LawDIS refines windows after a first whole-image pass. With automatic windows on DIS-TE4, weighted F rises 1.7 points, boundary IoU 2.9 points and HCE falls by 767 from 2,481. Windows are cropped, upsampled to 1024 and pasted back; where windows overlap, the one with the larger overlap share is used ([Yan et al., ICCV 2025](https://arxiv.org/html/2508.01152v1)).
- LawDIS seeds the refinement with the first mask. Starting from noise instead cut weighted F by 4.7 points, so local windows need global context ([same](https://arxiv.org/html/2508.01152v1)).
- MVANet also splits the image into distant and close-up views ([repo](https://github.com/qianyu-dlut/MVANet)).
- **Counter-evidence:** the thin-structure study says SAM's failures cannot be explained by resolution alone, and it did not test cropping ([paper](https://arxiv.org/html/2412.04243v3)).

**What SAM 3 can do**
- Text prompts are short noun phrases. It handles one or two attributes well and is weaker zero-shot on fine-grained niche concepts ([SAM 3 paper](https://arxiv.org/html/2511.16719)).
- Text plus a negative box is documented: the example segments "handle" but excludes the oven handle using box label 0 ([Transformers docs](https://huggingface.co/docs/transformers/model_doc/sam3)).
- fal's SAM 3 page lists `prompt`, `point_prompts`, `box_prompts`, up to 32 masks, scores and boxes. It does **not** document negative labels ([schema](https://fal.ai/models/fal-ai/sam-3/image/llms.txt)). Self-host if we need them.
- Input is fixed at 1008 px, and the docs warn that other sizes may reduce accuracy ([docs](https://huggingface.co/docs/transformers/model_doc/sam3)). Internal feature maps reach 288 × 288 ([docs](https://huggingface.co/docs/transformers/model_doc/sam3)).
- Few-shot tuning helps on unusual domains: 10 examples raised RF-100VL from 15.2 to 36.5 AP ([paper](https://arxiv.org/html/2511.16719)).
- SAM 3.1 (27 March 2026) mainly speeds up multi-object video tracking, so it brings little for still photos ([repo](https://github.com/facebookresearch/sam3)).
- Alternative: RMBG-3.0 accepts plain-word prompts such as "only the chair" ([schema](https://fal.ai/models/bria/rmbg-3/llms.txt)).

### Inferences
**Why the current setup loses chains.** In a 4000 px wide photo squeezed to 1024 px, everything shrinks about 3.9 times. A 3 px chain link becomes under 1 px. Cropping to a 1,500 px piece and running at 2048 px enlarges it instead.

**Recommended procedure**
1. Fix rotation; keep the full-resolution original.
2. Run SAM 3 with the category the jeweller already picked ("necklace", "earring", "ring", "bangle"). Run separate prompts for "hand", "finger", "mannequin", "display stand", "price tag" and "thread".
3. Merge the jewellery instances (a pair of earrings is two). Take the box and add 10–15% margin. If the score is low, ask the user to draw a box.
4. Run BiRefNet_HR on that crop at 2048 px. Compare with HR-matting for pearls and soft edges.
5. If the crop is much larger than 2048 px, tile it with about 25% overlap. Blend tiles smoothly, and accept tile detail only where it agrees with the whole-crop mask, to stop background texture leaking in.
6. Combine: `final = BiRefNet alpha × dilated SAM jewellery mask`, then subtract the hand, bust and tag masks **only** where they do not overlap the jewellery mask. Dilate by roughly 1–2% of the crop width so SAM's coarse edge never cuts a chain.
7. Check holes: in jaali and chain loops, compare colour inside each opening with the nearby background, and clear openings that match.
8. Show a preview with keep/erase brushes when automatic checks fail.

Steps 5–7 and all the percentages are starting points to tune, not published values.

**Hosted cost.** SAM 3 at $0.005 plus BiRefNet at about $0.001–$0.003 is roughly **$0.006–$0.008 per photo**. RMBG-3.0 alone is $0.018.

### Gaps
- No published test of SAM 3 on "necklace vs bust" or "ring vs finger" was found. This is the first experiment to run.
- SAM 3 memory needs are not stated on the pages read.

## 4. Completing parts hidden by fingers, tags or stands

### Takeaway
Completion models produce plausible guesses, not the real piece. For something sold by exact design and stone count, do not invent hidden jewellery by default: ask for another photo. Filling *background* is fine.

### Cited Findings
- **Contact-Aware Amodal Completion for Human-Object Interaction** — Chi, Sachdeva, Huang, Lee, ICCV 2025. The closest match to hand-held items. It reaches 77.6% mIoU on BEHAVE against 69.6% for pix2gestalt, and users preferred it 68% of the time. Failures include wrong orientation, wrong completion of complex shapes, and different answers on repeated runs ([paper](https://arxiv.org/html/2508.00427v1)).
- **Open-World Amodal Appearance Completion** — Ao, Jiang, Ke, Ehinger (arXiv 2411.13019). People preferred it 41.9% of the time against 28.0% for pix2gestalt. Rater agreement was only "fair" (κ = 0.319), and the authors call their appearance metrics rough because no true answer exists ([paper](https://arxiv.org/html/2411.13019v1)).
- **SynergyAmodal** (2025) adds text control and notes that complete ground truth is inherently hard to obtain ([paper](https://arxiv.org/html/2504.19506v1); search summary only).

**Rules**
- **ASCI (India, self-regulator)** guidelines on synthetic content **take effect 29 December 2026**. Misleading ads are not allowed even with an AI label. A label is required where synthetic content materially influences the buyer and hiding it would mislead. Routine edits that do not change the substance need no label ([Khaitan & Co, 12 Oct 2026](https://www.khaitanco.com/sites/default/files/2026-10/Ergo_ASCI%20Guidelines%20on%20SGC%20Labelling_12%2010%202026.pdf)).
- **IT Rules amendment (India, in force 20 February 2026)** excludes good-faith edits such as colour correction and noise reduction that do not materially change content. Platforms offering generation tools have labelling and metadata duties for covered content, and its definition focuses on depicting a person or event as real ([Nishith Desai](https://www.nishithdesai.com/research-and-articles/hotline/technology-law-analysis/deepfakes-disclosure-and-due-diligence-unpacking-indias-sgi-amendments-15532)).
- **US FTC Jewelry Guides** say an image showing a gemstone larger than it is may mislead unless true size is disclosed ([16 CFR 23.1, note 3](https://www.law.cornell.edu/cfr/text/16/23.1)).

### Inferences

| What is hidden | What to do |
|---|---|
| Background behind the removed hand or stand | Fill or replace freely |
| A thin thread, tag string or small dust spot crossing metal | Small inpaint; show the seller before/after |
| A repeating chain section under a finger | Prefer a second photo. If completed, the seller must approve and the picture is marked "part reconstructed" |
| Stones, motif, clasp, hallmark or pendant | **Never generate.** Ask for another angle |

- When a second photo shows the hidden part, copy those real pixels after aligning the two photos.
- Record a "reconstructed area" mask with each job, so disclosure and disputes can be handled.
- Whether a plain product picture falls inside the IT Rules definition is a legal question. Get advice before launch.

### Gaps
- No amodal study tests jewellery, repeating patterns or stone counts, so no reliability figure exists for our case.

## 5. Removing background colour from edges (skin, velvet, green)

### Takeaway
Use **pymatting's multi-level foreground estimation** on every cut-out. It is MIT-licensed, runs on CPU, and was about 13–19 times faster than the closed-form method in its authors' test while matching or beating it on most measures.

### Cited Findings
- **Fast Multi-Level Foreground Estimation** — Germer, Uelwer, Conrad, Harmeling, ICPR 2020 ([abstract](https://arxiv.org/abs/2006.14970)). It was best on SAD and gradient error for three of four input mattes. Average time was 1.48–2.04 s against 26.3–27.9 s for closed-form. The authors say its strong colour spreading suits imperfect alphas ([PDF, Tables I–II](https://arxiv.org/pdf/2006.14970)).
- Warning from the same paper: when alpha was overestimated on a **wire mesh** image, closed-form left a green mesh and the other methods left dark blotches ([PDF, Fig. 9](https://arxiv.org/pdf/2006.14970)). That is very close to our jaali case.
- PyMatting is MIT and offers both methods, with CPU, CUDA and OpenCL versions of the multi-level one ([repo](https://github.com/pymatting/pymatting)).
- BiRefNet's own `refine_foreground` takes about 80 ms on an RTX 5090 ([repo](https://github.com/ZhengPeng7/BiRefNet)); fal enables it by default ([schema](https://fal.ai/models/fal-ai/birefnet/v2/llms.txt)).
- FBA predicts foreground, background and alpha together, but its weights are non-commercial ([repo](https://github.com/MarcoForte/FBA_Matting)).

### Inferences
Implementation, at full resolution:

```python
from pymatting import estimate_foreground_ml
fg = estimate_foreground_ml(rgb_float, alpha_float)   # both 0..1
out = rgb_float.copy()
edge = (alpha_float > 0) & (alpha_float < 0.98)
out[edge] = fg[edge]                                  # keep real pixels inside
```

- Changing only edge pixels keeps the interior exactly as photographed, which suits our "real pixels" rule.
- Do not apply global skin-colour or green suppression: gold is close to skin in hue, and emeralds are green. Limit any extra correction to a 2–4 px edge band.
- Fix alpha first. Colour cleanup cannot rescue a filled-in jaali opening.
- The current guided filter can blur alpha across thin links. Test the new model with and without it.

### Gaps
- No study of skin-colour spill on gold was found.

## 6. Testing on our own photos without expert labels

### Takeaway
Create our own ground truth by photographing the same piece on two or more plain backgrounds without moving it. Then track hole and chain errors, because average pixel error hides them.

### Cited Findings
- Triangulation matting recovers alpha from the same object on two known, different backgrounds — Smith and Blinn, "Blue Screen Matting", SIGGRAPH 1996 ([Microsoft Research](https://www.microsoft.com/en-us/research/?p=154270)).
- The standard matting benchmark reports SAD, MSE, gradient and connectivity errors — Rhemann et al., CVPR 2009 ([alphamatting.com](https://alphamatting.com/eval_28.php), [paper page](https://www.microsoft.com/en-us/research/?p=157344)).
- HCE estimates the mouse clicks needed to fix a mask — Qin et al., 2022 ([DIS5K paper](https://arxiv.org/abs/2203.03041)).
- clDice compares masks with their skeletons and is designed to assess connectedness in tube-like structures — Shit et al., CVPR 2021 ([paper](https://arxiv.org/abs/2003.07311)).
- MatAnyone 2 has a learned matte-quality checker that needs no ground truth at use time, but it was trained on human portraits ([paper](https://arxiv.org/html/2512.11782v2)). Do not rely on it for jewellery.

### Inferences
**A. Small truth set (about one day)**
- 20 pieces, tripod, locked exposure. Shoot each on black, white and one colour without touching it. Solve alpha from two backgrounds and check it against the third.
- Polished metal reflects the backing and clear stones refract it, so the maths breaks there. Fill the interior by hand and trust the method mainly for outlines and openings.
- Paste the extracted pieces onto real photos of hands, velvet, trays and cloth to make many test images with known answers.

**B. Scores on the truth set**

| Score | Catches |
|---|---|
| SAD and gradient error, edge band only | Soft or jagged edges |
| clDice | Broken chains |
| Opening count: found vs true | Filled jaali and links |
| Number of separate parts | Lost earring, stray blobs |
| Colour error in the edge band | Skin or cloth tint |

**C. Automatic checks on every customer photo (no truth needed)**

| Check | Starting trigger for review |
|---|---|
| BiRefNet at 1024 vs 2048, overlap | below 0.95 |
| BiRefNet vs a second model (BEN3), overlap | below 0.93 |
| Original vs mirrored input, overlap | below 0.97 |
| Share of alpha outside the dilated SAM mask | above 2% |
| Hand or tag mask overlapping the cut-out | above 1% |
| Skin-like colour in the edge band vs interior | clearly higher |
| Mask touches the crop edge | always |

These thresholds are guesses to calibrate on 50 photos.

**D. Quick human test.** Show each cut-out on white, black and mid-grey at 200% zoom. Two people answer: all parts present, openings clear, no leftover skin or cloth, no colour fringe. Compare models side by side with names hidden.

**First experiment.** 50 real photos (10 each: in hand, bust, tray, cloth, tag visible). Compare:
1. the current IS-Net setup;
2. BiRefNet_HR on the whole image;
3. SAM 3 crop + BiRefNet_HR;
4. SAM 3 crop + BiRefNet_HR-matting;
5. RMBG-3.0 via API.

API cost is at most 50 × ($0.005 + $0.003 + $0.018), about $1.30.

### Gaps
- No validated no-reference matting score for products was found.

## 7. Decision summary

### Takeaway
Choose SAM 3 to locate, BiRefNet_HR at 2048 px to cut, pymatting to clean edges, original pixels for RGB, and a user brush or re-shoot for hard cases.

### Cited Findings
- Each component's licence, price and scores are sourced in sections 1, 3 and 5.

### Inferences

| Stage | First choice | Fallback | Avoid in production |
|---|---|---|---|
| Locate and exclude hand/bust | SAM 3 (fal $0.005, or self-host for negative boxes) | User-drawn box | SAM mask as final edge |
| Cut out | BiRefNet_HR at 2048 on the crop, self-hosted on serverless GPU | fal BiRefNet Dynamic at 2304; RMBG-3.0 API at $0.018 for flagged photos | FlowDIS, ZIM, SAM2Matting, self-hosted RMBG |
| Soft edges | BiRefNet_HR-matting | – | FBA weights; ViTMatte and SDMatte until data licence is cleared |
| Edge colour | pymatting multi-level | BiRefNet `refine_foreground` | Global colour suppression |
| Hidden parts | Second photo | Seller-approved small inpaint | Generating stones or motifs |

**Order of work**
1. Swap in crop + BiRefNet via fal. No GPU needed, so this is the quickest gain.
2. Build the 50-photo test and the two-background truth set.
3. Self-host BiRefNet_HR if it beats fal's Dynamic model. About 5 GiB at 2048 px suggests a small GPU is enough.
4. Re-check BiRefNet-V2 for general-use weights each month. It should be close to a drop-in replacement.
5. If SAM 3 struggles with Indian categories, fine-tune it on a few dozen labelled photos.

### Gaps
- The recommendation rests on general benchmarks. Our 50-photo test decides it.
- Serverless GPU prices were not researched here.
