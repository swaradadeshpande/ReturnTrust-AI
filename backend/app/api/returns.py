from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.storage.db import get_db
from app.ml.model_loader import get_model
from app.schemas.schemas import ReturnRequestIn
from app.services.scoring_service import score_return_request
from app.models.db_models import ReturnRequest, RiskAssessment

router = APIRouter(prefix="/api/returns", tags=["returns"])


@router.post("/score")
def score_return(payload: ReturnRequestIn, db: Session = Depends(get_db)):
    try:
        loaded_model = get_model()
        record = payload.model_dump()
        result = score_return_request(record, loaded_model, db, actor="api", persist=True)
        return result
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "safe_default_decision": "REQUIRE_INSPECTION_PROOF",
                "note": "Scoring failed; defaulting to manual friction rather than silent approval or auto-reject.",
            },
        )


@router.get("")
def list_returns(limit: int = 50, db: Session = Depends(get_db)):
    rows = (
        db.query(ReturnRequest, RiskAssessment)
        .join(RiskAssessment, RiskAssessment.return_id == ReturnRequest.return_id)
        .order_by(ReturnRequest.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "return_id": rr.return_id,
            "customer_id": rr.customer_id,
            "product_category": rr.product_category,
            "order_value": rr.order_value,
            "risk_score": a.risk_score,
            "decision": a.decision,
            "created_at": rr.created_at.isoformat(),
        }
        for rr, a in rows
    ]


@router.get("/{return_id}")
def get_return(return_id: str, db: Session = Depends(get_db)):
    rr = db.query(ReturnRequest).filter_by(return_id=return_id).first()
    if not rr:
        raise HTTPException(status_code=404, detail="return_id not found")
    assessment = (
        db.query(RiskAssessment)
        .filter_by(return_id=return_id)
        .order_by(RiskAssessment.created_at.desc())
        .first()
    )
    return {
        "return_id": rr.return_id,
        "customer_id": rr.customer_id,
        "order_id": rr.order_id,
        "product_category": rr.product_category,
        "order_value": rr.order_value,
        "payment_mode": rr.payment_mode,
        "return_reason": rr.return_reason,
        "risk_score": assessment.risk_score if assessment else None,
        "decision": assessment.decision if assessment else None,
    }
