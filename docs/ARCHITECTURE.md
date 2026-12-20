# Zevar Studio Architecture

## Overview

Zevar Studio is a modular monolith structured as a clean two-app monorepo:

```text
apps/
  web/    Next.js 16 + React 19 + TypeScript + Tailwind + Zod (deployed on Cloudflare Workers)
  api/    FastAPI modular monolith + SQLAlchemy 2.0 + Alembic + image pipeline
docs/
  ARCHITECTURE.md
  API.md
  adr/    Architecture Decision Records
scripts/  Operational CLIs (check_provider, try_provider, dataset tools)
data/     Git-ignored local runtime data (SQLite DB + local media fallback)
models/   Git-ignored ONNX model weights (e.g., isnet-general-use.onnx)
```

## Runtime Data Flow

1. **Client (`apps/web`)** calls **API (`apps/api`)** over HTTPS with Bearer JWT auth (`CORS_ORIGINS` controls allowed browser origins).
2. **Database layer (`apps/api/src/db/`)** uses **SQLAlchemy 2.0** + **Alembic** migrations:
   - Local/dev/tests default to SQLite (`data/app.db`, WAL mode, `foreign_keys=ON`).
   - Production uses Postgres via `DATABASE_URL` (e.g., Supabase Session Pooler).
   - Multi-angle uploads are normalized through the `job_uploads` join table (`ON DELETE RESTRICT` prevents deleting referenced angles).
   - Wallet credits (`spend`, `refund_job`) and order fulfilment (`_fulfil`) run in single ACID transactions with conditional updates and DB-level unique constraints to prevent double-spend/double-refund races.
3. **Storage (`apps/api/src/storage/`)** writes to Cloudflare R2 when `R2_ENDPOINT` + credentials are configured, or local disk under `data/` (served at `/media`).
4. **Image Pipeline (`apps/api/src/pipeline/`)**:
   - `preprocess.py` fixes orientation, extracts foreground ROI (`ai_jpeg_bytes`), applies conservative highlight-aware white balance, and detects metal/stone palette.
   - `prompts.py` builds layered prompts with fidelity rules, de-occlusion instructions, and multi-angle fusion instructions.
   - `providers/` implements hexagonal adapters (`gemini`, `fal`, `cutout`, `mock`).
   - `qa.py` validates design fidelity across all uploaded angles.
   - `postprocess.py` crops to exact aspect ratio, snaps off-white studio backgrounds to `#FFFFFF`, resizes, sharpens, and writes WebP + JPEG + thumbnail.

## Local Development

```powershell
# Run API only (http://127.0.0.1:8000)
.\run.ps1

# Run API (:8000) + Next.js Web (:3000)
.\run.ps1 -WithWeb
```

## Database Migrations (Alembic)

```powershell
cd apps/api
alembic upgrade head     # apply migrations to DATABASE_URL (or local data/app.db)
alembic downgrade -1     # revert latest migration
```

## Security Posture

- Parameterized SQLAlchemy ORM queries everywhere (zero raw SQL string translation).
- Atomic conditional updates for credit spend, job refund, and order fulfilment.
- Baseline security headers including `Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, and `Strict-Transport-Security` (in prod).
- Rate limiting on auth, upload, and job creation routes.
- API keys (`GEMINI_API_KEY`, `FAL_KEY`, `DATABASE_URL`, `RAZORPAY_*`, `R2_*`) stay strictly server-side in `.env`.
