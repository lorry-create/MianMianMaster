from datetime import timedelta
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from src.core import security
from src.core.audit import log_audit
from src.core.config import settings
from src.schemas.user import Token, UserCreate, UserUpdate, User
from src.api.deps import get_db, get_current_active_user
from src.models.user import User as UserModel

router = APIRouter()


@router.post("/login", response_model=Token)
def login_access_token(
    request: Request,
    db: Session = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> Any:
    identifier = form_data.username.strip()
    user = (
        db.query(UserModel)
        .filter((UserModel.username == identifier) | (UserModel.email == identifier))
        .first()
    )
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="账号或密码错误")
    elif not user.is_active:
        raise HTTPException(status_code=400, detail="账号已被停用")
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    log_audit(db, action="login", resource="auth", user_id=user.id, request=request, details={"username": user.username})
    return {
        "access_token": security.create_access_token(
            user.username, expires_delta=access_token_expires
        ),
        "token_type": "bearer",
    }


@router.post("/register", response_model=User)
def register_user(
    *,
    request: Request,
    db: Session = Depends(get_db),
    user_in: UserCreate,
) -> Any:
    existing_username = db.query(UserModel).filter(UserModel.username == user_in.username).first()
    if existing_username:
        raise HTTPException(status_code=400, detail="该用户名已被注册")
    existing_email = db.query(UserModel).filter(UserModel.email == user_in.email).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="该邮箱已被注册")

    user_obj = UserModel(
        email=user_in.email,
        username=user_in.username,
        hashed_password=security.get_password_hash(user_in.password),
        name=user_in.name or user_in.username,
        avatar=user_in.avatar or "",
        skills=user_in.skills or [],
    )
    db.add(user_obj)
    db.commit()
    db.refresh(user_obj)
    log_audit(db, action="register", resource="auth", user_id=user_obj.id, request=request, details={"username": user_obj.username})
    return user_obj


@router.get("/me", response_model=User)
def read_users_me(
    current_user: UserModel = Depends(get_current_active_user),
) -> Any:
    return current_user


@router.put("/me", response_model=User)
def update_users_me(
    *,
    request: Request,
    db: Session = Depends(get_db),
    user_in: UserUpdate,
    current_user: UserModel = Depends(get_current_active_user),
) -> Any:
    update_data = user_in.model_dump(exclude_unset=True)
    if "email" in update_data and update_data["email"] != current_user.email:
        dup = db.query(UserModel).filter(UserModel.email == update_data["email"], UserModel.id != current_user.id).first()
        if dup:
            raise HTTPException(status_code=400, detail="该邮箱已被其他用户使用")
    for field, value in update_data.items():
        setattr(current_user, field, value)
    db.add(current_user)
    db.commit()
    db.refresh(current_user)
    log_audit(db, action="update_profile", resource="user", user_id=current_user.id, request=request, details={"fields": list(update_data.keys())})
    return current_user
