import uuid
from datetime import date

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import (
    MealListOut,
    MealManualCreate,
    MealOut,
    MealPatch,
    MealPatchOut,
    MealPhotoAccepted,
    MealType,
)
from app.services.meal import (
    create_manual_meal,
    create_photo_meal,
    delete_meal,
    get_meal_or_404,
    list_meals,
    meal_out,
    patch_meal,
    totals_out,
)

router = APIRouter(tags=["meals"])


@router.post(
    "/daily-entries/{entry_date}/meals/photo",
    response_model=MealPhotoAccepted,
    status_code=202,
)
def upload_meal_photo(
    entry_date: date,
    meal_type: MealType = Form(...),
    photo: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MealPhotoAccepted:
    meal, analysis = create_photo_meal(db, current_user, entry_date, meal_type, photo)
    return MealPhotoAccepted(
        meal_id=meal.id,
        analysis_id=analysis.id,
        analysis_status=analysis.status,
        poll_url=f"{settings.api_v1_prefix}/meals/{meal.id}",
        estimated_seconds=15,
    )


@router.post("/daily-entries/{entry_date}/meals", response_model=MealOut, status_code=201)
def create_meal_manually(
    entry_date: date,
    data: MealManualCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MealOut:
    meal, _entry = create_manual_meal(db, current_user, entry_date, data)
    return meal_out(meal)


@router.get("/daily-entries/{entry_date}/meals", response_model=MealListOut)
def get_meals_for_date(
    entry_date: date,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MealListOut:
    meals = list_meals(db, current_user, entry_date)
    return MealListOut(items=[meal_out(meal) for meal in meals])


@router.get("/meals/{meal_id}", response_model=MealOut)
def get_meal(
    meal_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MealOut:
    meal = get_meal_or_404(db, current_user, meal_id)
    return meal_out(meal)


@router.patch("/meals/{meal_id}", response_model=MealPatchOut)
def correct_meal(
    meal_id: uuid.UUID,
    data: MealPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MealPatchOut:
    meal, entry = patch_meal(db, current_user, meal_id, data)
    return MealPatchOut(meal=meal_out(meal), daily_totals=totals_out(entry))


@router.delete("/meals/{meal_id}", status_code=204)
def remove_meal(
    meal_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    delete_meal(db, current_user, meal_id)
    return Response(status_code=204)
