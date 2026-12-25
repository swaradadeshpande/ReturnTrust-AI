from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.models.db_models import ReturnRequest, User
from app.services import pattern_service
from app.storage.db import get_db

router = APIRouter(prefix="/api/patterns", tags=["patterns"])


@router.get("/{customer_id}")
def get_patterns(customer_id: str, _: User = Depends(require_permission("intel:read")), db: Session = Depends(get_db)):
    latest = (
        db.query(ReturnRequest)
        .filter_by(customer_id=customer_id)
        .order_by(ReturnRequest.created_at.desc())
        .first()
    )
    if not latest:
        raise HTTPException(status_code=404, detail="No return requests found for this customer")

    current_record = {
        "return_reason": latest.return_reason,
        "device_id_user_count": latest.device_id_user_count,
        "product_category": latest.product_category,
    }
    patterns = pattern_service.detect_patterns(db, customer_id, current_record)
    return {"customer_id": customer_id, "patterns": patterns}
