from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.core.config import settings
from app.models import DailyEntry, Goal, Profile

ACTIVITY_FACTORS: dict[str, float] = {
    "sedentary": 1.20,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.90,
}

CALORIE_FLOORS: dict[str | None, float] = {
    "male": 1500.0,
    "female": 1200.0,
    None: 1350.0,
}


def today_local() -> date:
    return datetime.now(ZoneInfo(settings.app_timezone)).date()


def now_local() -> datetime:
    return datetime.now(ZoneInfo(settings.app_timezone))


def is_profile_complete(profile: Profile | None) -> bool:
    if profile is None:
        return False
    return all(
        [
            profile.age is not None,
            profile.height_cm is not None,
            profile.weight_kg is not None,
            profile.lifestyle,
            profile.goal_id is not None,
        ]
    )


def missing_profile_fields(profile: Profile | None) -> list[str]:
    if profile is None:
        return ["age", "height_cm", "weight_kg", "lifestyle", "goal_code"]
    missing: list[str] = []
    if profile.age is None:
        missing.append("age")
    if profile.height_cm is None:
        missing.append("height_cm")
    if profile.weight_kg is None:
        missing.append("weight_kg")
    if not profile.lifestyle:
        missing.append("lifestyle")
    if profile.goal_id is None:
        missing.append("goal_code")
    return missing


def calculate_norm(profile: Profile, goal: Goal) -> dict[str, float]:
    weight = float(profile.weight_kg)
    height = float(profile.height_cm)
    age = float(profile.age)

    base = 10.0 * weight + 6.25 * height - 5.0 * age
    if profile.sex == "male":
        bmr = base + 5.0
    elif profile.sex == "female":
        bmr = base - 161.0
    else:
        bmr = base - 78.0

    activity_factor = ACTIVITY_FACTORS.get(profile.lifestyle, 1.2)
    tdee = bmr * activity_factor
    calorie_delta_pct = float(goal.calorie_delta_pct)
    calories = tdee * (1.0 + calorie_delta_pct)
    calories = max(calories, CALORIE_FLOORS.get(profile.sex, 1350.0))

    protein_g = calories * float(goal.protein_pct) / 4.0
    fat_g = calories * float(goal.fat_pct) / 9.0
    carbs_g = calories * float(goal.carb_pct) / 4.0

    return {
        "bmr": round(bmr, 1),
        "activity_factor": round(activity_factor, 3),
        "tdee": round(tdee, 1),
        "calorie_delta_pct": round(calorie_delta_pct, 4),
        "calories": round(calories, 1),
        "protein_g": round(protein_g, 1),
        "fat_g": round(fat_g, 1),
        "carbs_g": round(carbs_g, 1),
    }


def apply_norm(entry: DailyEntry, norm: dict[str, float]) -> None:
    entry.norm_calories = norm["calories"]
    entry.norm_protein_g = norm["protein_g"]
    entry.norm_fat_g = norm["fat_g"]
    entry.norm_carbs_g = norm["carbs_g"]


def entry_norm(entry: DailyEntry) -> dict[str, float] | None:
    if entry.norm_calories is None:
        return None
    return {
        "calories": float(entry.norm_calories),
        "protein_g": float(entry.norm_protein_g or 0),
        "fat_g": float(entry.norm_fat_g or 0),
        "carbs_g": float(entry.norm_carbs_g or 0),
    }


def entry_totals(entry: DailyEntry) -> dict[str, float]:
    return {
        "calories": float(entry.total_calories or 0),
        "protein_g": float(entry.total_protein_g or 0),
        "fat_g": float(entry.total_fat_g or 0),
        "carbs_g": float(entry.total_carbs_g or 0),
    }


def entry_balance(entry: DailyEntry) -> dict[str, float] | None:
    norm = entry_norm(entry)
    if norm is None:
        return None
    totals = entry_totals(entry)
    return {
        "calories": round(totals["calories"] - norm["calories"], 1),
        "protein_g": round(totals["protein_g"] - norm["protein_g"], 1),
        "fat_g": round(totals["fat_g"] - norm["fat_g"], 1),
        "carbs_g": round(totals["carbs_g"] - norm["carbs_g"], 1),
    }


def balance_snapshot(entry: DailyEntry) -> dict:
    norm = entry_norm(entry)
    totals = entry_totals(entry)
    if norm is None:
        return {}
    return {
        key: {
            "norm": norm[key],
            "actual": totals[key],
            "delta": round(totals[key] - norm[key], 1),
        }
        for key in ("calories", "protein_g", "fat_g", "carbs_g")
    }
