import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.config import (
    CUSTOMER_LTV_LOSS_DEFAULT, MANUAL_REVIEW_COST_DEFAULT, METRICS_SUMMARY_PATH, TEST_PREDICTIONS_PATH,
)
from app.ml.calibration import calibration_report
from app.ml.model_loader import get_model
from app.models.db_models import User
from app.monitoring.model_monitor import compute_drift_report
from app.services import analytics_service
from app.services.simulator_service import simulate_policy
from app.storage.db import get_db

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

basic = require_permission("analytics:read")
advanced = require_permission("analytics:advanced")


@router.get("/overview")
def overview(_: User = Depends(basic), db: Session = Depends(get_db)):
    return analytics_service.get_overview(db)


@router.get("/dashboard")
def dashboard(days: int = Query(30, ge=1, le=365), _: User = Depends(basic), db: Session = Depends(get_db)):
    return analytics_service.get_dashboard(db, days=days)


@router.get("/financial")
def financial(threshold: Optional[float] = None, _: User = Depends(advanced), db: Session = Depends(get_db)):
    """Official held-out test metrics (no threshold param) or threshold-sensitivity
    on the same held-out set."""
    if not METRICS_SUMMARY_PATH.exists():
        raise HTTPException(status_code=500, detail="metrics_summary.json not found; run train_eval.py first")
    official = json.loads(METRICS_SUMMARY_PATH.read_text())

    if threshold is None:
        return {"mode": "official_reported_operating_point", **official}

    if not (0.0 <= threshold <= 1.0):
        raise HTTPException(status_code=400, detail="threshold must be between 0 and 1")

    sim = simulate_policy(threshold, CUSTOMER_LTV_LOSS_DEFAULT, MANUAL_REVIEW_COST_DEFAULT,
                          avg_return_item_value=get_model().avg_return_item_value)
    return {"mode": "threshold_sensitivity_on_same_held_out_test_set", **sim}


@router.get("/model")
def model_quality(_: User = Depends(advanced), db: Session = Depends(get_db)):
    calibration = calibration_report(TEST_PREDICTIONS_PATH)
    model_vs_human = analytics_service.get_model_vs_human(db)
    return {"calibration": calibration, "model_vs_human_outcomes": model_vs_human}


@router.get("/monitoring")
def monitoring(_: User = Depends(advanced), db: Session = Depends(get_db)):
    return compute_drift_report(db)
