from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.dependencies import require_permission
from app.auth.permissions import ROLE_LABELS, permissions_for
from app.models.db_models import ALL_ROLES, User
from app.schemas.schemas import PasswordResetIn, UserCreateIn, UserOut, UserUpdateIn
from app.services import user_service
from app.storage.db import get_db

router = APIRouter(prefix="/api/users", tags=["users"])

admin_only = require_permission("users:manage")


@router.get("", response_model=list[UserOut])
def list_users(_: User = Depends(admin_only), db: Session = Depends(get_db)):
    return [user_service.user_to_dict(u) for u in user_service.list_users(db)]


@router.get("/roles")
def list_roles(_: User = Depends(admin_only)):
    return [{"role": r, "label": ROLE_LABELS[r], "permissions": permissions_for(r)} for r in ALL_ROLES]


@router.post("", response_model=UserOut, status_code=201)
def create_user(payload: UserCreateIn, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    try:
        user = user_service.create_user(db, payload.email, payload.full_name, payload.password, payload.role, actor=actor.email)
    except user_service.EmailTaken as e:
        raise HTTPException(status_code=409, detail=str(e))
    except user_service.UserError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return user_service.user_to_dict(user)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(user_id: int, payload: UserUpdateIn, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    try:
        user = user_service.update_user(db, user_id, actor, payload.full_name, payload.role, payload.is_active)
    except user_service.UserNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    except user_service.UserError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return user_service.user_to_dict(user)


@router.post("/{user_id}/reset-password")
def reset_password(user_id: int, payload: PasswordResetIn, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    try:
        user_service.reset_password(db, user_id, payload.new_password, actor)
    except user_service.UserNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    except user_service.UserError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "password_reset"}
