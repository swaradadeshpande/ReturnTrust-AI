from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.storage.db import get_db
from app.services import case_service

router = APIRouter(prefix="/api/cases", tags=["cases"])


@router.get("")
def list_cases(status: Optional[str] = None, limit: int = 50, db: Session = Depends(get_db)):
    return case_service.list_cases(db, status=status, limit=limit)


@router.get("/{case_id}")
def get_case(case_id: str, db: Session = Depends(get_db)):
    detail = case_service.get_case_detail(db, case_id)
    if not detail:
        raise HTTPException(status_code=404, detail="case not found")
    return detail
