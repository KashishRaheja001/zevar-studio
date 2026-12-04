# REST API

Generated from the running app (`/api/docs` in dev mode shows the full request and response shapes).
All paths are under the API origin. `Authorization: Bearer <token>` for anything not marked public; admin routes need an admin account.

## /api/admin

| Method | Path | Who |
|---|---|---|
| GET | `/api/admin/jobs` | admin |
| DELETE | `/api/admin/jobs/{job_id}` | admin |
| POST | `/api/admin/jobs/{job_id}/feature` | admin |
| GET | `/api/admin/orders` | admin |
| POST | `/api/admin/orders/{order_id}/approve` | admin |
| POST | `/api/admin/orders/{order_id}/reject` | admin |
| PUT | `/api/admin/packs` | admin |
| POST | `/api/admin/packs/reset` | admin |
| DELETE | `/api/admin/prompts` | admin |
| GET | `/api/admin/prompts` | admin |
| PUT | `/api/admin/prompts` | admin |
| GET | `/api/admin/prompts/preview` | admin |
| GET | `/api/admin/provider` | admin |
| POST | `/api/admin/provider/test` | admin |
| GET | `/api/admin/site` | admin |
| PUT | `/api/admin/site` | admin |
| POST | `/api/admin/site/reset` | admin |
| GET | `/api/admin/stats` | admin |
| GET | `/api/admin/tickets` | admin |
| POST | `/api/admin/tickets/{ticket_id}/resolve` | admin |
| GET | `/api/admin/users` | admin |
| POST | `/api/admin/users` | admin |
| POST | `/api/admin/users/credits` | admin |
| POST | `/api/admin/users/suspend` | admin |
| DELETE | `/api/admin/users/{user_id}` | admin |
| GET | `/api/admin/users/{user_id}` | admin |
| PATCH | `/api/admin/users/{user_id}` | admin |
| POST | `/api/admin/users/{user_id}/reset-link` | admin |

## /api/auth

| Method | Path | Who |
|---|---|---|
| POST | `/api/auth/forgot` | public |
| POST | `/api/auth/login` | public |
| POST | `/api/auth/reset` | public |
| POST | `/api/auth/signup` | public |

## /api/config

| Method | Path | Who |
|---|---|---|
| GET | `/api/config` | public |

## /api/credits

| Method | Path | Who |
|---|---|---|
| POST | `/api/credits/dev-topup` | signed in |
| GET | `/api/credits/history` | signed in |
| GET | `/api/credits/orders` | signed in |
| POST | `/api/credits/orders` | signed in |
| GET | `/api/credits/packages` | public |
| POST | `/api/credits/verify` | signed in |
| POST | `/api/credits/webhook` | public |

## /api/health

| Method | Path | Who |
|---|---|---|
| GET | `/api/health` | public |

## /api/jobs

| Method | Path | Who |
|---|---|---|
| GET | `/api/jobs` | signed in |
| POST | `/api/jobs` | signed in |
| GET | `/api/jobs/status` | signed in |
| DELETE | `/api/jobs/{job_id}` | signed in |
| GET | `/api/jobs/{job_id}` | signed in |
| GET | `/api/jobs/{job_id}/download` | signed in |
| POST | `/api/jobs/{job_id}/report` | signed in |

## /api/public

| Method | Path | Who |
|---|---|---|
| GET | `/api/public/showcase` | public |

## /api/tickets

| Method | Path | Who |
|---|---|---|
| GET | `/api/tickets` | signed in |

## /api/uploads

| Method | Path | Who |
|---|---|---|
| GET | `/api/uploads` | signed in |
| POST | `/api/uploads` | signed in |
| DELETE | `/api/uploads/{upload_id}` | signed in |

## /api/users

| Method | Path | Who |
|---|---|---|
| DELETE | `/api/users/me` | signed in |
| GET | `/api/users/me` | signed in |
| PATCH | `/api/users/me` | signed in |
| POST | `/api/users/me/password` | signed in |
