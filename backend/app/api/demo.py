from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.ml.model_loader import get_model
from app.models.db_models import User
from app.services import demo_service
from app.storage.db import get_db

router = APIRouter(prefix="/api/demo", tags=["demo"])
can_demo = require_permission("demo:use")


@router.get("/sample-return")
def sample_return(kind: Literal["random", "abuse", "legit"] = "random", _: User = Depends(can_demo)):
    """A random row from the synthetic dataset, shaped like a return request,
    for pre-filling the assessment form."""
    return demo_service.sample_return(kind)


@router.post("/seed")
def seed(n: int = Query(10, ge=1, le=100), user: User = Depends(can_demo), db: Session = Depends(get_db)):
    """Scores `n` synthetic dataset rows through the normal pipeline (persisted,
    audited) so a fresh install has something to look at."""
    return demo_service.seed_batch(db, get_model(), n, actor=user.email)
