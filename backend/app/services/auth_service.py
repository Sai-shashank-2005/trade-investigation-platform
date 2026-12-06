"""Authentication, user management, and bootstrap seeding service."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.services.audit_service import record_audit_event


class AuthError(Exception):
    """Raised on authentication failure."""


class ConflictError(Exception):
    """Raised when username or email already exists."""


_DUMMY_PASSWORD_HASH = hash_password("Sentinel-Constant-Time-Dummy-Check")


def authenticate_user(db: Session, username: str, password: str) -> tuple[str, User]:
    """Verify credentials and return (jwt_token, user)."""
    user = db.scalar(select(User).where(User.username == username.strip()))
    candidate_hash = user.hashed_password if user else _DUMMY_PASSWORD_HASH
    password_ok = verify_password(password, candidate_hash)
    if not user or not user.is_active or not password_ok:
        raise AuthError("Invalid username or password")
    token = create_access_token(user_id=user.id, username=user.username, role=user.role)
    record_audit_event(db, user, "USER_LOGIN", "user", str(user.id), {"role": user.role})
    db.commit()
    return token, user


def create_user(
    db: Session,
    username: str,
    email: str,
    password: str,
    role: str,
    actor: User | None = None,
) -> User:
    """Create a new user with hashed password."""
    user = User(
        username=username.strip(),
        email=email.strip().lower(),
        hashed_password=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("Username or email already exists") from exc

    record_audit_event(
        db,
        actor,
        "USER_CREATED",
        "user",
        str(user.id),
        {"username": user.username, "role": user.role},
    )
    db.commit()
    db.refresh(user)
    return user


def list_users(db: Session) -> list[User]:
    """List all registered users ordered by id."""
    return list(db.scalars(select(User).order_by(User.id)).all())


def seed_bootstrap_users(db: Session) -> None:
    """Seed initial viewer/analyst/admin accounts if SEED_DEFAULT_USERS is enabled."""
    settings = get_settings()
    if not settings.seed_default_users:
        return

    seeds = [
        ("admin", "admin@tradesentinel.local", settings.bootstrap_admin_password, "admin"),
        ("analyst", "analyst@tradesentinel.local", settings.bootstrap_analyst_password, "analyst"),
        ("viewer", "viewer@tradesentinel.local", settings.bootstrap_viewer_password, "viewer"),
    ]
    created_any = False
    for username, email, password, role in seeds:
        existing = db.scalar(select(User).where(User.username == username))
        if existing is None:
            db.add(
                User(
                    username=username,
                    email=email,
                    hashed_password=hash_password(password),
                    role=role,
                    is_active=True,
                )
            )
            created_any = True
    if created_any:
        db.commit()
