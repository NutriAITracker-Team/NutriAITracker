from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import (
    DailyEntryListOut,
    DailyEntryOut,
    DailyEntryPatch,
    DailyEntryUpsert,
    DailySummaryOut,
)
from app.services.daily import (
    build_entry_out,
    build_list_item,
    build_summary,
    get_entry,
    get_entry_or_404,
    list_entries,
    patch_entry,
    upsert_entry,
)
from app.services.nutrition import today_local

router = APIRouter(prefix="/daily-entries", tags=["daily-entries"])


@router.get("", response_model=DailyEntryListOut)
def get_entries(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyEntryListOut:
    today = today_local()
    start = date_from or today.replace(day=1)
    end = date_to or today

    if start > end:
        raise AppError("VALIDATION_ERROR", "date_from не может быть больше date_to", 422, "date_from")

    if end > today:
        end = today

    if start > end:
        return DailyEntryListOut(items=[])

    if (end - start).days > 366:
        raise AppError("VALIDATION_ERROR", "Диапазон дат не должен превышать 366 дней", 422, "date_to")

    entries = list_entries(db, current_user, start, end)
    return DailyEntryListOut(items=[build_list_item(entry) for entry in entries])


@router.get("/{entry_date}", response_model=DailyEntryOut)
def get_entry_by_date(
    entry_date: date,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyEntryOut:
    entry = get_entry(db, current_user, entry_date)
    if entry is None:
        raise AppError("ENTRY_NOT_FOUND", "Запись за эту дату не найдена", 404)
    return build_entry_out(db, entry)


@router.put("/{entry_date}", response_model=DailyEntryOut)
def create_or_replace_entry(
    entry_date: date,
    data: DailyEntryUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyEntryOut:
    entry = upsert_entry(db, current_user, entry_date, data)
    return build_entry_out(db, entry)


@router.patch("/{entry_date}", response_model=DailyEntryOut)
def update_entry(
    entry_date: date,
    data: DailyEntryPatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyEntryOut:
    entry = patch_entry(db, current_user, entry_date, data)
    return build_entry_out(db, entry)


@router.get("/{entry_date}/summary", response_model=DailySummaryOut)
def get_summary(
    entry_date: date,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailySummaryOut:
    entry = get_entry_or_404(db, current_user, entry_date)
    return build_summary(entry)
