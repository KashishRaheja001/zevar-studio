"""FastAPI application: JSON API under /api, generated media under /media, the website at /."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import json

from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import db, jobs, site
from .config import ROOT, settings
from .routers import admin, auth, credits, jobs as jobs_router, public

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

WEB_DIR = ROOT / "web"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    jobs.start()
    yield
    jobs.stop()


app = FastAPI(title=f"{settings.brand_name} API", version="1.0.0", lifespan=lifespan,
              docs_url="/api/docs" if settings.is_dev else None, redoc_url=None,
              openapi_url="/api/openapi.json" if settings.is_dev else None)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"], allow_headers=["*"],
    )


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if request.url.path.startswith("/media/"):
        response.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
    elif request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(Exception)
async def unhandled(_request: Request, exc: Exception):
    logging.getLogger("app").exception("unhandled error", exc_info=exc)
    return JSONResponse({"detail": "Something went wrong on our side. Try again in a moment."}, status_code=500)


for r in (public.router, auth.router, jobs_router.router, credits.router, admin.router):
    app.include_router(r)

@app.get("/site-config.js", include_in_schema=False)
def site_config_js():
    """Tiny script that runs before the page paints, so the default look is right on the first frame."""
    s = site.get_all()
    payload = {"theme": s["theme_default"], "picker": bool(s["theme_picker"])}
    return Response(f"window.ZEVAR_SITE={json.dumps(payload)};", media_type="text/javascript",
                    headers={"Cache-Control": "no-cache"})


if not settings.r2_endpoint:
    app.mount("/media", StaticFiles(directory=str(settings.data_dir)), name="media")

app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
