"""Shared authentication, RBAC, and service dependencies."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.db.session import get_db
from app.ml.predictor import ModelPredictor
from app.models.user import User
from app.services.analysis_service import AnalysisService

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate caller via Bearer JWT and load active user."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    # Read the authenticated user in a short-lived session so the request session
    # does not hold an open SQLite SHARED snapshot before write handlers begin.
    with Session(bind=db.get_bind(), expire_on_commit=False) as auth_db:
        user = auth_db.get(User, user_id)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account inactive or missing",
                headers={"WWW-Authenticate": "Bearer"},
            )
        auth_db.expunge(user)
    return db.merge(user, load=False)


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Enforce server-side role-based access control."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for this operation",
            )
        return current_user

    return _checker


def get_analysis_service(request: Request) -> AnalysisService:
    """Return app-scoped AnalysisService holding the preloaded ModelPredictor."""
    service: AnalysisService | None = getattr(request.app.state, "analysis_service", None)
    if service is None:
        settings = get_settings()
        predictor = ModelPredictor(Path(settings.model_artifacts_dir))
        service = AnalysisService(predictor=predictor)
        request.app.state.analysis_service = service
    return service
