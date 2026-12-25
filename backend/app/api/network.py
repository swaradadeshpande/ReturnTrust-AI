from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.models.db_models import User
from app.services import network_service
from app.storage.db import get_db

router = APIRouter(prefix="/api/network", tags=["network"])
can_read = require_permission("intel:read")


@router.get("")
def network_overview(_: User = Depends(can_read), db: Session = Depends(get_db)):
    clusters = network_service.get_network_overview(db)
    return {"clusters": clusters, "cluster_count": len(clusters)}


@router.get("/{customer_id}")
def related_accounts(customer_id: str, _: User = Depends(can_read), db: Session = Depends(get_db)):
    return network_service.get_related_accounts(db, customer_id)
