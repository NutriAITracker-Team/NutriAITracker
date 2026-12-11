import uuid
from datetime import date

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import (
    RecommendationAccepted,
    RecommendationListItem,
    RecommendationListOut,
    RecommendationOut,
)
from app.services.recommendation import (
    create_recommendation,
    get_recommendation_or_404,
    list_recommendations,
    recommendation_out,
)

router = APIRouter(tags=["recommendations"])


@router.post(
    "/daily-entries/{entry_date}/recommendations",
    response_model=RecommendationAccepted,
    status_code=202,
)
def request_recommendation(
    entry_date: date,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationAccepted:
    recommendation, created = create_recommendation(db, current_user, entry_date)
    if not created:
        response.status_code = 200
    return RecommendationAccepted(
        recommendation_id=recommendation.id,
        status=recommendation.status,
        poll_url=f"{settings.api_v1_prefix}/recommendations/{recommendation.id}",
    )


@router.get(
    "/daily-entries/{entry_date}/recommendations",
    response_model=RecommendationListOut,
)
def get_recommendations_for_date(
    entry_date: date,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationListOut:
    recommendations = list_recommendations(db, current_user, entry_date)
    return RecommendationListOut(
        items=[
            RecommendationListItem(
                id=item.id,
                status=item.status,
                created_at=item.created_at,
                completed_at=item.completed_at,
            )
            for item in recommendations
        ]
    )


@router.get("/recommendations/{recommendation_id}", response_model=RecommendationOut)
def get_recommendation(
    recommendation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationOut:
    recommendation = get_recommendation_or_404(db, current_user, recommendation_id)
    return recommendation_out(recommendation)
