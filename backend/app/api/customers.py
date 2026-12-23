from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.storage.db import get_db
from app.services import trust_service

router = APIRouter(prefix="/api/customers", tags=["customers"])


@router.get("/{customer_id}")
def get_customer_profile(customer_id: str, db: Session = Depends(get_db)):
    profile = trust_service.get_trust_profile(db, customer_id)
    if not profile:
        raise HTTPException(status_code=404, detail="No scored returns found for this customer")
    return profile


@router.get("/{customer_id}/timeline")
def get_customer_timeline(customer_id: str, db: Session = Depends(get_db)):
    timeline = trust_service.get_timeline(db, customer_id)
    if not timeline:
        raise HTTPException(status_code=404, detail="No scored returns found for this customer")
    return {"customer_id": customer_id, "timeline": timeline}
