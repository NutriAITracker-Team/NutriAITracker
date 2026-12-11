from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse
from app.services.auth import authenticate_user, refresh_session, register_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    return register_user(db, data)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    return authenticate_user(db, data)


@router.post("/refresh", response_model=TokenResponse)
def refresh(data: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    return refresh_session(db, data.refresh_token)


@router.post("/logout", status_code=204)
def logout(current_user: User = Depends(get_current_user)) -> Response:
    # JWT stateless: клиент просто удаляет токены. Эндпоинт нужен,
    # чтобы мобильное приложение могло явно завершить сессию.
    return Response(status_code=204)
