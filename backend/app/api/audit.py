from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.storage.db import get_db
from app.services.audit_service import get_recent_events

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("")
def audit_log(limit: int = 100, db: Session = Depends(get_db)):
    return {"events": get_recent_events(db, limit=limit)}
