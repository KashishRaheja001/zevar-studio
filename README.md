# Zevar Studio (gehnaclone)

A jewellery photoshoot SaaS: a jeweller uploads a phone photo of a piece, picks a look, and gets a catalogue-grade
photograph back. This repo is the **website version** (FastAPI backend + static website). The API is the same one a
future web app / mobile app will use.

> Brand name, copy, prices and visual design are original. Change the brand with `BRAND_NAME` in `.env`.

## Run it

Going public for free? Read `docs/LAUNCH-FREE.md` and use `scripts/go_public.ps1`.

```powershell
cd gehnaclone
.\run.ps1            # creates .env, serves http://127.0.0.1:8000
```

Needs Python 3.10+ and `pip install -r requirements.txt`. Open <http://127.0.0.1:8000>, create an account (3 free credits),
and make a photo. Packs are granted free in dev mode (no payment gateway needed).

**Demo mode:** with no API key the app uses the `mock` provider, which only crops and colour-grades your photo so the
whole flow works offline. It is *not* generative AI. See "Turn on the real image model" below.

## Look and feel

Royal wine, antique gold and ivory, with Marcellus (classical serif) for headings and Jost (modern sans) for text. The
signature element is the jharokha **arch** used to frame photos. Design tokens live at the top of `web/css/site.css`.

Three modern light looks are included (**Pearl**, **Blush**, **Emerald**) in `web/css/themes.css`; switch with the Look
button on the landing page or `?theme=pearl`. See `docs/LAUNCH-FREE.md` for how to lock one for customers.

The photos on the site are **real stock photography** (Pexels, free for commercial use) that illustrate each look. They are
not outputs of this app. Photographers and sources are in `docs/IMAGE-CREDITS.md`; originals are in `assets-src/` and
`python scripts/prepare_images.py` rebuilds the web versions in `web/img/`. Replace them with your own real results
(Admin > Photos > Feature) once the image model is connected.

## What is in the box

| Area | Where | Notes |
|---|---|---|
| Landing site | `web/index.html`, `css/landing.css`, `js/landing.js` | hero before/after arch slider, looks, fidelity promise, pricing, FAQ |
| Studio app | `web/studio.html`, `js/studio.js` | 4 step flow, uploads, live job polling, before/after viewer, download, history, credits |
| Admin | `web/admin.html`, `js/admin.js` | stats, users, credits, photo log, **prompt editor with versions**, refund tickets |
| API | `app/routers/*` | auth, uploads, jobs, credits/Razorpay, public config, admin |
| Image pipeline | `app/pipeline/*` | preprocess, providers, QA gate, postprocess |
| Prompt library | `app/prompts.py`, `app/catalog.py` | layered prompts, per piece x look x size |
| Data | SQLite in `data/` | users, ledger, jobs, orders, prompt overrides |

## The image "model": how quality is produced

There is no custom-trained model. Quality comes from a strong reference-conditioned image model plus a pipeline that
protects the real design. Each job runs:

1. **Preprocess** (`pipeline/preprocess.py`): fix phone rotation, cap size, reject tiny files, measure sharpness, and
   **measure the real colours** of the piece ("antique gold, ruby red, emerald green").
2. **Prompt** (`prompts.py`): role + *absolute fidelity rules* (same stones, metal, links, no redesign, drop the shop
   background) + the measured colours + piece-specific notes + the look + camera + framing + negatives.
3. **Render** (`pipeline/providers/`): Gemini or fal Flux Kontext, with retry/backoff and provider fallback.
   Premium renders two candidates in parallel.
4. **QA gate** (`pipeline/qa.py`): a vision model compares your photo with the result and scores design match 0-10.
   Below `QA_MIN_SCORE` it retries once with the reported issues added to the prompt. Below 5 the job fails and the
   credit is refunded automatically.
5. **Postprocess** (`pipeline/postprocess.py`): exact aspect crop, target size (2048 px Standard, 3072 px Premium),
   light sharpening, WebP + 95% JPEG + thumbnail.

## Free option: the cut-out renderer

`PROVIDER=cutout` keeps the customer's own pixels and builds a clean scene around them (marketplace white, studio, macro,
flat lay, shop display). No AI, no API cost. One-time setup: `python scripts/get_cutout_model.py`. Looks that need a person
are switched off unless you also set `PROVIDER_FALLBACK=gemini`. Details and limits: `docs/LAUNCH-FREE.md`.

## Turn on the real image model

```env
PROVIDER=gemini
GEMINI_API_KEY=...            # also enables the QA gate
# or: PROVIDER=fal  FAL_KEY=...   (Flux Kontext)
PROVIDER_FALLBACK=fal         # optional second provider
```

Model names change often, so they are settings (`GEMINI_IMAGE_MODEL`, `FAL_MODEL`). Check each provider's docs for the
current image-edit model and its price before you set them.

**Switch-on checklist** (about five minutes):

1. Create a key in Google AI Studio and put it in `.env` as `GEMINI_API_KEY` (enable billing; image models need it).
   Never paste keys into chat, code or git. `.env` is git-ignored.
2. `python scripts/check_provider.py` validates the key and **lists the image-capable models your key can use**, marking
   the one in `GEMINI_IMAGE_MODEL`. If the name is wrong, copy one from the list into `.env`.
