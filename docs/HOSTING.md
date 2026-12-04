# Launching on free hosting (Cloudflare first)

Free tiers change. Numbers below were checked against Cloudflare's docs in Dec 2026 where marked; re-check the linked
pages before you depend on any of them.

## The one constraint that decides everything

Our backend is **Python + Pillow/numpy** (image resize, crop, WebP encode, colour measurement) with a SQLite file and local
disk. Cloudflare Workers' free plan gives **10 ms of CPU per request** and 128 MB memory
([limits](https://developers.cloudflare.com/workers/platform/limits)). Waiting on network calls (like the AI provider)
does not count as CPU, but image processing does. So:

* The **website, DNS, CDN, storage, bot protection** fit Cloudflare's free tier well.
* The **Python API + image processing** should stay on a small always-on host for the pilot.
* Python Workers with FastAPI exist ([docs](https://developers.cloudflare.com/workers/languages/python/packages/fastapi/index.md)),
  but I would not bet the image pipeline on them under a 10 ms CPU cap. Treat it as a later experiment.

## What goes where

| Part | Free option | Fit | Notes |
|---|---|---|---|
| Website (`web/`) | **Cloudflare Pages / Workers static assets** | Excellent | No build step needed: point it at the `web` folder |
| DNS, SSL, CDN, DDoS, basic WAF | **Cloudflare Free plan** | Excellent | Put the whole domain behind it. `/media/*` is immutable, so the CDN caches it and saves origin bandwidth |
| Signup bot protection | **Cloudflare Turnstile** (free CAPTCHA) | Strongly recommended | New accounts get free credits, so scripted signups will farm them. Add Turnstile to signup |
| Support email inbox | **Email Routing** (free forwarding) | Good | Receive `support@yourdomain` into Gmail. Sending mail needs another service (Resend/Brevo free tiers) |
| Visitor analytics | **Web Analytics** (free) | Good | Cookie-free; PostHog free tier is the alternative for funnels |
| Image storage | **R2** | Good, needs a small code change | S3-compatible, no egress fees. The free allowance was unclear in my search (one page said "coming soon", another lists free monthly ops/storage): check [R2 pricing](https://www.cloudflare.com/plans.md) before relying on it |
| Database | **D1** (SQLite) | Possible, not now | Free: 5 GB total, 500 MB per DB, 5M row reads and 100k row writes per day, enforced from 1 Sep 2026 ([changelog](https://developers.cloudflare.com/changelog/post/2026-09-01-d1-free-tier-limit-enforcement/)). D1 is reached from Workers, so using it from our Python server means HTTP calls. Neon/Supabase free Postgres are easier |
| Job queue | **Queues** | Later | On the free plan since Feb 2026, 24 h retention, 10k ops/day ([changelog](https://developers.cloudflare.com/changelog/post/2026-02-04-queues-free-plan/)). Only usable from Workers. Our in-process queue is fine for a pilot |
| Python API + workers | Not Cloudflare (see below) | n/a | CPU cap vs Pillow |
| AI image generation | Not free | n/a | This is your real running cost (Gemini/fal per image). Hosting being free does not change it |

## Free places for the Python API

The app writes a database file and photos to disk, so **avoid hosts with an ephemeral disk unless you move storage and
DB out first** (a restart would wipe users and photos).

| Host | Disk persists? | Catch |
|---|---|---|
| Oracle Cloud "Always Free" VM | Yes | Needs a card for verification; you manage the server; capacity in some regions is hard to get |
| Render free web service | No | Sleeps when idle (slow first request). Needs external DB + R2. (The site we studied used this pattern) |
| Google Cloud Run free tier | No | Scales to zero; needs a billing account; needs external DB + storage |
| Hugging Face Spaces (Docker) | No | Fine for demos, not for customer data |

Verify each provider's current free terms yourself; they change.

## Recommended path

**Phase 1: pilot, zero code changes (free except the AI calls)**

1. Run the whole app (FastAPI + SQLite + disk) on one free VM, started with `uvicorn` behind `systemd`.
2. Put your domain on Cloudflare (free plan), proxy `yourdomain.com` to the VM. Cloudflare gives HTTPS and caches `/media`.
3. Set `ENV=prod`, a real `JWT_SECRET`, `PROVIDER=gemini`, real keys. Back up `data/` daily (a cron + `rclone` to R2 works).
4. Add **Turnstile** to signup and lower `SIGNUP_CREDITS` if you see abuse.

**Phase 2: split the website from the API (a few hours of work)**

1. Deploy `web/` to Cloudflare Pages. Serve the API at `api.yourdomain.com` (orange-cloud proxied).
2. Make the frontend's API base configurable (today it uses relative `/api`) and set `CORS_ORIGINS` on the backend.
3. Benefit: the site stays up and fast even if the API restarts.

**Phase 3: make the server disposable (when you outgrow one VM)**

1. Move uploads/outputs to **R2** (swap the file writes in `routers/jobs.py` and `jobs.py` for S3 calls).
2. Move the database to free Postgres (Neon/Supabase). `app/db.py` is the only SQLite-specific file.
3. Now any free container host works, and you can run several.

## Things I can add to the code next

* Turnstile verification on signup (frontend widget + server check)
* R2 storage adapter (S3 API)
* Configurable API base URL + Cloudflare Pages `_headers`
* A Dockerfile and a `systemd` unit for the VM
* Postgres support behind a setting

## Honest costs

Free hosting covers servers, CDN, storage and DNS at pilot scale. It does **not** cover AI image generation, your
domain name, payment gateway fees, or sending email at volume. Plan your pricing around the per-image AI cost first.
