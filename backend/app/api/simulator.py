from fastapi import APIRouter, HTTPException

from app.config import CUSTOMER_LTV_LOSS_DEFAULT, MANUAL_REVIEW_COST_DEFAULT
from app.schemas.schemas import ReturnRequestIn
from app.services.simulator_service import simulate_policy
from app.services.scoring_service import score_return_request
from app.ml.model_loader import get_model

router = APIRouter(prefix="/api/simulator", tags=["simulator"])


@router.get("/policy")
def policy_simulation(
    threshold: float = None,
    customer_ltv_loss: float = CUSTOMER_LTV_LOSS_DEFAULT,
    manual_review_cost: float = MANUAL_REVIEW_COST_DEFAULT,
):
    loaded_model = get_model()
    if threshold is None:
        threshold = loaded_model.flag_threshold
    if not (0.0 <= threshold <= 1.0):
        raise HTTPException(status_code=400, detail="threshold must be between 0 and 1")
    return simulate_policy(threshold, customer_ltv_loss, manual_review_cost)


@router.post("/whatif")
def whatif_simulation(payload: ReturnRequestIn):
    """Scores a hypothetical return WITHOUT persisting anything -- Feature I."""
    loaded_model = get_model()
    record = payload.model_dump()
    result = score_return_request(record, loaded_model, db=None, actor="whatif", persist=False)
    return result
