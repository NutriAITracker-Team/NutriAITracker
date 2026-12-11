from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user
from app.models import Goal, User
from app.schemas import GoalMacros, GoalOut, GoalsOut

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("", response_model=GoalsOut)
def list_goals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GoalsOut:
    goals = db.scalars(select(Goal).where(Goal.is_active.is_(True)).order_by(Goal.id)).all()
    return GoalsOut(
        items=[
            GoalOut(
                code=goal.code,
                title_ru=goal.title_ru,
                description=goal.description,
                calorie_delta_pct=float(goal.calorie_delta_pct),
                macros=GoalMacros(
                    protein_pct=float(goal.protein_pct),
                    fat_pct=float(goal.fat_pct),
                    carb_pct=float(goal.carb_pct),
                ),
            )
            for goal in goals
        ]
    )
