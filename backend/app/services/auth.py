import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    is_token_revoked,
    verify_password,
)
from app.models import User
from app.schemas import LoginRequest, RegisterRequest, TokenResponse, UserShort


def _token_response(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user),
        refresh_token=create_refresh_token(user),
        token_type="bearer",
        expires_in=settings.access_token_minutes * 60,
        user=UserShort(
            id=user.id,
            email=user.email,
            role=user.role,
            created_at=user.created_at,
        ),
    )


def register_user(db: Session, data: RegisterRequest) -> TokenResponse:
    existing = db.scalar(select(User).where(User.email == str(data.email)))
    if existing:
        raise AppError("EMAIL_ALREADY_EXISTS", "Пользователь с таким Email уже зарегистрирован", 409, "email")

    user = User(
        email=str(data.email).lower(),
        password_hash=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError("EMAIL_ALREADY_EXISTS", "Пользователь с таким Email уже зарегистрирован", 409, "email") from exc

    db.refresh(user)
    return _token_response(user)


def authenticate_user(db: Session, data: LoginRequest) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    now = datetime.now(timezone.utc)

    if user is None:
        raise AppError("INVALID_CREDENTIALS", "Неверный логин или пароль", 401)

    if not user.is_active:
        raise AppError("ACCOUNT_DISABLED", "Аккаунт отключён", 403)

    if user.locked_until and user.locked_until > now:
        minutes = max(1, int((user.locked_until - now).total_seconds() // 60) + 1)
        raise AppError(
            "ACCOUNT_LOCKED",
            f"Слишком много неудачных попыток. Попробуйте через {minutes} мин.",
            423,
        )

    if not verify_password(data.password, user.password_hash):
        user.failed_login_attempts = int(user.failed_login_attempts or 0) + 1
        if user.failed_login_attempts >= settings.login_max_attempts:
            user.locked_until = now + timedelta(minutes=settings.login_lock_minutes)
            db.commit()
            raise AppError(
                "ACCOUNT_LOCKED",
                f"Аккаунт заблокирован на {settings.login_lock_minutes} минут",
                423,
            )
        db.commit()
        raise AppError("INVALID_CREDENTIALS", "Неверный логин или пароль", 401)

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    db.commit()
    db.refresh(user)
    return _token_response(user)


def refresh_session(db: Session, refresh_token: str) -> TokenResponse:
    payload = decode_token(refresh_token, "refresh")
    try:
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, TypeError) as exc:
        raise AppError("TOKEN_INVALID", "Неверный токен", 401) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError("TOKEN_INVALID", "Пользователь не найден или отключён", 401)
    if is_token_revoked(payload.get("iat"), user.tokens_valid_after):
        raise AppError("TOKEN_INVALID", "Сессия завершена, войдите заново", 401)
    return _token_response(user)


def logout_user(db: Session, user: User) -> None:
    user.tokens_valid_after = datetime.now(timezone.utc)
    db.commit()
