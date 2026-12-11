from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import DailyEntry, Goal, Profile, User
from app.schemas import DailyNormOut, GoalShort, ProfileOut, ProfilePatch, ProfileUpsert
from app.services.nutrition import (
    calculate_norm,
    is_profile_complete,
    missing_profile_fields,
    today_local,
)


def get_profile(db: Session, user: User) -> Profile | None:
    return db.scalar(select(Profile).where(Profile.user_id == user.id))


def get_profile_or_404(db: Session, user: User) -> Profile:
    profile = get_profile(db, user)
    if profile is None:
        raise AppError("PROFILE_NOT_FOUND", "Профиль ещё не заполнен", 404)
    return profile


def resolve_goal(db: Session, code: str) -> Goal:
    goal = db.scalar(select(Goal).where(Goal.code == code, Goal.is_active.is_(True)))
    if goal is None:
        raise AppError("GOAL_NOT_FOUND", "Цель не найдена", 404, "goal_code")
    return goal


def profile_goal_and_norm(db: Session, profile: Profile) -> tuple[Goal | None, dict | None]:
    if profile.goal_id is None:
        return None, None
    goal = db.get(Goal, profile.goal_id)
    if goal is None:
        return None, None
    return goal, calculate_norm(profile, goal)


def build_profile_out(db: Session, profile: Profile) -> ProfileOut:
    goal, norm = profile_goal_and_norm(db, profile)
    return ProfileOut(
        user_id=profile.user_id,
        age=profile.age,
        height_cm=float(profile.height_cm),
        weight_kg=float(profile.weight_kg),
        sex=profile.sex,
        lifestyle=profile.lifestyle,
        goal=GoalShort(id=goal.id, code=goal.code, title_ru=goal.title_ru) if goal else None,
        target_weight_kg=float(profile.target_weight_kg) if profile.target_weight_kg is not None else None,
        daily_norm=DailyNormOut(**norm) if norm else None,
        is_complete=is_profile_complete(profile),
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


def recalculate_today_entry_norm(db: Session, profile: Profile) -> None:
    if not is_profile_complete(profile):
        return
    goal = db.get(Goal, profile.goal_id)
    if goal is None:
        return
    norm = calculate_norm(profile, goal)
    db.execute(
        update(DailyEntry)
        .where(DailyEntry.user_id == profile.user_id, DailyEntry.entry_date == today_local())
        .values(
            norm_calories=norm["calories"],
            norm_protein_g=norm["protein_g"],
            norm_fat_g=norm["fat_g"],
            norm_carbs_g=norm["carbs_g"],
        )
    )
    db.commit()


def upsert_profile(db: Session, user: User, data: ProfileUpsert) -> Profile:
    profile = get_profile(db, user)
    if profile is None:
        profile = Profile(user_id=user.id)
        db.add(profile)

    profile.age = data.age
    profile.height_cm = data.height_cm
    profile.weight_kg = data.weight_kg
    profile.sex = data.sex
    profile.lifestyle = data.lifestyle
    profile.target_weight_kg = data.target_weight_kg

    if "goal_code" in data.model_fields_set:
        profile.goal_id = resolve_goal(db, data.goal_code).id if data.goal_code else None

    db.commit()
    db.refresh(profile)
    recalculate_today_entry_norm(db, profile)
    db.refresh(profile)
    return profile


def patch_profile(db: Session, user: User, data: ProfilePatch) -> Profile:
    profile = get_profile_or_404(db, user)
    fields = data.model_dump(exclude_unset=True)

    for field, value in fields.items():
        if field == "goal_code":
            profile.goal_id = resolve_goal(db, value).id if value else None
        else:
            setattr(profile, field, value)

    db.commit()
    db.refresh(profile)
    recalculate_today_entry_norm(db, profile)
    db.refresh(profile)
    return profile


def set_goal(db: Session, user: User, goal_code: str) -> Profile:
    profile = get_profile_or_404(db, user)
    profile.goal_id = resolve_goal(db, goal_code).id
    db.commit()
    db.refresh(profile)
    recalculate_today_entry_norm(db, profile)
    db.refresh(profile)
    return profile


def clear_goal(db: Session, user: User) -> Profile:
    profile = get_profile_or_404(db, user)
    profile.goal_id = None
    db.commit()
    db.refresh(profile)
    return profile


def norm_response(db: Session, user: User):
    profile = get_profile_or_404(db, user)
    if profile.goal_id is None:
        raise AppError(
            "PROFILE_INCOMPLETE",
            "Заполните профиль и выберите цель",
            409,
            details={"missing": missing_profile_fields(profile)},
        )
    goal, norm = profile_goal_and_norm(db, profile)
    if goal is None or norm is None:
        raise AppError("PROFILE_INCOMPLETE", "Не удалось рассчитать норму", 409)
    return norm
