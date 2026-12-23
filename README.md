# Zevar Studio

A jewellery photoshoot SaaS: upload 1–3 phone photos of a piece, pick a studio look, and get a catalogue-grade photograph back.

## Architecture

- **`apps/web/`** — Single frontend (Next.js 16, React 19, TypeScript, Tailwind CSS, Zod).
- **`apps/api/`** — FastAPI modular monolith with **SQLAlchemy 2.0 + Alembic** migrations and the AI/cut-out image pipeline (`matte`, `preprocess`, `providers`, `qa`, `postprocess`).
- **`docs/`** — [ARCHITECTURE.md](docs/ARCHITECTURE.md), [API.md](docs/API.md), and ADRs under `docs/adr/`.
- **`scripts/`** — Operational CLIs (`check_provider.py`, `try_provider.py`, `get_cutout_model.py`, dataset helpers).

## Quick Start (Local)

1. Copy `.env.example` to `.env` (optional: works out-of-the-box in local SQLite + mock/cutout mode).
2. Install Python dependencies:
   ```powershell
   pip install -e "apps/api[dev]"
   ```
3. Install frontend dependencies:
   ```powershell
   npm --prefix apps/web install
   ```
4. Start both API (`:8000`) and Web (`:3000`):
   ```powershell
   .\run.ps1 -WithWeb
   ```
   - Web UI: <http://localhost:3000>
   - API Docs (dev): <http://127.0.0.1:8000/api/docs>

## Database

- **Local/dev/tests:** Defaults to SQLite at `data/app.db` (auto-created on startup).
- **Production (Supabase / Postgres):** Set `DATABASE_URL=postgresql+psycopg2://...` in `.env` and run:
  ```powershell
  cd apps/api
  alembic upgrade head
  ```

## Image Pipeline Modes

- **`PROVIDER=cutout`** — Free local ONNX segmentation (`models/isnet-general-use.onnx`, downloaded via `python scripts/get_cutout_model.py`). Best for plain backgrounds.
- **`PROVIDER=gemini`** — Google Gemini image editing + multi-angle reference fusion + vision QA (`GEMINI_API_KEY` with billing enabled).
- **`PROVIDER=fal`** — fal.ai Flux Kontext (`FAL_KEY`).
- **`PROVIDER=mock`** — Offline preview stand-in (no API keys required).

For the production quality path, provider split and acceptance targets, see [IMAGE-QUALITY.md](docs/IMAGE-QUALITY.md).

Test providers on your own photos:
```powershell
python scripts/try_provider.py angle1.jpg --extra angle2.jpg --type ring --style white --providers gemini
```

## Verification

```powershell
# Backend tests (SQLite, isolated temp DB)
python -m pytest apps/api/tests -p no:logfire -q

# Frontend typecheck & production build
npm --prefix apps/web run typecheck
npm --prefix apps/web run build
```
