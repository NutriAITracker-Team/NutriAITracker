from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.models import AIRecommendation, DailyEntry, User
from app.schemas import RecommendationContent, RecommendationOut
from app.services.daily import get_entry, get_entry_or_404
from app.services.nutrition import balance_snapshot, is_profile_complete, missing_profile_fields
from app.services.profile import get_profile


def _latest_for_entry(db: Session, entry_id) -> AIRecommendation | None:
    return db.scalar(
        select(AIRecommendation)
        .where(AIRecommendation.daily_entry_id == entry_id)
        .order_by(AIRecommendation.created_at.desc())
        .limit(1)
    )


def _with_entry():
    return select(AIRecommendation).options(joinedload(AIRecommendation.daily_entry))


def get_recommendation_or_404(db: Session, user: User, recommendation_id) -> AIRecommendation:
    recommendation = db.scalar(
        _with_entry().where(
            AIRecommendation.id == recommendation_id,
            AIRecommendation.user_id == user.id,
        )
    )
    if recommendation is None:
        raise AppError("RECOMMENDATION_NOT_FOUND", "Рекомендация не найдена", 404)
    return recommendation


def list_recommendations(db: Session, user: User, entry_date) -> list[AIRecommendation]:
    entry = get_entry_or_404(db, user, entry_date)
    return list(
        db.scalars(
            _with_entry()
            .where(AIRecommendation.daily_entry_id == entry.id)
            .order_by(AIRecommendation.created_at.desc())
        ).all()
    )


def create_recommendation(db: Session, user: User, entry_date) -> tuple[AIRecommendation, bool]:
    entry = get_entry(db, user, entry_date)
    profile = get_profile(db, user)
    if not is_profile_complete(profile):
        raise AppError(
            "PROFILE_INCOMPLETE",
            "Сначала заполните профиль и выберите цель",
            409,
            details={"missing": missing_profile_fields(profile)},
        )

    if entry is None:
        raise AppError(
            "INSUFFICIENT_DATA",
            "Добавьте хотя бы один приём пищи, чтобы ИИ смог дать рекомендации",
            409,
        )

    completed_meals = [meal for meal in entry.meals if meal.analysis_status == "completed"]
    if not completed_meals:
        raise AppError(
            "INSUFFICIENT_DATA",
            "Добавьте хотя бы один приём пищи, чтобы ИИ смог дать рекомендации",
            409,
        )

    latest = _latest_for_entry(db, entry.id)
    if latest is not None:
        if latest.status in {"pending", "processing"}:
            return latest, False
        if latest.status == "completed" and latest.completed_at is not None:
            completed_at = latest.completed_at
            if completed_at.tzinfo is None:
                completed_at = completed_at.replace(tzinfo=timezone.utc)
            entry_updated = entry.updated_at
            if entry_updated is not None and entry_updated.tzinfo is None:
                entry_updated = entry_updated.replace(tzinfo=timezone.utc)
            entry_changed = entry_updated is not None and entry_updated > completed_at
            fresh = datetime.now(timezone.utc) - completed_at < timedelta(minutes=10)
            if fresh and not entry_changed:
                return latest, False

    recommendation = AIRecommendation(
        user_id=user.id,
        daily_entry_id=entry.id,
        status="pending",
        balance_snapshot=balance_snapshot(entry),
    )
    db.add(recommendation)
    db.commit()
    db.refresh(recommendation)

    from app.worker.tasks import generate_recommendation

    try:
        generate_recommendation.delay(str(recommendation.id))
    except Exception as exc:
        recommendation.status = "failed"
        recommendation.error_message = "Не удалось поставить задачу в очередь"
        db.commit()
        raise AppError("QUEUE_UNAVAILABLE", "Очередь обработки временно недоступна", 503) from exc

    return recommendation, True


def recommendation_out(recommendation: AIRecommendation) -> RecommendationOut:
    content = None
    if recommendation.content:
        try:
            content = RecommendationContent.model_validate(recommendation.content)
        except Exception:
            content = None

    return RecommendationOut(
        id=recommendation.id,
        date=recommendation.daily_entry.entry_date,
        status=recommendation.status,
        content=content,
        balance_snapshot=recommendation.balance_snapshot,
        model_name=recommendation.model_name,
        error_message=recommendation.error_message,
        created_at=recommendation.created_at,
        completed_at=recommendation.completed_at,
    )
