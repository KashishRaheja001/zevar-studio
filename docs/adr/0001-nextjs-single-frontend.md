# ADR 0001: Standardize on Next.js (`apps/web`) as the Single Frontend

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

The repository maintained two diverging frontends in parallel: legacy vanilla HTML/CSS/JS under `web/` (mounted by FastAPI) and a Next.js 16 + React 19 + TypeScript app under `web-next/`. Feature additions (such as multi-angle photo uploads) landed in one UI and drifted from the other.

## Decision

Standardize on Next.js (`apps/web/`, moved from `web-next/`) as the single frontend. Archive legacy `web/` under the `legacy-static-web` git tag and remove it from `main`. Untrack raw Stitch HTML exports (`stitch_zevar_studio_ui_ux_redesign/`) from Git.

## Consequences

- Single component library, type system, and Zod validation layer for all user-facing flows.
- Clean static/edge deployment on Cloudflare Workers while FastAPI remains focused on API + AI pipeline work.
- Local development requires `CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000` (now defaulted in `.env.example`).
