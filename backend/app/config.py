"""
config.py
---------
Central configuration. Everything environment-specific (database URL, JWT
secret, CORS origins, seed passwords) is read from environment variables,
optionally loaded from `backend/.env` (see `backend/.env.example`).

Paths are resolved relative to this file so the app works regardless of the
working directory it's launched from.

The module-level constant names that existed before the PostgreSQL / auth
work (MODEL_PATH, METRICS_SUMMARY_PATH, ANTHROPIC_API_KEY, ...) are kept so
existing imports keep working.
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_ROOT = Path(__file__).resolve().parent.parent  # .../backend

# Load backend/.env if present. Real environment variables always win.
load_dotenv(BACKEND_ROOT / ".env", override=False)

logger = logging.getLogger("returntrust.config")


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def _normalize_db_url(url: str) -> str:
    """Accept the URL forms people commonly paste (postgres://, postgresql://)
    and normalise them to the psycopg3 driver we ship."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


# --------------------------------------------------------------------------
# Environment
# --------------------------------------------------------------------------
APP_ENV = os.environ.get("APP_ENV", "development").strip().lower()
IS_PRODUCTION = APP_ENV == "production"

# --------------------------------------------------------------------------
# Paths (ML artifacts + data)
# --------------------------------------------------------------------------
DATA_DIR = BACKEND_ROOT / "data"
MODEL_DIR = BACKEND_ROOT / "models_artifacts"
# Legacy SQLite location -- still the default *source* for the one-off
# SQLite -> PostgreSQL migration script, and a supported fallback database.
DB_PATH = BACKEND_ROOT / "storage" / "risk_platform.db"

MODEL_PATH = MODEL_DIR / "model.pkl"
FEATURE_COLUMNS_PATH = MODEL_DIR / "feature_columns.json"
MODEL_CONFIG_PATH = MODEL_DIR / "model_config.json"
METRICS_SUMMARY_PATH = MODEL_DIR / "metrics_summary.json"
TEST_PREDICTIONS_PATH = MODEL_DIR / "test_predictions.csv"
DATASET_PATH = DATA_DIR / "return_abuse_data.csv"

MODEL_VERSION = "xgb-return-abuse-v1"
TRAINING_DATASET_VERSION = "synthetic-v1-seed42"
FEATURE_SCHEMA_VERSION = "v1"

# Financial assumptions (defaults; overridable live via the Policy Simulator,
# which never mutates these -- only the request payload it sends).
CUSTOMER_LTV_LOSS_DEFAULT = 800
MANUAL_REVIEW_COST_DEFAULT = 40

# --------------------------------------------------------------------------
# LLM (optional -- the explainability layer falls back to templates)
# --------------------------------------------------------------------------
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")

# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------
DEFAULT_POSTGRES_URL = "postgresql+psycopg://returntrust:returntrust@localhost:5432/returntrust"
DATABASE_URL = _normalize_db_url(os.environ.get("DATABASE_URL", DEFAULT_POSTGRES_URL))
IS_SQLITE = DATABASE_URL.startswith("sqlite")

# For PostgreSQL the schema is owned by Alembic (`alembic upgrade head`).
# For SQLite (quick local runs / tests) tables are auto-created.
AUTO_CREATE_TABLES = _env_bool("AUTO_CREATE_TABLES", IS_SQLITE)

# --------------------------------------------------------------------------
# Auth / security
# --------------------------------------------------------------------------
_DEV_SECRET = "dev-only-insecure-secret-key-change-me-0123456789"
SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    if IS_PRODUCTION:
        raise RuntimeError(
            "SECRET_KEY must be set when APP_ENV=production. "
            "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(48))\""
        )
    SECRET_KEY = _DEV_SECRET
    logger.warning("SECRET_KEY is not set -- using an insecure development key. "
                   "Set SECRET_KEY in backend/.env before deploying anywhere real.")
elif IS_PRODUCTION and len(SECRET_KEY) < 32:
    raise RuntimeError("SECRET_KEY must be at least 32 characters in production.")

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = _env_int("ACCESS_TOKEN_EXPIRE_MINUTES", 480)

LOGIN_MAX_ATTEMPTS = _env_int("LOGIN_MAX_ATTEMPTS", 5)
LOGIN_LOCKOUT_MINUTES = _env_int("LOGIN_LOCKOUT_MINUTES", 15)

CORS_ORIGINS = [
    o.strip()
    for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if o.strip()
]

# Seed users created by `python -m scripts.bootstrap`. The defaults are for
# local demos only; override them (or change passwords in the UI) for anything
# shared. In production the bootstrap script refuses to use these defaults.
DEMO_DEFAULT_PASSWORD = "ChangeMe!123"
SEED_ADMIN_EMAIL = os.environ.get("SEED_ADMIN_EMAIL", "admin@returntrust.ai")
SEED_ADMIN_PASSWORD = os.environ.get("SEED_ADMIN_PASSWORD", DEMO_DEFAULT_PASSWORD)
SEED_ANALYST_EMAIL = os.environ.get("SEED_ANALYST_EMAIL", "analyst@returntrust.ai")
SEED_ANALYST_PASSWORD = os.environ.get("SEED_ANALYST_PASSWORD", DEMO_DEFAULT_PASSWORD)
SEED_REVIEWER_EMAIL = os.environ.get("SEED_REVIEWER_EMAIL", "reviewer@returntrust.ai")
SEED_REVIEWER_PASSWORD = os.environ.get("SEED_REVIEWER_PASSWORD", DEMO_DEFAULT_PASSWORD)
