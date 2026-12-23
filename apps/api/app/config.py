"""Central configuration. Reads environment variables (and an optional .env file)."""
from __future__ import annotations

import os
import re
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def parse_env_line(raw: str) -> tuple[str, str] | None:
    """KEY=value from a .env line. A ` # comment` after an unquoted value is dropped (so `ENV=prod  # note` really is prod)."""
    line = raw.strip()
    if not line or line.startswith("#") or "=" not in line:
        return None
    key, value = line.split("=", 1)
    value = value.strip()
    if value[:1] in ("'", '"'):
        end = value.find(value[0], 1)
        value = value[1:end] if end > 0 else value[1:]
    else:
        value = re.sub(r"(^|\s+)#.*$", "", value).strip()
    return key.strip(), value


def _load_dotenv() -> None:
    path = ROOT / ".env"
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        parsed = parse_env_line(raw)
        if parsed:
            os.environ.setdefault(*parsed)


_load_dotenv()


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def _env_int(name: str, default: int) -> int:
    try:
        return int(_env(name, str(default)))
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    value = _env(name, "1" if default else "0").lower()
    return value in {"1", "true", "yes", "on"}


class Settings:
    def __init__(self) -> None:
        self.brand_name = _env("BRAND_NAME", "Zevar Studio")
        self.env = _env("ENV", "dev")  # dev | prod
        self.data_dir = Path(_env("DATA_DIR", str(ROOT / "data"))).resolve()
        self.db_path = Path(_env("DB_PATH", str(self.data_dir / "app.db"))).resolve()
        self.uploads_dir = self.data_dir / "uploads"
        self.generated_dir = self.data_dir / "generated"

        self.jwt_days = _env_int("JWT_DAYS", 7)
        self.signup_credits = _env_int("SIGNUP_CREDITS", 3)
        self.admin_emails = {
            e.strip().lower() for e in _env("ADMIN_EMAILS").split(",") if e.strip()
        }
        self.cors_origins = [o.strip().rstrip("/") for o in _env("CORS_ORIGINS").split(",") if o.strip()]
        self.cors_origin_regex = _env("CORS_ORIGIN_REGEX") or self._build_cors_regex()

        # Image pipeline
        self.provider = _env("PROVIDER", "mock").lower()  # mock | gemini | fal
        self.provider_fallback = [
            p.strip().lower() for p in _env("PROVIDER_FALLBACK").split(",") if p.strip()
        ]
        # Used only when a source photo contains a stand, tag, hand or other
        # obstruction that a pixel-preserving cut-out cannot remove.
        # "auto" prefers Gemini (multi-angle capable) and then fal.ai.
        self.reconstruction_provider = _env("RECONSTRUCTION_PROVIDER", "auto").lower()
        self.gemini_api_key = _env("GEMINI_API_KEY")
        self.gemini_image_model = _env("GEMINI_IMAGE_MODEL", "gemini-nano-banana-3")
        self.gemini_qa_model = _env("GEMINI_QA_MODEL", "gemini-3.5-flash-lite")
        # Forces one output size for every job: 1K | 2K | 4K. Empty = the quality tier decides (standard 2K, premium 4K).
        self.gemini_image_size = _env("GEMINI_IMAGE_SIZE")
        self.fal_key = _env("FAL_KEY")
        self.fal_model = _env("FAL_MODEL", "fal-ai/flux-pro/kontext")
        # Optional ONNX matting model for the cut-out renderer (better edges). See scripts/get_cutout_model.py
        self.cutout_model_path = Path(_env("CUTOUT_MODEL_PATH", str(ROOT / "models" / "isnet-general-use.onnx"))).resolve()
        # Approved photo backgrounds for the cut-out looks: <dir>/<look>/*.jpg. A look without any is drawn in code.
        self.backgrounds_dir = Path(_env("BACKGROUNDS_DIR", str(ROOT / "assets" / "backgrounds"))).resolve()
        # The model-free fallback only works on plain backgrounds and misses white metal on white. Off unless you ask for it.
        self.cutout_allow_fallback = _env_bool("CUTOUT_ALLOW_FALLBACK", False)
        self.qa_enabled = _env_bool("QA_ENABLED", True)
        self.qa_min_score = _env_int("QA_MIN_SCORE", 7)
        self.max_attempts = _env_int("MAX_ATTEMPTS", 2)
        self.provider_timeout = _env_int("PROVIDER_TIMEOUT", 180)
        self.workers = _env_int("WORKERS", 3)
        self.max_upload_mb = _env_int("MAX_UPLOAD_MB", 30)
        self.max_image_pixels = _env_int("MAX_IMAGE_PIXELS", 65_000_000)
        self.trusted_proxies = {
            p.strip() for p in _env("TRUSTED_PROXIES", "127.0.0.1,::1").split(",") if p.strip()
        }

        # Payments
        self.razorpay_key_id = _env("RAZORPAY_KEY_ID")
        self.razorpay_key_secret = _env("RAZORPAY_KEY_SECRET")
        self.razorpay_webhook_secret = _env("RAZORPAY_WEBHOOK_SECRET")
        # Manual UPI defaults (no gateway, no fee). Admin > Settings overrides these without a restart (see app/site.py).
        self.pay_upi_id = _env("PAY_UPI_ID")
        self.pay_payee = _env("PAY_PAYEE") or self.brand_name
        self.pay_whatsapp = "".join(ch for ch in _env("PAY_WHATSAPP") if ch.isdigit())  # country code + number, e.g. 919876543210

        # Password-reset emails. Optional: with no SMTP settings the admin can still create a reset link by hand.
        # Gmail example: SMTP_HOST=smtp.gmail.com, SMTP_PORT=587, SMTP_USER=you@gmail.com, SMTP_PASSWORD=<app password>.
        self.smtp_host = _env("SMTP_HOST")
        self.smtp_port = _env_int("SMTP_PORT", 587)
        self.smtp_user = _env("SMTP_USER")
        self.smtp_password = _env("SMTP_PASSWORD")
        self.smtp_from = _env("SMTP_FROM") or self.smtp_user
        # Where the website lives (used inside emails). Reset links go to PUBLIC_URL + RESET_PATH + "?token=...".
        self.public_url = _env("PUBLIC_URL").rstrip("/")
        self.reset_path = _env("RESET_PATH", "/reset.html")

        # --- Database (SQLAlchemy 2.0 + Alembic) ---
        # Empty = local SQLite at data/app.db. Set DATABASE_URL=postgresql+psycopg2://... for Supabase/Postgres.
        self.database_url = _env("DATABASE_URL")

        # --- Supabase ---
        self.supabase_url = _env("SUPABASE_URL")
        self.supabase_anon_key = _env("SUPABASE_ANON_KEY")
        self.supabase_service_role_key = _env("SUPABASE_SERVICE_ROLE_KEY")

        # --- Cloudflare R2 ---
        self.r2_endpoint = _env("R2_ENDPOINT")
        self.r2_access_key_id = _env("R2_ACCESS_KEY_ID")
        self.r2_secret_access_key = _env("R2_SECRET_ACCESS_KEY")
        self.r2_bucket = _env("R2_BUCKET", "zevar-images")

        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.generated_dir.mkdir(parents=True, exist_ok=True)
        self.jwt_secret = _env("JWT_SECRET") or self._persisted_secret()

    def _build_cors_regex(self) -> str | None:
        patterns = [
            "^" + re.escape(o).replace(r"\*", r"[^/]+") + "$"
            for o in self.cors_origins
            if "*" in o
        ]
        return "|".join(patterns) if patterns else None

    @property
    def cors_exact_origins(self) -> list[str]:
        return [o for o in self.cors_origins if "*" not in o]

    def is_allowed_origin(self, origin: str) -> bool:
        clean = origin.rstrip("/")
        if not clean:
            return False
        if clean in self.cors_exact_origins:
            return True
        if self.cors_origin_regex and re.fullmatch(self.cors_origin_regex, clean):
            return True
        return False

    def _persisted_secret(self) -> str:
        path = self.data_dir / ".jwt_secret"
        if path.exists():
            return path.read_text(encoding="utf-8").strip()
        secret = secrets.token_hex(32)
        path.write_text(secret, encoding="utf-8")
        return secret

    @property
    def is_dev(self) -> bool:
        return self.env != "prod"

    @property
    def razorpay_enabled(self) -> bool:
        return bool(self.razorpay_key_id and self.razorpay_key_secret)



settings = Settings()
