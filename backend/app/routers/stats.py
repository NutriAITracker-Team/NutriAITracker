from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import CalendarOut
from app.services.daily import build_calendar

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/calendar", response_model=CalendarOut)
def get_calendar(
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CalendarOut:
    from app.services.nutrition import today_local

    today = today_local()
    actual_year = year or today.year
    actual_month = month or today.month
    return build_calendar(db, current_user, actual_year, actual_month)
