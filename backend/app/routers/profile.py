from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import GoalUpdate, NormResponse, ProfileOut, ProfilePatch, ProfileUpsert
from app.services.nutrition import now_local
from app.services.profile import (
    build_profile_out,
    clear_goal,
    get_profile_or_404,
    norm_response,
    patch_profile,
    set_goal,
    upsert_profile,
)

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileOut)
def get_current_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileOut:
    profile = get_profile_or_404(db, current_user)
    return build_profile_out(db, profile)


@router.put("", response_model=ProfileOut)
def create_or_replace_profile(
    data: ProfileUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileOut:
    profile = upsert_profile(db, current_user, data)
    return build_profile_out(db, profile)


@router.patch("", response_model=ProfileOut)
def update_profile(
    data: ProfilePatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileOut:
    profile = patch_profile(db, current_user, data)
    return build_profile_out(db, profile)


@router.get("/norm", response_model=NormResponse)
def get_daily_norm(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NormResponse:
    norm = norm_response(db, current_user)
    return NormResponse(**norm, calculated_at=now_local())


@router.put("/goal", response_model=ProfileOut)
def update_goal(
    data: GoalUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileOut:
    profile = set_goal(db, current_user, data.goal_code)
    return build_profile_out(db, profile)


@router.delete("/goal", response_model=ProfileOut)
def remove_goal(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileOut:
    profile = clear_goal(db, current_user)
    return build_profile_out(db, profile)
