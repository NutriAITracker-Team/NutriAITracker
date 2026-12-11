from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import UserMe
from app.services.nutrition import is_profile_complete
from app.services.profile import get_profile

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserMe)
def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> UserMe:
    profile = get_profile(db, current_user)
    return UserMe(
        id=current_user.id,
        email=current_user.email,
        role=current_user.role,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        last_login_at=current_user.last_login_at,
        profile_complete=is_profile_complete(profile),
    )