3. `python scripts/check_provider.py --render` makes one small test render (one paid call).
4. Start the app, open **Admin > Overview**: it shows the active chain, last errors per provider, and a **Run a test
   render** button. A red warning there tells you if you are still in demo mode or the match check is off.
5. Run `scripts/try_provider.py` on 20-30 of your real photos and compare providers before opening to customers.

Notes from the provider docs: Gemini image models are asked for `TEXT`+`IMAGE` output and the aspect ratio is sent both in
`imageConfig` and in the prompt, because some models ignore the API setting (the app logs and flags any crop it has to
make). `GEMINI_IMAGE_SIZE=2K` (or `1K`/`4K`) asks for a larger render on models that support it.

**Choose the provider with data, not opinion.** Run your own jewellery photos through each one:

```powershell
python scripts/try_provider.py photo.jpg --type necklace --style bridal --providers gemini,fal --show-prompt
```

It prints time, QA score and issues, and saves outputs in `out/`. Do this on 20-30 real photos (include hard ones:
polki/kundan, heavy filigree, thin chains) before you commit.

### Improving fidelity and cost

* Tune scenes in **Admin > Prompts** (versioned, no deploy). The fidelity rules stay fixed in code on purpose.
* Add a style *reference image* (a studio shot you like) as a second input image in the provider call for more
  consistent looks.
* Cheaper tier: render a small draft first, then the high-res final only when the user picks it.
* At volume, self-host an open-weights image editor on rented GPUs. Check the model licence for commercial use.
* Add a real upscaler step in `postprocess.py` for the Premium tier.

## Credits and payments

* 1 credit = 1 Standard photo, 2 = Premium. Balances change only through `app/credits.py` and are mirrored in a ledger.
* Spending is atomic (`UPDATE ... WHERE credits >= ?`), failed jobs refund exactly once.
* Razorpay: set `RAZORPAY_KEY_ID/SECRET` (+ `RAZORPAY_WEBHOOK_SECRET`, webhook URL `/api/credits/webhook`). Signatures are
  verified server-side. Without keys and with `ENV=dev`, packs are granted for free so you can test.

## Test dataset (customer-style jewellery photos)

To measure the pipeline on photos that look like real jeweller uploads (phone, counter, flash, dim light, WhatsApp
compression), use the tools in `scripts/dataset/`. Everything lands in `dataset/` (git-ignored).

```powershell
# 1. real source photos (pick one or combine)
python scripts/dataset/fetch_sources.py --from-folder C:\path\to\real\customer\photos   # best: real uploads
$env:PEXELS_API_KEY="..."; python scripts/dataset/fetch_sources.py --target 300         # free key: pexels.com/api
# (Wikimedia Commons needs COMMONS_CONTACT set to your own contact, per their robot policy)

# 2. simulate customer-style variants (flash, dim, whatsapp, clutter): ~4 per source
python scripts/dataset/make_customer_like.py --variants 4

# 3. run the real pipeline over the set and get pass rate, match score, time
python scripts/dataset/evaluate.py --limit 30 --style bridal --yes
```

For an internal-only set of Indian marketplace jewellery photos without any key, use the public Hugging Face dataset
(`python scripts/dataset/fetch_hf.py --target 300`), then `python scripts/dataset/clean.py` to drop size charts, text cards
(list their ids in `dataset/exclude.txt`) and near-duplicates. Those photos belong to the sellers: keep them private.

300 source photos x 4 variants is about 1,200 images. The variants are **simulations**: they approximate real uploads but do
not replace them, so also test with real photos from your first jewellers, and never use the simulated ones in marketing.
Only photos with clear licences are collected, and the author and licence of each source are saved in `dataset/manifest.csv`.

## Tests

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD=1; python -m pytest tests -q
```

19 tests cover auth, credits, the full generation flow, refunds, isolation between users, admin guards, prompt
overrides, preprocessing and the QA sanity checks (all with the mock provider).

## From website to web app

The frontend is dependency-free static HTML/CSS/ES modules, and everything goes through `/api`, so you can:

* ship it as a **PWA** now (`manifest.webmanifest` is in place; add a service worker for offline shell),
* port the studio to React/Next.js later without touching the backend,
* wrap it with Capacitor for the Play Store/App Store.

## Before you go live (not done yet)

* **Storage:** files are on local disk and served from `/media` with unguessable names. Move to S3/R2 with signed URLs
  (`app/jobs.py::_media_url` and the upload route are the two places to change).
* **Queue:** jobs run in an in-process thread pool and resume after restart. For more than one server, move to Redis
  (BullMQ/Celery/RQ) and run workers separately.
* **Database:** SQLite is fine for a pilot. Move to Postgres (e.g. Supabase) before real traffic.
* **Auth extras:** password reset and email verification are not implemented; add an email provider.
* **Legal:** write Terms, Privacy and a refund policy; decide ownership/licence wording for generated images and
  review the landing page claims (especially the match guarantee, which needs `GEMINI_API_KEY` for the QA gate).
* **Safety:** moderate uploads, add rate limits at the proxy, set `ENV=prod`, a real `JWT_SECRET` and HTTPS.
* **Photo deletion:** add account/photo deletion endpoints before storing customer images in production.
