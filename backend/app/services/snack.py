from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.models import DailyEntry, Goal, SnackRequest, User
from app.schemas import SnackResponse
from app.services.daily import get_entry, get_or_create_entry
from app.services.nutrition import (
    calculate_norm,
    is_profile_complete,
    now_local,
    today_local,
)
from app.services.profile import get_profile

REASON_MESSAGES = {
    "WITHIN_LIMIT": "Перекус разрешён: дневной лимит калорий не превышен.",
    "LIMIT_EXCEEDED": "Перекус запрещён: дневной лимит калорий уже превышен.",
    "PROFILE_INCOMPLETE": "Сначала заполните профиль и выберите цель.",
    "NO_NORM": "Не удалось рассчитать дневную норму калорий.",
}


@dataclass
class SnackStatus:
    allowed: bool
    reason: str
    message: str
    entry_date: date
    calories_consumed: float
    daily_norm: float
    remaining_calories: float
    entry: DailyEntry | None


def _status_for_entry(
    entry: DailyEntry,
    norm_calories: float,
) -> SnackStatus:
    consumed = float(entry.total_calories or 0)
    remaining = round(norm_calories - consumed, 1)
    allowed = consumed <= norm_calories
    reason = "WITHIN_LIMIT" if allowed else "LIMIT_EXCEEDED"
    return SnackStatus(
        allowed=allowed,
        reason=reason,
        message=REASON_MESSAGES[reason],
        entry_date=entry.entry_date,
        calories_consumed=round(consumed, 1),
        daily_norm=round(norm_calories, 1),
        remaining_calories=remaining,
        entry=entry,
    )


def _profile_incomplete_status(entry_date: date, entry: DailyEntry | None = None) -> SnackStatus:
    return SnackStatus(
        allowed=False,
        reason="PROFILE_INCOMPLETE",
        message=REASON_MESSAGES["PROFILE_INCOMPLETE"],
        entry_date=entry_date,
        calories_consumed=float(entry.total_calories or 0) if entry else 0.0,
        daily_norm=0.0,
        remaining_calories=0.0,
        entry=entry,
    )


def _no_norm_status(entry_date: date, entry: DailyEntry | None = None) -> SnackStatus:
    return SnackStatus(
        allowed=False,
        reason="NO_NORM",
        message=REASON_MESSAGES["NO_NORM"],
        entry_date=entry_date,
        calories_consumed=float(entry.total_calories or 0) if entry else 0.0,
        daily_norm=0.0,
        remaining_calories=0.0,
        entry=entry,
    )


def get_snack_status(db: Session, user: User, create_entry: bool) -> SnackStatus:
    entry_date = today_local()
    profile = get_profile(db, user)

    entry = get_entry(db, user, entry_date) if not create_entry else None
    if create_entry:
        if not is_profile_complete(profile):
            return _profile_incomplete_status(entry_date)
        entry = get_or_create_entry(db, user, entry_date)
    elif not is_profile_complete(profile):
        return _profile_incomplete_status(entry_date, entry)

    if entry is not None and entry.norm_calories is not None:
        return _status_for_entry(entry, float(entry.norm_calories))

    # Запись ещё не создана (GET /snack/status). Норму можно посчитать,
    # не записывая её в БД.
    if not is_profile_complete(profile):
        return _profile_incomplete_status(entry_date, entry)

    goal = db.get(Goal, profile.goal_id)
    if goal is None:
        return _no_norm_status(entry_date, entry)

    norm = calculate_norm(profile, goal)
    if entry is None:
        return SnackStatus(
            allowed=True,
            reason="WITHIN_LIMIT",
            message=REASON_MESSAGES["WITHIN_LIMIT"],
            entry_date=entry_date,
            calories_consumed=0.0,
            daily_norm=norm["calories"],
            remaining_calories=norm["calories"],
            entry=None,
        )
    return _status_for_entry(entry, norm["calories"])


def check_snack(
    db: Session,
    user: User,
    device_id: str | None = None,
    ip_address: str | None = None,
) -> SnackResponse:
    status = get_snack_status(db, user, create_entry=True)

    snack_request = SnackRequest(
        user_id=user.id,
        daily_entry_id=status.entry.id if status.entry else None,
        calories_consumed=status.calories_consumed,
        daily_norm=status.daily_norm,
        remaining_calories=status.remaining_calories,
        allowed=status.allowed,
        reason=status.reason,
        device_id=device_id,
        ip_address=ip_address,
    )
    db.add(snack_request)
    db.commit()

    return SnackResponse(
        allowed=status.allowed,
        reason=status.reason,
        message=status.message,
        date=status.entry_date,
        calories_consumed=status.calories_consumed,
        daily_norm=status.daily_norm,
        remaining_calories=status.remaining_calories,
        checked_at=now_local(),
    )


def status_response(db: Session, user: User) -> SnackResponse:
    status = get_snack_status(db, user, create_entry=False)
    return SnackResponse(
        allowed=status.allowed,
        reason=status.reason,
        message=status.message,
        date=status.entry_date,
        calories_consumed=status.calories_consumed,
        daily_norm=status.daily_norm,
        remaining_calories=status.remaining_calories,
        checked_at=now_local(),
    )
