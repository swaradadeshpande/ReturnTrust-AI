from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.models.db_models import User
from app.services import trust_service
from app.storage.db import get_db

router = APIRouter(prefix="/api/customers", tags=["customers"])
can_read = require_permission("customers:read")


@router.get("")
def list_customers(
    search: Optional[str] = Query(None, max_length=64),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    _: User = Depends(can_read),
    db: Session = Depends(get_db),
):
    return trust_service.list_customers(db, search=search, limit=limit, offset=offset)


@router.get("/{customer_id}")
def get_customer_profile(customer_id: str, _: User = Depends(can_read), db: Session = Depends(get_db)):
    profile = trust_service.get_trust_profile(db, customer_id)
    if not profile:
        raise HTTPException(status_code=404, detail="No scored returns found for this customer")
    return profile


@router.get("/{customer_id}/timeline")
def get_customer_timeline(customer_id: str, _: User = Depends(can_read), db: Session = Depends(get_db)):
    timeline = trust_service.get_timeline(db, customer_id)
    if not timeline:
        raise HTTPException(status_code=404, detail="No scored returns found for this customer")
    return {"customer_id": customer_id, "timeline": timeline}
