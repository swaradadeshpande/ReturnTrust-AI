from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.auth.dependencies import require_permission
from app.config import CUSTOMER_LTV_LOSS_DEFAULT, MANUAL_REVIEW_COST_DEFAULT
from app.ml.model_loader import get_model
from app.models.db_models import User
from app.schemas.schemas import ReturnRequestIn
from app.services.scoring_service import score_return_request
from app.services.simulator_service import simulate_policy

router = APIRouter(prefix="/api/simulator", tags=["simulator"])
can_simulate = require_permission("simulator:use")


@router.get("/policy")
def policy_simulation(
    threshold: Optional[float] = None,
    customer_ltv_loss: float = Query(CUSTOMER_LTV_LOSS_DEFAULT, ge=0, le=10_000_000),
    manual_review_cost: float = Query(MANUAL_REVIEW_COST_DEFAULT, ge=0, le=10_000_000),
    _: User = Depends(can_simulate),
):
    loaded_model = get_model()
    if threshold is None:
        threshold = loaded_model.flag_threshold
    if not (0.0 <= threshold <= 1.0):
        raise HTTPException(status_code=400, detail="threshold must be between 0 and 1")
    return simulate_policy(threshold, customer_ltv_loss, manual_review_cost,
                           avg_return_item_value=loaded_model.avg_return_item_value)


@router.post("/whatif")
def whatif_simulation(payload: ReturnRequestIn, user: User = Depends(can_simulate)):
    """Scores a hypothetical return WITHOUT persisting anything."""
    loaded_model = get_model()
    record = payload.model_dump()
    return score_return_request(record, loaded_model, db=None, actor=user.email, persist=False)
