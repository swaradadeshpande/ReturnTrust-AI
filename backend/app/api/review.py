from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.models.db_models import User
from app.schemas.schemas import FeedbackIn, ReviewDecisionIn
from app.services import case_service
from app.storage.db import get_db

router = APIRouter(prefix="/api/review", tags=["review"])
can_decide = require_permission("review:decide")


@router.post("/{case_id}")
def submit_review(case_id: str, payload: ReviewDecisionIn, user: User = Depends(can_decide),
                  db: Session = Depends(get_db)):
    # The reviewer identity is ALWAYS the authenticated user; any `reviewer`
    # value in the payload is ignored so decisions cannot be attributed to
    # someone else.
    try:
        return case_service.submit_review_decision(
            db, case_id, payload.reviewer_decision, payload.reviewer_notes,
            reviewer=user.email, actor=user.email,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{case_id}/feedback")
def submit_feedback(case_id: str, payload: FeedbackIn, user: User = Depends(can_decide),
                    db: Session = Depends(get_db)):
    try:
        return case_service.submit_feedback(db, case_id, payload.actual_outcome, actor=user.email)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
