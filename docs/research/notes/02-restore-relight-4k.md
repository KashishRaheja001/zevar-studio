# Photo restoration, relighting and true-4K upscaling for jewellery photos

Checked 23 December 2026. Prices are public list prices in USD. No paid API was called and no model was run, so every "best for jewellery" statement below is an inference until tested on real pieces.

**How to read this**
- "4K output" means 3072×4096 = 12.58 megapixels (MP). Costs are worked out from the list price unless marked "flat".
- **[V]** = read on the primary page (price page, licence file, model card or paper). **[S]** = secondary source or search summary only. **[U]** = unverified.
- Paper numbers marked [V] came from the paper's HTML, some through an automated page reader. Re-check a figure before quoting it publicly.

## 1. Upscalers: which are faithful, which invent, and what do they cost?

### Takeaway
SeedVR2 on fal.ai really is $0.001/MP (about $0.013 per 4K image) and its weights are Apache-2.0. It is still a generative model, and its own authors warn that it over-generates detail on inputs that are already clean, which describes a 2K AI render. Use it for backdrops, models and whole AI-drawn scenes. Do not let it be the final word on the jewellery pixels.

### Cited Findings

**Price, licence and behaviour (3072×4096 output)**

| Upscaler | List price | Cost per 4K image | Weights licence | Faithful or inventing? |
|---|---|---|---|---|
| SeedVR2 on fal | $0.001/MP [V] — [fal](https://fal.ai/models/fal-ai/seedvr/upscale/image/llms.txt) | **$0.0126** | Apache-2.0 [V] — [HF 7B](https://huggingface.co/ByteDance-Seed/SeedVR2-7B) | Generative, one step. Good structure; over-generates on clean inputs (see below) |
| SeedVR2 Seamless on fal | $0.0025/MP [V] — [fal](https://fal.ai/models/fal-ai/seedvr/upscale/image/seamless/llms.txt) | $0.0315 | same | For tiling textures; not needed here |
| Recraft Crisp on fal | $0.004 flat [V] — [fal](https://fal.ai/models/fal-ai/recraft/upscale/crisp/llms.txt) | $0.004 if it reaches 4K | Closed | Described as "refining small details and faces". Page gives no scale factor or output size. PNG input only |
| Topaz Precision (Standard V2, High Fidelity V2/V3) on fal | $0.08 per started 24 MP of output [V] — [fal](https://fal.ai/models/topaz/upscale/image/precision/llms.txt) | **$0.08** | Closed | fal calls it "Classic (non-generative) upscaling that stays faithful to the source pixels" (vendor claim) |
| Topaz direct API | $0.10/credit (Developer, $50/mo) or $0.08/credit (Scale, $240/mo); one credit covers up to 24 MP [V] — [Topaz](https://www.topazlabs.com/api) | $0.08–0.10 | Closed | same models |
| Topaz Generative (Wonder 3.5) on fal | $0.24 per 24 MP; other models in the family $0.48 — [fal guide](https://fal.ai/learn/tools/image-to-image-upscalers) | $0.24+ | Closed | **Inventing**: "reconstructs and invents detail the source no longer has" — [fal](https://fal.ai/models/fal-ai/topaz/upscale/image/generative/llms.txt) |
| Topaz Creative (Bloom 2) on fal | $0.96 per 24 MP — [fal guide](https://fal.ai/learn/tools/image-to-image-upscalers) | $0.96 | Closed | **Inventing** by design |
| Bria Upscale Exact on fal | $0.08 up to 24 MP [V] — [fal](https://fal.ai/models/bria/upscale/image/exact/llms.txt) | **$0.08** | Closed (hosted) | Vendor says it preserves content, text and colours. The same page says it runs "Fibo-2.0-upscaler-2step", so it is a generative model |
| Crystal Upscaler on fal | $0.016/MP [V] — [fal](https://fal.ai/models/clarityai/crystal-upscaler/llms.txt) | $0.20 | Closed | Creativity defaults to 0 — [fal guide](https://fal.ai/learn/tools/image-to-image-upscalers). Aimed at faces and portraits [S] |
| Clarity Upscaler on fal | $0.03/MP [V] — [fal](https://fal.ai/models/fal-ai/clarity-upscaler/llms.txt) | $0.38 | [U] (no LICENSE file found at the repo root) | **Inventing**: default creativity 0.35, prompt-steered |
| Clarity on Replicate | about $0.012/run, about 11 s on an A100; varies with input [V] — [Replicate](https://replicate.com/philz1337x/clarity-upscaler) | varies; 4K cost [U] | [U] | same |
| Real-ESRGAN on fal | $0.00111 per compute second [V] — [fal](https://fal.ai/models/fal-ai/esrgan/llms.txt) | seconds per 4K image [U] | BSD-3 [V] — [LICENSE](https://raw.githubusercontent.com/xinntao/Real-ESRGAN/master/LICENSE) | GAN; artefact-prone (see below) |
| Nano Banana 3 upsample (Google) | 1,120 input tokens plus 3,780 output tokens at 4K [V] — [Google docs](https://aistudio.google.com/docs/image-generation); $0.113 per 4K image [V] — [Google pricing](https://aistudio.google.com/docs/pricing) | **about $0.115** | Closed | **Inventing**: "The upsampler writes its own detail-enrichment prompt" — [Google docs](https://aistudio.google.com/docs/image-generation) |
| Imagen upscale (Google) | n/a | n/a | Closed | **Gone from the Gemini API**: "Imagen models are shut down" [V] — [Google docs](https://aistudio.google.com/docs/image-generation). The old Vertex upscale page returned 404; Vertex status [U] |

**Research models: licences**
- SUPIR: "strictly for non-commercial purposes" without written permission [V] — [GitHub](https://github.com/Fanghua-Yu/SUPIR)
- HYPIR: also declared non-commercial; proprietary SupPixel licence; commercial use needs authorisation [V] — [GitHub](https://github.com/XPixelGroup/HYPIR), [LICENSE](https://raw.githubusercontent.com/XPixelGroup/HYPIR/main/LICENSE)
- DreamClear: Apache-2.0 for code and weights; PixArt-α base; the example code defaults to 2 GPUs [V] — [GitHub](https://github.com/shallowdream204/DreamClear)
- ODTSR (one-step, newer): Apache-2.0 repo licence [V] — [LICENSE](https://raw.githubusercontent.com/RedMediaTech/ODTSR/main/LICENSE). Weight terms not separately checked [U]
- AuraSR-v2: Apache-2.0 tag [V] — [HF](https://huggingface.co/fal/AuraSR-v2)
- HiFiPix (Oct 2026): states "Code and models will be released" — [arXiv 2610.35515](https://arxiv.org/html/2610.35515v1). Not usable yet as far as found
- ScaleSR (Dec 2026): project page exists; release of weights [U] — [arXiv 2612.01466](https://arxiv.org/html/2612.01466)
- No "SeedVR3" or "SeedVR2.5" turned up in one search. SeedVR2 appears to be the latest public version [S] — [ByteDance repo](https://github.com/ByteDance-Seed/SeedVR)

**Evidence on fidelity and hallucination**
- SeedVR2's authors: it "tends to overly generate details on inputs with very light degradations, e.g., 720p AIGC videos, leading to oversharpened results occasionally" [V] — [arXiv 2506.05301](https://arxiv.org/html/2506.05301). The model card repeats this and adds that it may "generate unpleasing details" on heavy degradation — [HF](https://huggingface.co/ByteDance-Seed/SeedVR2-7B)
- On pixel fidelity SeedVR2 trails a non-generative method on SPMCS: PSNR 22.90 against 24.19 for RealViformer. It leads on LPIPS on most synthetic sets — [arXiv 2506.05301](https://arxiv.org/html/2506.05301)
- Hallucination Score (HS, higher = less hallucination) on a synthetic test set: PiSA-SR 3.58, StableSR 3.36, SeeSR 2.99, **Real-ESRGAN 2.78**, PASD 2.54. Bicubic scores 4.67 because it adds nothing [V] — [arXiv 2507.14367](https://arxiv.org/html/2507.14367v2)
- Real-ESRGAN's own paper admits twisted lines from aliasing and unpleasant GAN artefacts [S] — [arXiv 2107.10833](https://arxiv.org/pdf/2107.10833)
- fal's own comparison (Nov 2025, vendor blog, mostly one portrait) rated SeedVR and Recraft highly for staying close to the input. It said Topaz made eyes look "synthetic". It does not say which Topaz model — [fal blog](https://blog.fal.ai/comparing-the-best-ai-upscalers-for-video-and-images/)
- A 28-person study of 4K *video* upscaling found SeedVR2, DOVE and Topaz Starlight Mini best and roughly tied. Topaz Rhea was the most stable but recovered less detail. The authors say no tested metric can replace human checking — [arXiv 2605.25940](https://arxiv.org/html/2605.25940)
- At a real 4096×4096 output (×4), good methods still reach only about 23–25 dB PSNR: ODTSR 24.58, ScaleSR 24.57, OSEDiff 24.44, TSD-SR 23.37, HYPIR 23.10. ODTSR had the best LPIPS and DISTS of the rows read — [arXiv 2612.01466](https://arxiv.org/html/2612.01466)

**Speed**
- 4096×4096 on one A100 80GB: ScaleSR 3.1 s, VOSR-s1 11.7 s, HYPIR 23.8 s, ODTSR 67.5 s, OSEDiff 98.6 s, SUPIR 533 s [V] — [arXiv 2612.01466](https://arxiv.org/html/2612.01466), Table S1
- SeedVR2 to 2160p: about 11 s per frame on a 40GB A100 [V] — [arXiv 2605.25940](https://arxiv.org/html/2605.25940)
- Google advises a client timeout of 300 s or more for 4K upsampling — [Google docs](https://aistudio.google.com/docs/image-generation)

**Useful SeedVR settings**
- fal exposes `upscale_factor` 1–10 (default 2), `target_resolution` up to 2160p, `noise_scale` 0–1 (default 0.1) and `output_format` (default **jpg**; choose png) — [fal](https://fal.ai/models/fal-ai/seedvr/upscale/image/llms.txt)
- The ComfyUI version ships colour-correction modes and recommends LAB for the highest fidelity to the original. It says GGUF Q4 models run on about 8GB and FP16 wants 24GB+ — [README](https://raw.githubusercontent.com/numz/ComfyUI-SeedVR2_VideoUpscaler/main/README.md)

### Inferences
- **Topaz Precision is the best paid fallback for the jewellery layer**, because it is the only option sold as non-generative. It costs about 6× SeedVR but is still only $0.08.
- Lanczos resizing is free and cannot invent a stone. Below about 1.5–2× enlargement it is the safest choice for the jewellery layer.
- fal's SeedVR input schema lists no colour-correction setting. Add your own step: replace the low-frequency colour of the upscaled image with that of the input.
- Self-hosting saves nothing at low volume. At fal's H100 list price of $4.50/h ([fal](https://fal.ai/models/fal-ai/seedvr/upscale/image/seamless/llms.txt)), 11 s of compute is about $0.014 before cold starts. That is the same as the hosted price.

### Gaps
- No jewellery-specific upscaler benchmark was found, and none that ranks SeedVR2 *image* mode against Topaz, Bria or Recraft on hallucination.
- fal does not say on the image page whether SeedVR megapixels are counted on input or output. Its video page counts the *upscaled* video, so output is assumed above.
- fal latency for a 4K SeedVR image is not published.
- Whether paying a host for SUPIR or HYPIR gives commercial rights was not settled. Avoid both.

## 2. Perception versus distortion: what is "honest 4K"?

### Takeaway
It is mathematically proven that a restorer cannot be both the most faithful and the most natural-looking. Honest 4K depends on how many real pixels the *piece* has in the source photo, not on the size of the final file.

### Cited Findings
- Blau and Michaeli prove that distortion and perceptual quality trade off, for any distortion measure — [arXiv 1711.06077](https://arxiv.org/abs/1711.06077) (CVPR 2018)
- Baker and Kanade show that reconstruction constraints give less and less useful information as magnification grows. Going further needs "hallucination" by recognition [S] — [CMU](https://ri.cmu.edu/publications/limits-on-super-resolution-and-how-to-break-them)
- A University of Washington slide puts the practical limit at about 4× [S] — [UW](https://courses.cs.washington.edu/courses/cse576/13sp/lectures/compPhoto_files/v3_slide0105.htm)
- Normal quality scores do not catch invented detail. Correlation with human hallucination ratings: PSNR 0.36, LPIPS 0.23, MUSIQ −0.16, DINO-feature proxy 0.68 [V] — [arXiv 2507.14367](https://arxiv.org/html/2507.14367v2)
- A second 2026 metric agrees: VHA reaches Spearman 0.618 against 0.282 for the best conventional metric — [arXiv 2610.25770](https://arxiv.org/html/2610.25770)
- The same system shows both ends of the trade. 4KAgent's "fidelity" profile gets 29.43 dB PSNR and its "perception" profile 24.76 dB, while the perception profile looks better on no-reference scores — [arXiv 2507.07105](https://arxiv.org/html/2507.07105)

### Inferences
- **Working rule.** Magnification M = piece width in the output ÷ piece width in the source photo.
  - M ≤ 1: fully honest 4K. Only resize.
  - 1 < M ≤ 2: acceptable with Lanczos or Topaz Precision.
  - 2 < M ≤ 4: warn the user; detail is partly guessed.
  - M > 4: do not call it 4K. Ask for a closer photo.
  - The bands at 2 and 4 are our engineering choice, only loosely backed by the sources above. Calibrate them on real pieces.
- **A 12 MP phone photo (3024×4032 = 12.2 MP) already has almost as many pixels as a 3072×4096 output.** If the ring fills the same share of both frames, no upscaling of the ring is needed.
- **This is the main weakness of the current plan.** Drawing the piece at 2K discards real customer pixels, and SeedVR then replaces them with guesses. In Nano Banana 3 a 3:4 image at 2K is 1752×2336 ([Google docs](https://aistudio.google.com/docs/image-generation)), so 3072×4096 needs a 1.75× enlargement.
- Never use MUSIQ-type "looks good" scores as the pass/fail check. Use DINO features, keypoint matching and colour difference.

### Gaps
- No source gives a minimum pixels-per-stone figure for jewellery. Suggested test: find the smallest stone diameter, in source pixels, at which people count stones correctly.

## 3. Phone-photo fixes: what is safe classically, and what needs AI?

### Takeaway
White balance, exposure and light denoising can be done safely in OpenCV at no cost. Motion blur, heavy defocus and blown highlights cannot be truly recovered, so detect them and ask for another photo.

### Cited Findings

| Problem | Safe first step | AI option and licence |
|---|---|---|
| Noise | OpenCV `fastNlMeansDenoisingColored`; works in CIELAB with separate strength for lightness and colour. A high `h` also removes detail [S] — [OpenCV](https://docs.opencv.org/3.4/d1/d79/group__photo__denoise.html) | SCUNet, Apache-2.0 [V] — [LICENSE](https://raw.githubusercontent.com/cszn/SCUNet/main/LICENSE); NAFNet on fal $0.0225/MP [V] — [fal](https://fal.ai/models/fal-ai/nafnet/denoise/llms.txt) |
| JPEG blocks | Avoid re-saving; ask for the original file | FBCNN, Apache-2.0 [V] — [LICENSE](https://raw.githubusercontent.com/jiaxi-jiang/FBCNN/main/LICENSE); SwinIR, Apache-2.0 [V] — [LICENSE](https://raw.githubusercontent.com/JingyunLiang/SwinIR/main/LICENSE) |
| Motion or focus blur | Detect and ask for a re-shoot | NAFNet, MIT [V] — [LICENSE](https://raw.githubusercontent.com/megvii-research/NAFNet/main/LICENSE); Restormer, MIT [V] — [LICENSE](https://raw.githubusercontent.com/swz30/Restormer/main/LICENSE.md); NAFNet deblur on fal $0.0225/MP [V] — [fal](https://fal.ai/models/fal-ai/nafnet/deblur/llms.txt) |
| White balance | One gain per colour channel, taken from a white card. OpenCV xphoto has `applyChannelGains`, `GrayworldWB` and `LearningBasedWB` [S] — [OpenCV](https://docs.opencv.org/5.0/extra_modules/xphoto.html) | Afifi's WB_sRGB and Deep White Balance are **CC BY-NC-SA, so not usable commercially** [V] — [WB_sRGB](https://raw.githubusercontent.com/mahmoudnafifi/WB_sRGB/master/LICENSE.md), [Deep WB](https://raw.githubusercontent.com/mahmoudnafifi/Deep_White_Balance/master/LICENSE.md) |
| Exposure from several shots | OpenCV `AlignMTB` + `MergeMertens` exposure fusion [S] — [OpenCV](https://docs.opencv.org/4.x/dc/d81/photo_8hpp.html) | not needed |
| Shallow focus on macro shots | Focus stacking: align, then pick the sharpest areas with a Laplacian measure. Use a homography for hand-held shots [S] — [focus-stack](https://github.com/barakplasma/focus-stack), [example](https://github.com/sjawhar/focus-stacking) | none verified |
| Blown highlights | Detect and warn | Diffusion HDR methods fill them with *generated* content — [arXiv 2602.19706](https://arxiv.org/html/2602.19706), [arXiv 2405.15468](https://arxiv.org/html/2405.15468v1) |

- Phone colour is not neutral by design. In a 2025 study, user-preferred white balance was chosen in 71.95% of trials over neutral and differed by 2.67° on average — [arXiv 2504.05623](https://arxiv.org/html/2504.05623v2) (ICCV 2025). Makers also bias it for brand style — [arXiv 2507.01342](https://arxiv.org/html/2507.01342v2)
- Wrong white balance is hard to undo in a JPEG because the camera applies further nonlinear colour changes afterwards — [Afifi et al., CVPR 2019](https://openaccess.thecvf.com/content_CVPR_2019/papers/Afifi_When_Color_Constancy_Goes_Wrong_Correcting_Improperly_White-Balanced_Images_CVPR_2019_paper.pdf)
- Multi-frame merging gives *real* extra detail, using hand tremor between RAW frames — [Wronski et al., arXiv 1905.03277](https://arxiv.org/abs/1905.03277). It needs a RAW burst, which an ordinary photo upload does not provide. An open reimplementation exists — [GitHub](https://www.github.com/Jamy-L/Handheld-Multi-Frame-Super-Resolution) (licence [U])
- UniHDR (Nov 2026) keeps unclipped pixels anchored to the input and generates only clipped ones, except in the last few steps — [arXiv 2611.40149](https://arxiv.org/abs/2611.40149). This is a good design pattern to copy

### Inferences
- **Gray-world white balance is risky for gold.** It assumes the average of the picture is grey, so a frame full of gold is pushed towards blue. Ask the jeweller to place the piece on plain white paper, and sample the paper.
- Apply colour gains and exposure curves to the whole frame, never locally on the metal, and store the values so every change can be explained.
- NAFNet on fal costs about $0.27 for a full 12 MP photo. Crop to the piece first, or self-host since it is MIT.
- Focus stacking and exposure fusion on polished metal can ghost, because reflections move when the hand moves. Treat both as later features for users with a stand.
- For skin (influencer shots), leave skin tone to the generated scene. Correct the jewellery only from the white reference.

### Gaps
- No study was found on white balance, deblurring or focus stacking for jewellery specifically.
- No blur or clipping cut-off is sourced. Set these from your own rejected photos.

## 4. Relighting and compositing while keeping the customer's pixels

### Takeaway
The right method has a published form: take only the *blurred* lightness from a relit image and add it to the customer's own lightness, so all fine detail stays theirs. Most ready-made relighting models are non-commercial or redraw the object.

### Cited Findings

**Detail transfer and frequency separation**
- **Hi-Light (2026)** is the most direct source. Copying the input's fine detail onto the relit image causes ghosting when edges do not line up. So it does the reverse: `L' = L_input + β · blur(L_relit)` in CIELAB [V] — [arXiv 2601.23167](https://arxiv.org/html/2601.23167v1)
  - SSIM 0.943 against 0.604 for the next-best method. SSIM falls from 0.974 at β = 0.1 to 0.833 at β = 0.9
  - It is a video method, and it takes the relit image's **colour** channels
- **DreamLight (2025)** uses wavelets to join the input's high frequencies to the relit low frequencies. On small face regions PSNR rose from 19.31 to 25.53; ControlNet reached only 19.69 [V] — [arXiv 2506.14549](https://arxiv.org/html/2506.14549). No released code was found for the fixer
- The same idea is a known community product-photo recipe: IC-Light plus frequency separation in ComfyUI. This is practice, not a study [S] — [workflow](https://civarchive.com/articles/5393/product-photography-relight-v3-with-internal-frequency-separation-for-preserving-details)

**Relighting models and licences**

| Model | Licence | Notes |
|---|---|---|
| IC-Light V1 (SD1.5) | Code Apache-2.0 — [GitHub](https://github.com/lllyasviel/IC-Light); weights CreativeML OpenRAIL-M — [HF](https://huggingface.co/lllyasviel/ic-light) | Usable commercially subject to OpenRAIL-M's use limits (our reading). Its bundled RMBG 1.4 is non-commercial; the author suggests BiRefNet instead |
| IC-Light V2 (FLUX) | Author: "the license will be non-commercial only" [V] — [discussion](https://github.com/lllyasviel/IC-Light/discussions/98) | fal hosts it at $0.10/MP [V] — [fal](https://fal.ai/models/fal-ai/iclight-v2/llms.txt), about $1.26 at 4K. Commercial rights through fal [U] |
| LBM relighting | CC BY-NC 4.0, **non-commercial** [V] — [HF](https://huggingface.co/jasperai/LBM_relighting) | Do not use |
| DiffusionRenderer (Cosmos) | Code Apache-2.0; weights NVIDIA Open Model License [V] — [GitHub](https://github.com/nv-tlabs/cosmos-transfer1-diffusion-renderer) | 16GB VRAM minimum, 48GB advised. Read the weight licence before commercial use |
| Qwen-Image-Edit-2511 + relight LoRAs | Apache-2.0 for the base, the 2509 Relight LoRA and the 2511 Studio-DeLight LoRA [V] — [base](https://huggingface.co/Qwen/Qwen-Image-Edit-2511), [Relight](https://huggingface.co/dx8152/Qwen-Image-Edit-2509-Relight), [DeLight](https://huggingface.co/mario-d-robot/QIE-2511-Studio-DeLight) | **Cleanest licence.** fal: base $0.03/MP — [fal](https://fal.ai/models/fal-ai/qwen-image-edit-2511/llms.txt); lighting-restoration LoRA $0.035/MP — [fal](https://fal.ai/models/fal-ai/qwen-image-edit-plus-lora-gallery/lighting-restoration/llms.txt). "Keeps texture" is only the author's claim |
| Jewelry Relighting (Yale / TATA) | Code licence not stated [U] — [project](https://junzhoupro.github.io/jewelryrelighting) | The only jewellery-specific relighter found. Trained on 175 3D models, Canny ControlNet for contours, **no numbers reported** |

**Shadows, reflections, harmonising**
- libcom bundles harmonisation, shadow and reflection models; toolbox is Apache-2.0 [V] — [GitHub](https://github.com/bcmi/libcom). It includes LBM, which is non-commercial, so check each model
- Shadow: GPSDiffusion repo is MIT [V] — [GitHub](https://github.com/bcmi/GPSDiffusion-Object-Shadow-Generation)
- Reflection: RGDiffusion (Apr 2026) — [paper](https://arxiv.org/abs/2604.02168); weights tagged Apache-2.0 [V] — [HF](https://huggingface.co/2zz-n/RGDiffusion). The authors say reflections are far less studied than shadows
- Colour harmonising: PCT-Net repo is MPL-2.0 [V] — [GitHub](https://github.com/rakutentech/PCT-Net-Image-Harmonization)
- SpotLight relights an object from a drawn shadow and reports that IC-Light can change object colour, which it avoids — [arXiv 2411.18665](https://arxiv.org/html/2411.18665v2)

**When the piece must be redrawn (on a model, or at a new angle)**
- FlowFixer restores lost detail from the reference photo. It introduces a **keypoint-matching score**, because CLIP and DINO miss fine changes. K_Gain 74.8–79.2% across three editors, including Qwen-Image-Edit and Nano Banana — [arXiv 2602.21402](https://arxiv.org/html/2602.21402v2). No code release was found
- A December 2026 paper corrects only the product region after generation, guided by a reference, using a FLUX.1-dev LoRA — [arXiv 2612.10368](https://arxiv.org/abs/2612.10368)

### Inferences
- **Recommended recipe for jewellery:** convert to LAB; `L' = L_photo + β · (blur(L_relit) − blur(L_photo))`; **keep the photo's own A and B channels**. This departs from Hi-Light in two ways. Subtracting the photo's own blur stops overall brightening. Keeping A/B stops metal and stone colour from moving. Start with β = 0.3 and a wide blur, and cap the change in L.
- This recipe costs almost nothing beyond the relit guide image, which can be small (about 1 MP, so roughly $0.03 with Qwen).
- Blurred light cannot create crisp new sparkle or new reflections. If the customer wants different reflections on polished metal, that is redrawing and must be labelled as AI-made.
- Adjust the **background to suit the jewellery**, not the other way round. Harmonisers normally recolour the foreground, which would change the gold.
- Make a simple contact shadow and a faint mirrored reflection in OpenCV first. It is free, repeatable and never touches the piece.

### Gaps
- No peer-reviewed test of frequency-separated relighting on metal or gemstones was found.
- FLUX.1-dev-based tools need their own commercial licence check; not done here.

## 5. Does restoring before or after background removal or generation work better?

### Takeaway
There is no direct evidence for product photos. Nearby evidence says restore-then-segment can help or do nothing, and that denoising belongs before super-resolution.

### Cited Findings
- **Little or no gain:** with SAM on degraded images, restoring first moved average IoU from 0.8207 to 0.8162 (AirNet) or 0.8231 (URIE). A segmenter trained for degraded input reached 0.8616 — [RobustSAM, arXiv 2406.09627](https://arxiv.org/html/2406.09627v1)
- **Large gain on synthetic damage, small gain on real photos:** restore-then-segment raised mIoU by 8 to 22 points on synthetically degraded ADE20K. On real low-quality photos it was only −1.7 to +2.8 — [RASS, arXiv 2602.14042](https://arxiv.org/html/2602.14042)
- **Order within restoration matters:** denoise → super-resolve → demosaic beat other orders consistently in step-by-step pipelines — [arXiv 1905.02538](https://arxiv.org/abs/1905.02538)
- **Edit first, upscale last:** fal reports that Google recommends mask edits at 2K or below, with upscaling afterwards [S] — [fal guide](https://fal.ai/learn/tools/how-to-use-nano-banana-3)
- **Input quality and identity:** a 2026 benchmark on people found editors differ little under mild input damage, while severe damage widens the gaps. Repeated editing also drifts: Nano Banana 2 identity similarity fell from about 0.65 to 0.5 after four edits — [arXiv 2609.04151](https://arxiv.org/html/2609.04151)

### Inferences
- Run light, classical correction first, then cut out. Make the mask on the corrected copy but **apply it to the untouched full-size original**, so a poor restoration can never damage the piece.
- Keep AI deblurring or generative restoration out of the default path. It can alter prongs and small stones before anyone has a reference to compare with.
- Use one generation call per picture. Do not chain edits.
- Upscale last, but only the parts that lack real pixels.

### Gaps
- **No study was found** comparing the order of restoration, matting, generation and upscaling for product or jewellery photos. A small in-house A/B test is the only way to settle it.

## 6. Native 4K generation versus 2K plus upscaling

### Takeaway
2K plus SeedVR costs $0.063 with Nano Banana 3, against $0.113 for its 4K setting. That 4K setting is itself reported to be an upscale. Seedream makes 4K for $0.035–0.04 flat, which is cheaper than either, but its jewellery fidelity is untested.

### Cited Findings

| Route | Price per image |
|---|---|
| Nano Banana 3 or 2.1 at 2K + SeedVR to 4K | $0.0504 + $0.0126 = **$0.063** — [Google pricing](https://aistudio.google.com/docs/pricing), [fal](https://fal.ai/models/fal-ai/seedvr/upscale/image/llms.txt) |
| Same with Google batch pricing for the drawing | $0.0252 + $0.0126 = **$0.038** — [Google pricing](https://aistudio.google.com/docs/pricing) |
| Nano Banana 3 or 2.1 at 4K | $0.113; batch $0.0567 — [Google pricing](https://aistudio.google.com/docs/pricing) |
| Gemini 3.1 Flash Image (Nano Banana 2) | 2K $0.101; 4K $0.151 — [Google pricing](https://aistudio.google.com/docs/pricing) |
| Gemini 3 Pro Image (Nano Banana Pro) | 2K $0.134; 4K $0.24 — [Google pricing](https://aistudio.google.com/docs/pricing) |
| Seedream 5.0 Lite edit, up to 4096×4096 | **$0.035 flat** — [fal](https://fal.ai/models/fal-ai/bytedance/seedream/v5/lite/edit/llms.txt) |
| Seedream 4.5 edit, up to 4096×4096 | $0.04 flat — [fal](https://fal.ai/models/fal-ai/bytedance/seedream/v4.5/edit/llms.txt) |
| Seedream 5.0 Pro edit | $0.135 up to 2048×2048 [S]; 4K support unclear [U] — [fal article](https://fal.ai/learn/devs/seedream-5-0-pro-vs-gpt-image-2) |

- fal reports, citing Google's prompting guide, that for Nano Banana 3 "1K and 2K are the native generation sizes and 4K and 8K come from upscaling" [S; Google's guide itself was not opened] — [fal guide](https://fal.ai/learn/tools/how-to-use-nano-banana-3)
- Sizes at 3:4: Nano Banana 3 gives 1752×2336 (2K) and 3504×4672 (4K). Nano Banana 2.1 gives 1792×2400 (2K) and 3584×4800 (4K) [V] — [Google docs](https://aistudio.google.com/docs/image-generation). Google's own pages disagree on Nano Banana 2.1 at 4K: the image guide lists 2,520 tokens, while the [pricing page](https://aistudio.google.com/docs/pricing) says 3,780 tokens and $0.113. The pricing page is used here
- Generating at 1K and then upscaling with 4KAgent beat SANA's native 4K on a preference score. This is a no-reference taste score, not a fidelity test, reported by the upscaler's own authors — [arXiv 2507.07105](https://arxiv.org/html/2507.07105)
- Native 4K models are held back by strong VAE compression, which loses fine detail [S] — [AAAI-26 paper](https://ojs.aaai.org/index.php/AAAI/article/view/38211/42173)
- Nano Banana 3 now has **hard mask editing**, which restricts edits to the white area of a mask "while keeping unmasked black pixels preserved" (v1beta only). It also outputs true transparency — [Google docs](https://aistudio.google.com/docs/image-generation)
- Every Google image carries a SynthID watermark — [Google docs](https://aistudio.google.com/docs/image-generation)

### Inferences
- Do not pay for Google's 4K setting. If it is an upscale, a 2K draw plus SeedVR does the same job for 44% less.
- Test Seedream 5.0 Lite at 4K for **backdrops**, where fidelity to the piece does not matter. It is one call at $0.035.
- Even with hard masks, paste the original piece back afterwards. Google's "preserved" is not documented as pixel-identical.

### Gaps
- No independent test was found of native 4K against 2K plus upscaling on product fidelity.

## 7. Recommended step order and cost

### Takeaway
Keep two layers: the **piece** (the customer's own full-size pixels) and the **scene** (AI-made, freely upscaled). Join them at 4K. Redraw the piece only when the shot demands it, and label those images.

### Cited Findings
- The building blocks and prices are cited in sections 1–6. No source tests this full pipeline.

### Inferences

**Route A: catalogue and styled product shots (default)**

| # | Step | Tool | Cost |
|---|---|---|---|
| 1 | Check the upload: blur, blown highlights, piece size in pixels. Ask for a re-shoot if it fails | OpenCV | $0 |
| 2 | Save the untouched original as the master | storage | about $0 |
| 3 | Light denoise, white balance from white paper, exposure curve | OpenCV | $0 |
| 4 | Cut out on the corrected copy; apply the mask to the full-size piece | see the segmentation notes | separate |
| 5 | Draw the **scene only** at 2K, leaving space for the piece | Nano Banana 3 | $0.050 |
| 6 | Upscale the **scene** to 4K | SeedVR2 on fal, png output | $0.013 |
| 7 | Place the real piece at 4K. Lanczos if M ≤ 2; Topaz Precision if larger | OpenCV / Topaz | $0 or $0.08 |
| 8 | Low-frequency relight on lightness only | Qwen relight guide at about 1 MP + OpenCV | about $0.03–0.035, optional |
| 9 | Contact shadow and reflection beneath the piece; fit the background to the piece | OpenCV | $0 |
| 10 | Check against the master, then export | keypoints, colour difference, stone count | see the checking notes |

Total: **about $0.063**, or about $0.10 with the relight guide, or about $0.18 with Topaz as well. Segmentation, checking, retries and storage are extra.

**Route B: on a model, or at a new angle (the piece must be redrawn)**
1. Steps 1–4 as above.
2. Draw at 2K with the clean cut-out as reference ($0.050).
3. **Check at 2K first.** It is pointless to upscale a wrong piece.
4. Upscale with SeedVR ($0.013), then restore the 2K image's low-frequency colour.
5. **Check again at 4K**: shrink to 2K and compare, then match keypoints with the master.
6. If it fails, retry once, then offer Route A instead. Label the result as an AI illustration.

**Changes to the current plan**
- Keep: SeedVR on fal (price confirmed), 2K drawing, and re-checking after the upscale.
- Change: do not draw the jewellery at 2K when the real pixels can be pasted in.
- Add: a check *before* the upscale as well as after it.
- Add: the magnification rule, so "4K" is never claimed for a tiny blurry crop.
- Avoid: SUPIR, HYPIR, LBM relighting, IC-Light V2 and Afifi's white-balance code (non-commercial terms).
- Avoid on the piece: Clarity, Topaz Wonder/Bloom, Nano Banana upsample and Real-ESRGAN.

### Gaps
Cheap tests to run before committing (about 30 real pieces: gold, silver, kundan, polki, pearls, small-diamond pavé):
1. SeedVR at `noise_scale` 0 and 0.1, against Topaz Precision, Bria Exact, Recraft Crisp and Lanczos. Count changed stones and prongs. List cost is about $0.20 per piece for one pass of all six.
2. Route A against the current "draw at 2K, then upscale" plan, judged by jewellers without telling them which is which.
3. β values of 0.2, 0.3 and 0.5 for the relight step.
4. Confirm the billed megapixels on one real fal SeedVR call.
