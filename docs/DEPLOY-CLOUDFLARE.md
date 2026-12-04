# Deploy on your own subdomain with Cloudflare (free)

## What runs where

| Part | Where it runs | Cost |
|---|---|---|
| Website today (static pages) and the API | This PC, shown to the world through a **Cloudflare named tunnel** on `app.yourdomain.com` | ₹0 |
| Website later (Next.js + TypeScript) | **Cloudflare Workers** (always on, free tier) on `app.yourdomain.com` | ₹0 |
| The API later, when the PC is not enough | A small always-on server (about ₹400-500 a month) on `api.yourdomain.com`; nothing in the website changes | about ₹450 / month |

Why the API cannot live on Cloudflare's free plan: it runs the cut-out model (a 170 MB file, OpenCV, several GB of memory
while working). Cloudflare Workers are for small JavaScript functions (10 ms of CPU per request on the free plan). So the
website can be on Cloudflare for free, and the cut-out stays on a computer you control.

Why not Vercel's free plan: Vercel Hobby is for non-commercial use only. A shop that sells credits needs their Pro plan.

## One-time setup (about 30 minutes)

You do these three things. Nobody else needs your passwords.

1. **Put your domain on Cloudflare.** Make a free account at cloudflare.com, press "Add a domain", enter the domain, choose
   the Free plan. Cloudflare copies your existing DNS records (check that your email records, MX and TXT, are all there).
   Then, at the place where you bought the domain, change the **nameservers** to the two Cloudflare gives you. Wait until
   Cloudflare says "Active" (minutes to a few hours). This moves the *whole* domain to Cloudflare's DNS. Cloudflare also
   has a "partial (CNAME) setup" for one subdomain only, but as far as I know it is not on the free plan, so check before
   relying on it. If this domain runs other things (a website, email), make sure every record was copied first.
2. **Log the tunnel tool in.** In PowerShell run `cloudflared tunnel login`. A browser opens: pick the domain and approve.
3. **Tell me the address you want**, for example `app.yourdomain.com`.

## Go live

```powershell
cd "C:\Users\kashish\claude ka folder\gehnaclone"
.\scripts\go_public.ps1 -AdminEmail kashishraheja24@gmail.com -Hostname app.yourdomain.com
```

The script makes a tunnel called `zevar`, points `app.yourdomain.com` at it, starts the server and prints
`https://app.yourdomain.com`. Sign up with the admin email, open `/admin.html`, then fill in **Settings** (UPI id, WhatsApp)
and **Pricing**. Keep the window open: the site is up only while this PC is on and awake.

To start by itself when Windows starts, ask me for the "run at login" setup.

## Password reset emails (free)

Without email set up, **Admin > Users > Password link** makes a one-hour link you send on WhatsApp, and the website's
"Forgot your password?" still works but cannot send the mail. To send real emails for free through Gmail:

1. Turn on 2-step verification on the Google account, then make an **App password** (Google Account > Security > App passwords).
2. Put these in `.env` (never in chat): `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USER=<your gmail>`,
   `SMTP_PASSWORD=<the app password>`, `PUBLIC_URL=https://app.yourdomain.com`.
3. Gmail allows about 500 emails a day, plenty for now. Later use Resend or Brevo (free tiers) with your own domain.

## Always-on without Oracle

If your PC cannot stay on, the cheapest real options are a small VPS (Hetzner, Contabo, Hostinger VPS, about ₹400-500 a
month). The same tunnel command works there, so nothing in the website changes. Free tiers that need no card do not have
enough memory for the cut-out model.

## Backups

All data is in `data-live` (database, uploads, photos). Copy that folder to Google Drive once a day. This matters more
than anything else on this page.

## What needs a paid plan or later

- Razorpay (cards and automatic UPI): later, once sales are steady. It needs PAN, bank details and terms and refund pages.
- AI renderer (Gemini / fal): after the model test.
- Cloudflare is free for everything above, including DNS, tunnel, Workers (100,000 requests a day), and free email
  forwarding for `support@yourdomain.com`.
