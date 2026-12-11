import calendar as calendar_module
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.models import AIRecommendation, DailyEntry, Goal, Meal, User
from app.schemas import (
    BalanceOut,
    CalendarDay,
    CalendarOut,
    DailyEntryListItem,
    DailyEntryOut,
    DailySummaryOut,
    MealShort,
    NutritionValues,
    PulseOut,
    RecommendationShort,
    SnackInfo,
)
from app.services.nutrition import (
    apply_norm,
    calculate_norm,
    entry_balance,
    entry_norm,
    entry_totals,
    is_profile_complete,
    missing_profile_fields,
    today_local,
)
from app.services.profile import get_profile


def get_entry(db: Session, user: User, entry_date: date) -> DailyEntry | None:
    return db.scalar(
        select(DailyEntry)
        .where(DailyEntry.user_id == user.id, DailyEntry.entry_date == entry_date)
        .options(selectinload(DailyEntry.meals))
    )


def get_entry_or_404(db: Session, user: User, entry_date: date) -> DailyEntry:
    entry = get_entry(db, user, entry_date)
    if entry is None:
        raise AppError("ENTRY_NOT_FOUND", "Запись за эту дату не найдена", 404)
    return entry


def ensure_not_future(entry_date: date) -> None:
    if entry_date > today_local():
        raise AppError(
            "FUTURE_DATE",
            "Нельзя вносить данные за будущую дату",
            422,
            "entry_date",
        )


def get_or_create_entry(db: Session, user: User, entry_date: date) -> DailyEntry:
    ensure_not_future(entry_date)
    existing = get_entry(db, user, entry_date)
    if existing is not None:
        return existing

    profile = get_profile(db, user)
    if not is_profile_complete(profile):
        raise AppError(
            "PROFILE_INCOMPLETE",
            "Сначала заполните профиль и выберите цель",
            409,
            details={"missing": missing_profile_fields(profile)},
        )

    goal = db.get(Goal, profile.goal_id)
    norm = calculate_norm(profile, goal)
    entry = DailyEntry(user_id=user.id, entry_date=entry_date)
    apply_norm(entry, norm)
    db.add(entry)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = get_entry(db, user, entry_date)
        if existing is not None:
            return existing
        raise
    db.refresh(entry)
    return entry


def upsert_entry(db: Session, user: User, entry_date: date, data) -> DailyEntry:
    entry = get_or_create_entry(db, user, entry_date)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    db.commit()
    db.refresh(entry)
    return entry


def patch_entry(db: Session, user: User, entry_date: date, data) -> DailyEntry:
    entry = get_entry_or_404(db, user, entry_date)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    db.commit()
    db.refresh(entry)
    return entry


def is_filled(entry: DailyEntry) -> bool:
    has_metrics = any(
        value is not None
        for value in (
            entry.weight_kg,
            entry.steps,
            entry.pulse_avg,
            entry.pulse_min,
            entry.pulse_max,
            entry.wellbeing,
        )
    )
    return has_metrics or bool(entry.meals)


def latest_recommendation(db: Session, entry_id) -> AIRecommendation | None:
    return db.scalar(
        select(AIRecommendation)
        .where(AIRecommendation.daily_entry_id == entry_id)
        .order_by(AIRecommendation.created_at.desc())
        .limit(1)
    )


def meal_short(meal: Meal) -> MealShort:
    return MealShort(
        id=meal.id,
        meal_type=meal.meal_type,
        name=meal.name,
        portion_grams=float(meal.portion_grams) if meal.portion_grams is not None else None,
        calories=float(meal.calories) if meal.calories is not None else None,
        protein_g=float(meal.protein_g) if meal.protein_g is not None else None,
        fat_g=float(meal.fat_g) if meal.fat_g is not None else None,
        carbs_g=float(meal.carbs_g) if meal.carbs_g is not None else None,
        analysis_status=meal.analysis_status,
        is_corrected=meal.is_corrected,
    )


