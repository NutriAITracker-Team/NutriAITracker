import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.core.config import settings
from app.db import SessionLocal
from app.models import (
    AIAnalysis,
    AIRecommendation,
    DailyEntry,
    Meal,
    Profile,
    User,
)
from app.services.ai import AIError, analyze_meal_image, generate_recommendation_content
from app.services.nutrition import balance_snapshot
from app.services.storage import absolute_media_path, mime_for_path
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _meal_analysis_context(meal: Meal) -> dict:
    profile: Profile | None = meal.daily_entry.user.profile
    if profile is None:
        return {}
    return {
        "age": profile.age,
        "height_cm": float(profile.height_cm),
        "weight_kg": float(profile.weight_kg),
        "sex": profile.sex,
        "lifestyle": profile.lifestyle,
        "goal": profile.goal.code if profile.goal else None,
    }


@celery_app.task(name="nutriai.analyze_meal", bind=True, max_retries=0)
def analyze_meal(self, analysis_id: str) -> None:
    db = SessionLocal()
    analysis_uuid = uuid.UUID(analysis_id)
    try:
        analysis = db.scalar(
            select(AIAnalysis)
            .where(AIAnalysis.id == analysis_uuid)
            .options(
                joinedload(AIAnalysis.meal)
                .joinedload(Meal.daily_entry)
                .joinedload(DailyEntry.user)
                .joinedload(User.profile)
                .joinedload(Profile.goal)
            )
        )
        if analysis is None or analysis.meal is None:
            logger.warning("analyze_meal: analysis %s not found", analysis_id)
            return

        analysis.status = "processing"
        analysis.started_at = _now()
        db.commit()

        meal = analysis.meal
        if not meal.photo_path:
            raise AIError("У блюда нет фотографии")

        image_path: Path = absolute_media_path(meal.photo_path)
        if not image_path.exists():
            raise AIError("Файл фотографии не найден на диске")

        image_bytes = image_path.read_bytes()
        if not image_bytes:
            raise AIError("Файл фотографии пустой")

        result = analyze_meal_image(
            image_bytes=image_bytes,
            mime_type=mime_for_path(meal.photo_path),
            context=_meal_analysis_context(meal),
        )

        analysis.status = "completed"
        analysis.model_name = result["model_name"]
        analysis.confidence = result["confidence"]
        analysis.detected_dishes = result["detected_dishes"]
        analysis.raw_response = result["raw_response"]
        analysis.error_message = None
        analysis.completed_at = _now()

        meal.name = result["name"]
        meal.portion_grams = result["portion_grams"]
        meal.calories = result["calories"]
        meal.protein_g = result["protein_g"]
        meal.fat_g = result["fat_g"]
        meal.carbs_g = result["carbs_g"]
        meal.analysis_status = "completed"

        db.commit()
        logger.info("analyze_meal: meal %s analyzed", meal.id)
    except Exception as exc:
        db.rollback()
        logger.exception("analyze_meal failed for %s", analysis_id)
        failed = db.scalar(
            select(AIAnalysis)
            .where(AIAnalysis.id == analysis_uuid)
            .options(joinedload(AIAnalysis.meal))
        )
        if failed is not None:
            failed.status = "failed"
            failed.error_message = str(exc)[:1000]
            failed.completed_at = _now()
            if failed.meal is not None:
                failed.meal.analysis_status = "failed"
            db.commit()
        raise
    finally:
        db.close()


@celery_app.task(name="nutriai.generate_recommendation", bind=True, max_retries=0)
def generate_recommendation(self, recommendation_id: str) -> None:
    db = SessionLocal()
    recommendation_uuid = uuid.UUID(recommendation_id)
    try:
        recommendation = db.scalar(
            select(AIRecommendation)
            .where(AIRecommendation.id == recommendation_uuid)
            .options(
                joinedload(AIRecommendation.daily_entry).joinedload(DailyEntry.meals),
                joinedload(AIRecommendation.user)
                .joinedload(User.profile)
                .joinedload(Profile.goal),
            )
        )
        if recommendation is None or recommendation.daily_entry is None:
            logger.warning("generate_recommendation: %s not found", recommendation_id)
            return

        recommendation.status = "processing"
        db.commit()

        entry = recommendation.daily_entry
        user = recommendation.user
        profile = user.profile
        goal = profile.goal if profile else None
        balance = balance_snapshot(entry)

        completed_meals = [
            {
                "type": meal.meal_type,
                "name": meal.name,
                "portion_grams": float(meal.portion_grams or 0),
                "calories": float(meal.calories or 0),
                "protein_g": float(meal.protein_g or 0),
                "fat_g": float(meal.fat_g or 0),
                "carbs_g": float(meal.carbs_g or 0),
            }
            for meal in entry.meals
            if meal.analysis_status == "completed"
        ]

        context = {
            "goal": {
                "code": goal.code if goal else None,
                "title": goal.title_ru if goal else None,
                "calorie_delta_pct": float(goal.calorie_delta_pct) if goal else None,
            },
            "balance": balance,
            "meals": completed_meals,
            "profile": {
                "age": profile.age if profile else None,
                "height_cm": float(profile.height_cm) if profile else None,
                "weight_kg": float(profile.weight_kg) if profile else None,
                "sex": profile.sex if profile else None,
                "lifestyle": profile.lifestyle if profile else None,
            },
        }

        result = generate_recommendation_content(context)

        recommendation.content = result["content"]
        recommendation.balance_snapshot = balance
        recommendation.model_name = result["model_name"]
        recommendation.status = "completed"
        recommendation.error_message = None
        recommendation.completed_at = _now()
        db.commit()
        logger.info("generate_recommendation: %s completed", recommendation_id)
    except Exception as exc:
        db.rollback()
        logger.exception("generate_recommendation failed for %s", recommendation_id)
        failed = db.get(AIRecommendation, recommendation_uuid)
        if failed is not None:
            failed.status = "failed"
            failed.error_message = str(exc)[:1000]
            failed.completed_at = _now()
            db.commit()
        raise
    finally:
        db.close()
