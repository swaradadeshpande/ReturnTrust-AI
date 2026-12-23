from fastapi import APIRouter

from app.ml.model_loader import get_model

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
def health():
    m = get_model()
    return {"status": "ok", "model_version": m.version, "flag_threshold": m.flag_threshold}