def build_entry_out(db: Session, entry: DailyEntry) -> DailyEntryOut:
    norm = entry_norm(entry)
    totals = entry_totals(entry)
    balance = entry_balance(entry)
    recommendation = latest_recommendation(db, entry.id)

    pulse = None
    if any(value is not None for value in (entry.pulse_avg, entry.pulse_min, entry.pulse_max)):
        pulse = PulseOut(avg=entry.pulse_avg, min=entry.pulse_min, max=entry.pulse_max)

    snack = None
    if norm is not None:
        snack = SnackInfo(
            allowed=totals["calories"] <= norm["calories"],
            remaining_calories=round(norm["calories"] - totals["calories"], 1),
        )

    return DailyEntryOut(
        id=entry.id,
        date=entry.entry_date,
        weight_kg=float(entry.weight_kg) if entry.weight_kg is not None else None,
        steps=entry.steps,
        pulse=pulse,
        wellbeing=entry.wellbeing,
        norm=NutritionValues(**norm) if norm else None,
        totals=NutritionValues(**totals),
        balance=BalanceOut(**balance) if balance else None,
        meals=[meal_short(meal) for meal in entry.meals],
        recommendation=RecommendationShort(
            id=recommendation.id,
            status=recommendation.status,
            created_at=recommendation.created_at,
        )
        if recommendation
        else None,
        snack=snack,
        created_at=entry.created_at,
        updated_at=entry.updated_at,
    )


def build_list_item(entry: DailyEntry) -> DailyEntryListItem:
    return DailyEntryListItem(
        date=entry.entry_date,
        is_filled=is_filled(entry),
        weight_kg=float(entry.weight_kg) if entry.weight_kg is not None else None,
        steps=entry.steps,
        total_calories=float(entry.total_calories or 0),
        norm_calories=float(entry.norm_calories) if entry.norm_calories is not None else None,
    )


def list_entries(db: Session, user: User, date_from: date, date_to: date) -> list[DailyEntry]:
    return list(
        db.scalars(
            select(DailyEntry)
            .where(
                DailyEntry.user_id == user.id,
                DailyEntry.entry_date >= date_from,
                DailyEntry.entry_date <= date_to,
            )
            .options(selectinload(DailyEntry.meals))
            .order_by(DailyEntry.entry_date.asc())
        ).all()
    )


def build_summary(entry: DailyEntry) -> DailySummaryOut:
    totals = entry_totals(entry)
    norm = entry_norm(entry)
    if norm is None:
        return DailySummaryOut(
            date=entry.entry_date,
            norm_calories=0.0,
            consumed_calories=totals["calories"],
            remaining_calories=0.0,
            consumed_percent=0.0,
            status="PROFILE_INCOMPLETE",
            snack_allowed=False,
        )

    consumed = totals["calories"]
    norm_calories = norm["calories"]
    remaining = round(norm_calories - consumed, 1)
    percent = round(consumed / norm_calories * 100, 1) if norm_calories > 0 else 0.0
    allowed = consumed <= norm_calories
    return DailySummaryOut(
        date=entry.entry_date,
        norm_calories=norm_calories,
        consumed_calories=consumed,
        remaining_calories=remaining,
        consumed_percent=percent,
        status="WITHIN_LIMIT" if allowed else "LIMIT_EXCEEDED",
        snack_allowed=allowed,
    )


def build_calendar(db: Session, user: User, year: int, month: int) -> CalendarOut:
    first_day = date(year, month, 1)
    last_day = date(year, month, calendar_module.monthrange(year, month)[1])
    entries = list_entries(db, user, first_day, last_day)
    by_date = {entry.entry_date: entry for entry in entries}

    days: list[CalendarDay] = []
    current = first_day
    while current <= last_day:
        entry = by_date.get(current)
        if entry is None:
            days.append(
                CalendarDay(
                    date=current,
                    is_filled=False,
                    has_meals=False,
                    total_calories=0.0,
                    norm_calories=None,
                )
            )
        else:
            days.append(
                CalendarDay(
                    date=current,
                    is_filled=is_filled(entry),
                    has_meals=bool(entry.meals),
                    weight_kg=float(entry.weight_kg) if entry.weight_kg is not None else None,
                    steps=entry.steps,
                    total_calories=float(entry.total_calories or 0),
                    norm_calories=float(entry.norm_calories) if entry.norm_calories is not None else None,
                )
            )
        current += timedelta(days=1)

    return CalendarOut(year=year, month=month, days=days)
