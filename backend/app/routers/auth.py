"""Authentication & user account endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import security
from app.core.deps import CurrentUser, DbSession, rate_limit_dependency
from app.db import models
from app.schemas.common import MessageResponse, Token
from app.schemas.user import UserCreate, UserLogin, UserOut, UserUpdate

router = APIRouter(prefix="/auth", tags=["auth"])


def _get_user_by_email(db: Session, email: str) -> models.User | None:
    return db.execute(
        select(models.User).where(models.User.email == email)
    ).scalar_one_or_none()


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_dependency)],
)
def register(payload: UserCreate, db: DbSession):
    existing = _get_user_by_email(db, payload.email)
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    user = models.User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=security.hash_password(payload.password),
        is_active=True,
        is_superuser=False,
        preferences={"theme": "dark", "model": "mock-model", "enable_memory": True},
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token, dependencies=[Depends(rate_limit_dependency)])
def login(payload: UserLogin, db: DbSession):
    user = _get_user_by_email(db, payload.email)
    if not user or not security.verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")
    token = security.create_access_token(user.id)
    return Token(access_token=token)


@router.post("/token", response_model=Token, include_in_schema=False)
def login_form(db: DbSession, form_data: OAuth2PasswordRequestForm = Depends()):
    # Provided for Swagger UI convenience; mirrors /auth/login.
    user = _get_user_by_email(db, form_data.username)
    if not user or not security.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    return Token(access_token=security.create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def read_me(user: CurrentUser):
    return user


@router.patch("/me", response_model=UserOut)
def update_me(payload: UserUpdate, user: CurrentUser, db: DbSession):
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.preferences is not None:
        user.preferences = {**user.preferences, **payload.preferences}
    db.commit()
    db.refresh(user)
    return user


@router.post("/logout", response_model=MessageResponse)
def logout():
    # JWT is stateless; clients discard the token. Reserved for future revocation.
    return MessageResponse(detail="Logged out successfully.")
