import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.storage.db import get_db
from app.config import METRICS_SUMMARY_PATH, TEST_PREDICTIONS_PATH
from app.services import analytics_service
from app.ml.calibration import calibration_report
from app.monitoring.model_monitor import compute_drift_report

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    return analytics_service.get_overview(db)


@router.get("/financial")
def financial(threshold: Optional[float] = None, db: Session = Depends(get_db)):
    """Official held-out test metrics (no threshold param) or threshold-sensitivity
    on the same held-out set. This mirrors v1's /analytics behavior."""
    import pandas as pd
    from app.services.simulator_service import simulate_policy
    from app.config import CUSTOMER_LTV_LOSS_DEFAULT, MANUAL_REVIEW_COST_DEFAULT

    if not METRICS_SUMMARY_PATH.exists():
        raise HTTPException(status_code=500, detail="metrics_summary.json not found; run train_eval.py first")
    official = json.loads(METRICS_SUMMARY_PATH.read_text())

    if threshold is None:
        return {"mode": "official_reported_operating_point", **official}

    if not (0.0 <= threshold <= 1.0):
        raise HTTPException(status_code=400, detail="threshold must be between 0 and 1")

    sim = simulate_policy(threshold, CUSTOMER_LTV_LOSS_DEFAULT, MANUAL_REVIEW_COST_DEFAULT)
    return {"mode": "threshold_sensitivity_on_same_held_out_test_set", **sim}


@router.get("/model")
def model_quality(db: Session = Depends(get_db)):
    calibration = calibration_report(TEST_PREDICTIONS_PATH)
    model_vs_human = analytics_service.get_model_vs_human(db)
    return {"calibration": calibration, "model_vs_human_outcomes": model_vs_human}


@router.get("/monitoring")
def monitoring(db: Session = Depends(get_db)):
    return compute_drift_report(db)
