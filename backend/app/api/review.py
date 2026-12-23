from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.storage.db import get_db
from app.schemas.schemas import ReviewDecisionIn, FeedbackIn
from app.services import case_service

router = APIRouter(prefix="/api/review", tags=["review"])


@router.post("/{case_id}")
def submit_review(case_id: str, payload: ReviewDecisionIn, db: Session = Depends(get_db)):
    try:
        return case_service.submit_review_decision(
            db, case_id, payload.reviewer_decision, payload.reviewer_notes, payload.reviewer
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{case_id}/feedback")
def submit_feedback(case_id: str, payload: FeedbackIn, db: Session = Depends(get_db)):
    try:
        return case_service.submit_feedback(db, case_id, payload.actual_outcome)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
