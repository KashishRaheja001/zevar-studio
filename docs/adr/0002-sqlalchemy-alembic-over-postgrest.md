# ADR 0002: Replace `supabase_rest.py` with SQLAlchemy 2.0 + Alembic

- **Status:** Accepted
- **Date:** 2026-12-20

## Context

`app/supabase_rest.py` was a 667-line hand-rolled regex SQL-to-PostgREST translator. While it avoided TCP connections to Postgres, it introduced three severe risks:
1. `db.transaction()` became a no-op on Supabase, exposing credit spending, refunds, and order fulfilment to race conditions.
2. SQLite syntax (such as `datetime('now','-7 days')`) leaked into query code.
3. Schema changes had no versioned migration pipeline across SQLite and Postgres.

## Decision

Use **sync SQLAlchemy 2.0 + Alembic** (`psycopg2` for Postgres, built-in SQLite for dev/tests) instead of Prisma or the custom PostgREST adapter.

## Trade-offs

- **Why not Prisma?** The backend and AI/OpenCV/ONNX pipeline are Python; introducing Prisma would split DB ownership across TypeScript and Python.
- **Why sync instead of async?** FastAPI route handlers are already synchronous (`def`), and `psycopg2`, `sqlalchemy`, and `alembic` are already installed.
- **Benefit:** Real ACID transactions, foreign keys (`job_uploads`), partial unique idempotency constraints on `ledger`, and versioned migrations.
