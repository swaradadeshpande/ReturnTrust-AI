from fastapi import APIRouter
from sqlalchemy import text

from app.ml.model_loader import get_model
from app.storage.db import engine

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
def health():
    """Public liveness check (no auth): model loaded + database reachable."""
    m = get_model()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "database": "up" if db_ok else "down",
        "database_dialect": engine.dialect.name,
        "model_version": m.version,
        "flag_threshold": m.flag_threshold,
    }
