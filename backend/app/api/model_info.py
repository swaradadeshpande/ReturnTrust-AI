from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.ml.model_loader import get_model
from app.models.db_models import ModelVersionRecord, User
from app.storage.db import get_db

router = APIRouter(prefix="/api/model", tags=["model"])


@router.get("/info")
def model_info(_: User = Depends(require_permission("model:read")), db: Session = Depends(get_db)):
    m = get_model()
    versions = db.query(ModelVersionRecord).all()
    return {
        "current_version": m.version,
        "dataset_version": m.dataset_version,
        "feature_schema_version": m.feature_schema_version,
        "flag_threshold": m.flag_threshold,
        "avg_return_item_value": m.avg_return_item_value,
        "n_features": len(m.feature_columns),
        "registered_versions": [
            {
                "version": v.version,
                "training_date": v.training_date,
                "dataset_version": v.dataset_version,
                "threshold": v.threshold,
                "registered_at": v.registered_at.isoformat(),
            }
            for v in versions
        ],
    }
