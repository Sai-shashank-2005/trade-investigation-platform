"""Authentication and user management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import get_settings
from app.core.rate_limit import extract_client_ip, login_rate_limiter
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserCreateRequest, UserResponse
from app.services.auth_service import (
    AuthError,
    ConflictError,
    authenticate_user,
    create_user,
    list_users,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate with username and password to receive a JWT access token."""
    settings = get_settings()
    if settings.login_rate_limit_enabled:
        client_ip = extract_client_ip(
            request, trust_proxy_headers=settings.trust_proxy_headers
        )
        retry_after = login_rate_limiter.check_and_record(
            client_ip=client_ip,
            username=payload.username,
            window_seconds=settings.login_rate_limit_window_seconds,
            ip_max_attempts=settings.login_rate_limit_ip_max_attempts,
            username_max_attempts=settings.login_rate_limit_username_max_attempts,
        )
        if retry_after is not None:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many authentication attempts. Please retry later.",
                headers={"Retry-After": str(retry_after)},
            )

    try:
        token, user = authenticate_user(db, payload.username, payload.password)
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    return TokenResponse(
        access_token=token,
        expires_in=settings.jwt_expire_minutes * 60,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Return authenticated user profile."""
    return UserResponse.model_validate(current_user)


@router.get("/users", response_model=list[UserResponse])
def get_users(
    _user: User = Depends(require_roles("analyst", "admin")),
    db: Session = Depends(get_db),
) -> list[UserResponse]:
    """List users for investigation assignment or administration."""
    return [UserResponse.model_validate(u) for u in list_users(db)]


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: UserCreateRequest,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Create a new user (admin only)."""
    try:
        user = create_user(
            db,
            username=payload.username,
            email=payload.email,
            password=payload.password,
            role=payload.role,
            actor=admin_user,
        )
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return UserResponse.model_validate(user)
