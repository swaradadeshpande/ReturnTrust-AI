from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.models.db_models import User
from app.services import audit_service
from app.storage.db import get_db

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("")
def audit_log(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    event_type: Optional[str] = Query(None, max_length=64),
    actor: Optional[str] = Query(None, max_length=255),
    case_id: Optional[str] = Query(None, max_length=64),
    search: Optional[str] = Query(None, max_length=100),
    _: User = Depends(require_permission("audit:read")),
    db: Session = Depends(get_db),
):
    return {
        "events": audit_service.get_recent_events(db, limit=limit, offset=offset, event_type=event_type,
                                                  actor=actor, case_id=case_id, search=search),
        "total": audit_service.count_events(db, event_type=event_type, actor=actor, case_id=case_id, search=search),
        "available_event_types": audit_service.distinct_event_types(db),
        "available_actors": audit_service.distinct_actors(db),
    }
