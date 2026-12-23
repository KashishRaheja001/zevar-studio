# Zevar Studio: handover (23 December 2026)

Read this first. It says where the code is, how to run it, what was changed, and what is still not done.

## 1. Where the code is

- Branch `fix/image-pipeline` on the fork: <https://github.com/sachin-3110/zevar-studio/tree/fix/image-pipeline>
- The original repository (KashishRaheja001/zevar-studio) was **not** changed: this account cannot write to it.
- **Pull request to the original:** <https://github.com/KashishRaheja001/zevar-studio/pull/2> (open; only Kashish can merge it).
- Its Vercel check says "Authorization required to deploy": Kashish has to approve deploying a fork. It is not a code failure.
- Merging may deploy the live site automatically. Read section 7 first.

## 2. Run it on your computer

Needs Python 3.10 or newer and Node.js. Run these in PowerShell, one after another.

```powershell
git clone https://github.com/sachin-3110/zevar-studio.git
```

```powershell
cd zevar-studio
```

```powershell
git switch fix/image-pipeline
```

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -e "apps/api[dev]"
```

```powershell
npm --prefix apps/web install
```

```powershell
.\run.ps1 -WithWeb
```

Then open <http://localhost:3000>. API pages: <http://127.0.0.1:8000/api/docs>.
Without a key it runs in preview mode: nothing is sent anywhere and nothing costs money.

On the computer where this was built, the folder already exists and `.venv` is installed, so only the last command is needed.

The free "exact piece" cut-out needs a model file (about 170 MB, downloaded once):

```powershell
.\.venv\Scripts\python.exe scripts/get_cutout_model.py
```

### Check that nothing is broken

```powershell
.\.venv\Scripts\python.exe -m pytest apps/api/tests -p no:logfire -q
```

```powershell
npm --prefix apps/web run typecheck
```

```powershell
npm --prefix apps/web run build
```

## 3. Switch on real AI pictures

1. At <https://aistudio.google.com> create an API key, turn on billing and add about $5. A free key cannot make
   pictures. Prepaid money is not refunded.
2. Save the key. It stays in `.env` on your computer and is never committed. Never paste it into a chat.

```powershell
.\.venv\Scripts\python.exe scripts/add_key.py
```

3. Check the key and the model names (free):

```powershell
.\.venv\Scripts\python.exe scripts/check_provider.py
```

4. Make one test picture (paid, a few cents):

```powershell
.\.venv\Scripts\python.exe scripts/check_provider.py --render
```

5. Try your own two photos of one piece:

```powershell
.\.venv\Scripts\python.exe scripts/try_provider.py photo1.jpg --extra photo2.jpg --type ring --style white --providers gemini
```

To compare models, first see the price without spending anything:

```powershell
.\.venv\Scripts\python.exe scripts/compare_models.py samples --dry-run
```

fal.ai is optional (`scripts/add_key.py fal`). Once its key is set, customer photos also go to fal.ai when Google fails.

### What a picture costs (list prices, not yet measured by us)

| Job | What happens | Google cost |
|---|---|---|
| Standard (1 credit) | one 2K render, one retry if the check fails | about $0.05 to $0.10 |
| Premium (2 credits) | two 4K renders, one retry round if both fail | about $0.23 to $0.45 |

The match check adds a small amount. Set your credit price above these.

## 4. What was done

**Safety and accounts:** closed data exposure and account-takeover holes, fixed credit loss on failed jobs, added
database indexes.

**Picture pipeline:** AI draws first, a strict check compares it with the photo, and if it does not match the customer
gets an exact cut-out of their own piece or their credit back. New recipes for four looks. "Exact piece" option.
One photo can make a set of four.

**Quality:** premium is now drawn and delivered in 4K (4096 px), standard in 2K. Default model is
`gemini-nano-banana-3` (Google's docs say the old `gemini-2.5-flash-image` shuts down on 15 March 2027).

**Prompts:** colours are copied from the photo instead of being named in words; rings, earrings and other small pieces
are framed close on models.

**Tools:** `add_key.py`, `check_provider.py`, `try_provider.py`, `compare_models.py`.

## Later work: phone-photo detail and real backgrounds

Committed and pushed (`3133319`). All 284 tests and the web type check pass on it.

- Large phone photos keep their detail: up to 4096 px is kept, and photos up to 65 megapixels and 30 MB are accepted.
- Gold and silver are no longer warmed, cooled or over-saturated.
- Your own background photos are used when you put them in `assets/backgrounds/<look>/*.jpg`.
- Free cut-outs are built at the delivery size (2048 or 4096 px).

The branch `wip/unfinished-work` is an older, half-finished copy. Ignore it.

## 5. Test results

Open [docs/test-results/index.html](docs/test-results/index.html) in a browser (download the file first if you are on
GitHub). It shows each input photo, the exact prompt, the result and my verdict.

| Model | Pictures | Very close | One change | Failed |
|---|---|---|---|---|
| Gemini app (Nano Banana 3), free | 8 | 7 | 1 | 0 |
| FLUX.2 klein 4B (free demo) | 3 | 1 | 0 | 2 |

These are judged by eye, are not 4K, and were made before the changes under "Later work".

## 6. Not done or not checked

- **Cut-outs can damage white stones.** Without the model file, the simple method destroys the white stones on
  `samples/ring_13`. Run `scripts/get_cutout_model.py`, then check your white-stone pieces before offering cut-outs.
  The real model has not been tried either.
- Large-photo upload has not been tried in a browser.
- No background photos exist yet. The other chat estimated about $15 to generate a set.
- White balance can still shift gold that fills the whole frame.
- **No paid Google or fal.ai call has ever been made.** The model names, 4K, and the match check inside the app are
  unproven until you add a key.
- The cut-out model file is not installed on the build computer, so cut-outs were not tried with the real model.
- Nothing was tested on photos taken in your shop. Try 5 to 10 of your own first.
- Cloud image storage (R2) is not ready: the app gives the browser private addresses. It needs signed links.
- Premium in free cut-out mode costs 2 credits but only makes a bigger copy.
- Database upgrades were tried on SQLite only, not Postgres.
- Payments (UPI, Razorpay) were not tested.
- Not built yet: separate job worker, ready-made male and female models, brand kit, video.

## 7. Before real customers use it

- In `.env`: `ENV=prod`, a long random `JWT_SECRET`, your `PUBLIC_URL`, your `ADMIN_EMAILS`.
- Register your admin email on the site immediately: whoever registers it first becomes admin.
- A 4K cut-out takes about 12 seconds and 0.8 GB of memory. With 3 workers, give the server at least 2.5 GB.
- If you already have a `.env`, set `MAX_UPLOAD_MB=30` in it.
- On Postgres: set `DATABASE_URL`, then in `apps/api` run `alembic upgrade head`.
- Back up the `data/` folder every day.
- If you are not behind Cloudflare, make your proxy remove the `cf-connecting-ip` header.
- Tell customers their photos are sent to Google (and fal.ai if its key is set).

## 8. Plans and further reading

- [Picture and video engine: design and build order](docs/superpowers/specs/2026-12-23-picture-and-video-engine-design.md)
  (waiting for your approval)
- [Research: phone photo to 4K studio picture](docs/research/IMAGE-PIPELINE.md)
- [Image quality notes](docs/IMAGE-QUALITY.md), [Hosting](docs/HOSTING.md), [Architecture](docs/ARCHITECTURE.md)

Suggested next steps: add the key, run 10 of your own photos, pick the model, then build phase 1 of the design.
