from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.errors import AppError
from app.models import AIAnalysis, DailyEntry, Meal, User
from app.schemas import MealOut, NutritionValues
from app.services.daily import ensure_not_future, get_entry_or_404, get_or_create_entry
from app.services.storage import (
    media_url,
    read_and_validate_image,
    store_meal_photo,
)

REQUIRED_MEAL_FIELDS = ("name", "portion_grams", "calories", "protein_g", "fat_g", "carbs_g")


def meal_out(meal: Meal) -> MealOut:
    latest = meal.analyses[0] if meal.analyses else None
    confidence = float(latest.confidence) if latest and latest.confidence is not None else None
    analysis_error = latest.error_message if latest and latest.status == "failed" else None
    needs_review = meal.analysis_status == "failed" or (confidence is not None and confidence < 0.5)

    return MealOut(
        id=meal.id,
        daily_entry_id=meal.daily_entry_id,
        date=meal.daily_entry.entry_date,
        meal_type=meal.meal_type,
        name=meal.name,
        photo_url=media_url(meal.photo_path),
        portion_grams=float(meal.portion_grams) if meal.portion_grams is not None else None,
        calories=float(meal.calories) if meal.calories is not None else None,
        protein_g=float(meal.protein_g) if meal.protein_g is not None else None,
        fat_g=float(meal.fat_g) if meal.fat_g is not None else None,
        carbs_g=float(meal.carbs_g) if meal.carbs_g is not None else None,
        source=meal.source,
        analysis_status=meal.analysis_status,
        is_corrected=meal.is_corrected,
        corrected_at=meal.corrected_at,
        confidence=confidence,
        needs_review=needs_review,
        analysis_error=analysis_error,
        created_at=meal.created_at,
        updated_at=meal.updated_at,
    )


def _meal_query():
    return select(Meal).options(
        joinedload(Meal.daily_entry),
        selectinload(Meal.analyses),
    )


def get_meal_or_404(db: Session, user: User, meal_id) -> Meal:
    meal = db.scalar(
        _meal_query()
        .join(DailyEntry, Meal.daily_entry_id == DailyEntry.id)
        .where(Meal.id == meal_id, DailyEntry.user_id == user.id)
    )
    if meal is None:
        raise AppError("MEAL_NOT_FOUND", "Блюдо не найдено", 404)
    return meal


def list_meals(db: Session, user: User, entry_date) -> list[Meal]:
    entry = get_entry_or_404(db, user, entry_date)
    return list(
        db.scalars(
            _meal_query()
            .where(Meal.daily_entry_id == entry.id)
            .order_by(Meal.created_at.asc())
        ).all()
    )


def create_manual_meal(db: Session, user: User, entry_date, data) -> tuple[Meal, DailyEntry]:
    entry = get_or_create_entry(db, user, entry_date)
    meal = Meal(
        daily_entry=entry,
        meal_type=data.meal_type,
        name=data.name,
        portion_grams=data.portion_grams,
        calories=data.calories,
        protein_g=data.protein_g,
        fat_g=data.fat_g,
        carbs_g=data.carbs_g,
        source="manual",
        analysis_status="completed",
    )
    db.add(meal)
    db.commit()
    db.refresh(meal)
    db.refresh(entry)
    return meal, entry


def create_photo_meal(db: Session, user: User, entry_date, meal_type: str, photo) -> tuple[Meal, AIAnalysis]:
    ensure_not_future(entry_date)
    content, extension = read_and_validate_image(photo)
    entry = get_or_create_entry(db, user, entry_date)
    relative_path = store_meal_photo(content, extension, entry_date)

    meal = Meal(
        daily_entry=entry,
        meal_type=meal_type,
        photo_path=relative_path,
        source="ai",
        analysis_status="pending",
    )
    db.add(meal)
    db.flush()

    analysis = AIAnalysis(meal=meal, status="pending", detected_dishes=[])
    db.add(analysis)
    db.commit()
    db.refresh(meal)
    db.refresh(analysis)

    from app.worker.tasks import analyze_meal

    try:
        analyze_meal.delay(str(analysis.id))
    except Exception as exc:
        analysis.status = "failed"
        analysis.error_message = "Не удалось поставить задачу в очередь"
        meal.analysis_status = "failed"
        db.commit()
        raise AppError("QUEUE_UNAVAILABLE", "Очередь обработки временно недоступна", 503) from exc

    return meal, analysis


def patch_meal(db: Session, user: User, meal_id, data) -> tuple[Meal, DailyEntry]:
    meal = get_meal_or_404(db, user, meal_id)
    if meal.analysis_status in {"pending", "processing"}:
        raise AppError("ANALYSIS_IN_PROGRESS", "Анализ фото ещё не завершён", 409)

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(meal, field, value)

    if meal.analysis_status == "failed":
        if any(getattr(meal, field) is None for field in REQUIRED_MEAL_FIELDS):
            db.rollback()
            raise AppError(
                "INCOMPLETE_MEAL_DATA",
                "Заполните название, массу и все значения КБЖУ",
                422,
            )
        meal.analysis_status = "completed"

    meal.is_corrected = True
    meal.corrected_at = datetime.now(timezone.utc)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(
            "INCOMPLETE_MEAL_DATA",
            "Не хватает данных для сохранения блюда",
            422,
        ) from exc

    db.refresh(meal)
    entry = meal.daily_entry
    db.refresh(entry)
    return meal, entry


def delete_meal(db: Session, user: User, meal_id) -> None:
    meal = get_meal_or_404(db, user, meal_id)
    entry = meal.daily_entry
    db.delete(meal)
    db.commit()
    db.refresh(entry)


def totals_out(entry: DailyEntry) -> NutritionValues:
    return NutritionValues(
        calories=float(entry.total_calories or 0),
        protein_g=float(entry.total_protein_g or 0),
        fat_g=float(entry.total_fat_g or 0),
        carbs_g=float(entry.total_carbs_g or 0),
    )
