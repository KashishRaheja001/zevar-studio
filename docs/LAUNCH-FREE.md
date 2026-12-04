# Launch for Rs 0, then pay for the AI with your customers' money

Checked on 2026-12-04 against the pages linked below. Free tiers change often: re-check before you rely on one.

## 1. Free image APIs: what is real

| Option | Free? | Good for | Verdict |
|---|---|---|---|
| **Gemini API** image models | No free quota on the API for image output (free keys report `limit: 0`; [forum](https://discuss.ai.google.dev/t/free-tier-api-image-generation/177423), [limits](https://ai.google.dev/gemini-api/docs/rate-limits)). Confirm on the [pricing page](https://ai.google.dev/gemini-api/docs/pricing) | Best fidelity for our pipeline | **Your first paid key**, with a spending cap, once customers have paid |
| **Gemini app / AI Studio** (website, not API) | Limited free generations per day, changes often | Making the first customers' photos by hand | OK for 20-50 orders. Read Google's terms for commercial use first |
| **Hugging Face Inference Providers** | Free users get about $0.10/month ([pricing](https://huggingface.co/docs/inference-providers/pricing)) | Trying a model a few times | Too small to run a business on |
| **Cloudflare Workers AI** | 10,000 Neurons/day free ([pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)) | Text-to-image (flux-1-schnell) | Cannot keep a customer's exact design, so not for this |
| **Your own PC (RTX 3050, 4 GB)** | Free | Cut-out and background tools (CPU/GPU light) | Too small for Qwen-Image-Edit / Flux Kontext (they need far more VRAM) |
| Clipdrop, Magic Hour and similar | Small free credits reported by third-party pages | Testing | Verify on their own sites; not a base for a product |

**The free route that actually works for jewellery (built): the cut-out renderer.** It cuts the piece out of the
customer's photo, puts it on a clean scene (marketplace white, studio, macro, flat lay, shop display) with a soft shadow,
and sizes it for catalogue, square, wide or story. The pixels are the customer's real jewellery, so the design is
exactly right and each image costs Rs 0 on your CPU (about 2-4 seconds).

Measured with the model on 40 marketplace photos (white look): all 40 cut out, about 2.5 seconds each on this laptop CPU. It
removed busts and a real ear from around the piece where the basic fallback failed. Contact sheet: `out/cutout/sheet.jpg`.

Honest limits:

* It needs a one-time model download (about 170 MB): `python scripts/get_cutout_model.py`. Until then it is switched off.
* Works best when the piece is photographed alone on a plain or light background (flat, hanging, on a mirror or fabric).
* A piece worn on a **bust, hand or model** gets the whole bust cut out with it. Those photos are better served by the AI
  looks later. The app refuses obviously confused cuts and returns the credit instead of delivering a bad image.
* Looks with a person (Indian bridal, modern wear, close-up) cannot be made by cut-out. They show as "Needs the AI
  renderer" in the studio until you add `PROVIDER_FALLBACK=gemini`.
* Without the model, a basic fallback (`CUTOUT_ALLOW_FALLBACK=1`) works on coloured pieces on plain backgrounds but
  misses white metal on white. It is off by default for that reason.

To use it: set `PROVIDER=cutout` in `.env`.

## 2. Free hosting: what to use

| Where | Rs 0? | Keeps data? | Use it for |
|---|---|---|---|
| **This PC + Cloudflare quick tunnel** | Yes, no card, no account | Yes (disk) | Pilot with your first 5-10 jewellers. Site is up only while the PC and the window are on; address changes each run |
| **Oracle Cloud Always Free VM** | Yes, but signup needs a credit/debit card (a temporary hold, not a charge) and a phone number ([FAQ](https://www.oracle.com/in/cloud/free/faq/)) | Yes (disk) | A permanent, always-on server when you are ready |
| Cloudflare Pages | Yes | n/a | The static website later (Phase 2 in `HOSTING.md`) |
| Render free web service | Yes | **No**: the disk is wiped on every restart and it sleeps after 15 min ([docs](https://render.com/docs/free)) | Do not use: you would lose users and credits |
| Hugging Face Docker Spaces | Unclear in 2026 (reports of quota errors) | No | Skip |

## 3. Go live today: step by step

**You provide:** the email you will use as admin. Your UPI id, WhatsApp number, prices, look and text are all typed into
**Admin > Settings** and **Admin > Pricing** after you sign in, so nothing needs to be passed on the command line. (The
`-UpiId` / `-Whatsapp` flags below are optional starting values.) No card, no API key, no domain.

1. The tunnel tool is already installed on this PC (`winget install Cloudflare.cloudflared` if it ever goes missing).
2. Open PowerShell in the project folder and run (replace the values):
   ```powershell
   cd "C:\Users\kashish\claude ka folder\gehnaclone"
   .\scripts\go_public.ps1 -AdminEmail you@yourmail.com -UpiId yourname@bank -Whatsapp 919876543210 -Payee "Your name"
   ```
   The script always uses the free cut-out renderer (`PROVIDER=cutout`), a fresh `data-live` folder, `ENV=prod` and 0 free credits.
3. It prints `PUBLIC ADDRESS: https://something.trycloudflare.com`. Open it on your phone to check.
4. On that site, **sign up with your admin email first**, then open `/admin.html`.
5. Send the address to jewellers on WhatsApp.
6. When a customer taps "Buy credits" they see your UPI id, the amount and a WhatsApp button. After you see the money,
   open **Admin > Orders**: their request is listed as "awaiting payment". Press **Approve** and the credits are added
   (once only). Nothing is charged or granted automatically. For a fixed address on your own domain see
   `docs/DEPLOY-CLOUDFLARE.md`; the list of API routes is in `docs/API.md`.
7. First real money in: set up the AI renderer (Gemini or fal) after testing models, see section 1.

Stop everything with Ctrl+C in that window.

**Before you share the address:** the script uses a fresh `data-live` folder, so none of the demo accounts exist on the
public site. Do not run the public site from the `data` folder.

## 4. Pick a look

Four looks are built in: **Royal** (wine and gold), **Pearl** (modern, cool white), **Blush** (rose gold, cream),
**Emerald** (mint white and champagne gold). On the landing page use the **Look** button (bottom left). Share a direct
link with `?theme=pearl`. To lock one look for customers, set the default in `web/js/theme-boot.js` (`var pick = "pearl"`)
and remove the `initThemePicker()` call in `web/js/landing.js`. Colours live in `web/css/themes.css`: one block per look,
so a new look is about 35 lines.
