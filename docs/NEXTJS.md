# Next.js frontend (`web-next/`)

A Next.js 16 (App Router) + TypeScript port of the static site in `web/`. `web/` is untouched and keeps serving the launch.
Same pages, same copy, same API calls. Everything is prerendered at build time and the data (config, prices, photos) is
fetched in the browser, so the Cloudflare Worker does almost no work per request.

## Run it locally

```powershell
cd "C:\Users\kashish\claude ka folder\gehnaclone"
$env:PROVIDER="cutout"; $env:CORS_ORIGINS="http://localhost:3000"; python -m uvicorn app.main:app --port 8000   # the API

cd web-next
copy .env.example .env.local     # then set NEXT_PUBLIC_API_URL=http://localhost:8000
npm install
npm run dev                      # http://localhost:3000
```

`npm run build` makes the production build; `npm run typecheck` runs the type checker.

## Settings

| Where | Name | What |
|---|---|---|
| Frontend, at build time | `NEXT_PUBLIC_API_URL` | API origin, no trailing slash, e.g. `https://api.yourdomain.com`. Empty = same origin. It is baked into the JavaScript, so it is public (never put a secret in it). |
| Frontend, at build time | `NEXT_PUBLIC_DEFAULT_THEME` | `royal` / `pearl` / `blush` / `emerald`. Only used for a visitor's very first visit (see "Look and flash" below). |
| Backend `.env` | `CORS_ORIGINS` | **Required when the site and the API are on different origins**: the site's origin, e.g. `https://app.yourdomain.com` (comma separated for more). Without it the browser blocks every call. |
| Backend `.env` | `RESET_PATH=/reset-password` | Password e-mails and admin "Password link" point at `RESET_PATH` (default `/reset.html`, the static page). The Next site also redirects `/reset.html` to `/reset-password`, so both work; set it when the static site is retired. |
| Backend `.env` | `PUBLIC_URL` | Origin used inside those links when set. Point it at the Next site once it is the main site. |

The API origin and the site origin are different on Cloudflare (`api.` through the tunnel, `app.` on Workers), so
`CORS_ORIGINS` is the one backend change you must make. `app\` was not modified.

## Deploy to Cloudflare Workers (free plan)

```powershell
cd web-next
$env:NEXT_PUBLIC_API_URL="https://api.yourdomain.com"
npm run cf:build     # = npx opennextjs-cloudflare build  -> .open-next/
npm run cf:preview   # local workerd preview, optional
npm run cf:deploy    # wrangler login first (once); deploys to <name>.workers.dev
```

Then add the custom domain `app.yourdomain.com` to the Worker in the Cloudflare dashboard (Workers > zevar-studio-web >
Settings > Domains). `wrangler.jsonc` holds the Worker name. Size: the Worker bundle is about 0.85 MB gzipped (free plan limit is 3 MB);
all client JavaScript across every route is about 230 KB gzipped (React and Next included; a single page loads only part of it).

Request budget: every page is a static asset, so page views cost one Worker request each (no server rendering) and use
almost no CPU. API calls go straight from the browser to your tunnel and do not count against the 100,000 requests/day.

## What is where

```
web-next/
  app/                 routes: / , /studio (+ /photos /credits /account), /admin (+ 7 sections), /reset-password
  components/          landing/, studio/, admin/ and shared dialogs (AuthDialog, Modal, Compare, ThemePicker, Toasts)
  lib/api.ts           typed API client ({detail: string} errors become ApiError), token in localStorage "zs_token"
  lib/types.ts         response shapes
  lib/site.tsx         loads /api/config once, applies the default look
  lib/theme.ts         the four looks + the inline <head> script
  lib/studio.tsx       studio state: user, uploads (3 at a time), create form, job polling
  styles/              site.css, landing.css, studio.css, admin.css, themes.css ported from web/css, plus next.css
  public/img           the same photographs as web/img
```

CSS is the static site's CSS with two renames to avoid clashes now that all pages share one stylesheet
(`.looks` grid in the studio is `.look-grid`, the studio `.pack` card is `.pack-card`).

## Look and flash

The four looks are CSS-variable themes (`styles/themes.css`). A tiny inline script in `<head>` runs before the first paint
and picks: `?theme=` in the address, else the visitor's own pick, else the operator's default from the **last**
`/api/config` answer (kept in localStorage `zevar-site`), else `NEXT_PUBLIC_DEFAULT_THEME`. After `/api/config` loads the
page corrects itself. So there is no flash for anyone who has visited before; a first-ever visitor sees
`NEXT_PUBLIC_DEFAULT_THEME` for a moment if the admin chose a different default. Set that variable to the look you choose in
Admin > Settings and nobody sees a flash. (The static site avoided this with a blocking script from the API; that would make
every page wait for your PC through the tunnel, so it was not copied.)

## Differences from the static site

- Real routes (`/studio/photos`) instead of `#hash` views; `studio.html`, `admin.html`, `reset.html` redirect.
- New: Account page (name, email, password, delete account), Delete photo in My photos, "Your orders" list on Credits,
  Edit user in Admin > Users. `prompt()` / `confirm()` boxes in admin became proper dialogs (credits, edit, delete with the
  email typed, copyable password link, approve order).
- Downloads are named `zevar-<piece>-<look>-<id>.jpg` in the browser. The API's `Content-Disposition` filename cannot be read
  across origins (the CORS setup does not expose it).
- The studio keeps uploads and running jobs when you move between Create, My photos and Credits.

## Not changed / known limits

- Razorpay checkout is ported but was not run (no keys). Forgot-password e-mail needs SMTP on the backend; without it use
  Admin > Users > Password link.
- A visitor's first load shows "Loading prices…" for the pricing table until the API answers (prices are never baked in).
- If the API (your PC) is off, the landing page still shows, with built-in text and looks, and the table says prices could not be loaded.
