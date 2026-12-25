from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.ml.model_loader import get_model
from app.models.db_models import User
from app.schemas.schemas import ReturnRequestIn
from app.services import return_service
from app.services.scoring_service import score_return_request
from app.storage.db import get_db

router = APIRouter(prefix="/api/returns", tags=["returns"])


@router.post("/score")
def score_return(payload: ReturnRequestIn, user: User = Depends(require_permission("returns:score")),
                 db: Session = Depends(get_db)):
    try:
        loaded_model = get_model()
        record = payload.model_dump()
        return score_return_request(record, loaded_model, db, actor=user.email, persist=True)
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
def list_returns(
    response: Response,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    decision: Optional[str] = None,
    customer_id: Optional[str] = None,
    min_score: Optional[float] = Query(None, ge=0, le=100),
    max_score: Optional[float] = Query(None, ge=0, le=100),
    search: Optional[str] = Query(None, max_length=100),
    _: User = Depends(require_permission("returns:read")),
    db: Session = Depends(get_db),
):
    """Array of returns (unchanged shape); the total match count is in the
    `X-Total-Count` response header so the UI can paginate."""
    items, total = return_service.list_returns(
        db, limit=limit, offset=offset, decision=decision, customer_id=customer_id,
        min_score=min_score, max_score=max_score, search=search,
    )
    response.headers["X-Total-Count"] = str(total)
    return items


@router.get("/{return_id}")
def get_return(return_id: str, _: User = Depends(require_permission("returns:read")), db: Session = Depends(get_db)):
    item = return_service.get_return(db, return_id)
    if not item:
        raise HTTPException(status_code=404, detail="return_id not found")
    return item
