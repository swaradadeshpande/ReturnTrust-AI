from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.models.db_models import User
from app.schemas.schemas import AssignCaseIn
from app.services import case_service
from app.storage.db import get_db

router = APIRouter(prefix="/api/cases", tags=["cases"])


@router.get("")
def list_cases(status: Optional[str] = None, limit: int = Query(50, ge=1, le=500),
               _: User = Depends(require_permission("cases:read")), db: Session = Depends(get_db)):
    return case_service.list_cases(db, status=status, limit=limit)


@router.get("/{case_id}")
def get_case(case_id: str, _: User = Depends(require_permission("cases:read")), db: Session = Depends(get_db)):
    detail = case_service.get_case_detail(db, case_id)
    if not detail:
        raise HTTPException(status_code=404, detail="case not found")
    return detail


@router.post("/{case_id}/assign")
def assign_case(case_id: str, payload: AssignCaseIn, user: User = Depends(require_permission("cases:assign")),
                db: Session = Depends(get_db)):
    try:
        return case_service.assign_case(db, case_id, user, payload.assignee_email)
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except (case_service.CaseAlreadyResolved, case_service.InvalidAssignee) as e:
        raise HTTPException(status_code=400, detail=str(e))
