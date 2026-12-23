from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.storage.db import get_db
from app.services import network_service

router = APIRouter(prefix="/api/network", tags=["network"])


@router.get("")
def network_overview(db: Session = Depends(get_db)):
    clusters = network_service.get_network_overview(db)
    return {"clusters": clusters, "cluster_count": len(clusters)}


@router.get("/{customer_id}")
def related_accounts(customer_id: str, db: Session = Depends(get_db)):
    return network_service.get_related_accounts(db, customer_id)
