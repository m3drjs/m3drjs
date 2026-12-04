"""Shared FastAPI dependencies: auth, DB session, rate limiting."""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core import security
from app.core.ratelimit import rate_limit_dependency  # noqa: F401 (re-export)
from app.db import models
from app.db.session import get_db

_bearer = HTTPBearer(auto_error=False)

# Reusable dependencies
DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: DbSession,
) -> models.User:
    credentials_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if creds is None or not creds.credentials:
        raise credentials_exc
    payload = security.decode_access_token(creds.credentials)
    if payload is None or "sub" not in payload:
        raise credentials_exc
    try:
        user_id = int(payload["sub"])
    except (ValueError, KeyError):
        raise credentials_exc
    user = db.get(models.User, user_id)
    if user is None or not user.is_active:
        raise credentials_exc
    return user


CurrentUser = Annotated[models.User, Depends(get_current_user)]


def require_superuser(user: CurrentUser) -> models.User:
    if not user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient privileges"
        )
    return user


SuperuserUser = Annotated[models.User, Depends(require_superuser)]
