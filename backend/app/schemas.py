import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

Lifestyle = Literal["sedentary", "light", "moderate", "active", "very_active"]
Sex = Literal["male", "female"]
MealType = Literal["breakfast", "lunch", "dinner", "snack"]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ------------------------------------------------------------
# Авторизация
# ------------------------------------------------------------
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    password_confirm: str

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Пароль слишком длинный: максимум 72 байта")
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Пароль должен содержать хотя бы одну букву и одну цифру")
        return value

    @model_validator(mode="after")
    def passwords_match(self) -> "RegisterRequest":
        if self.password != self.password_confirm:
            raise ValueError("Пароли не совпадают")
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=10)


class UserShort(ORMModel):
    id: uuid.UUID
    email: EmailStr
    role: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserShort


class UserMe(BaseModel):
    id: uuid.UUID
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None = None
    profile_complete: bool


# ------------------------------------------------------------
# Цели
# ------------------------------------------------------------
class GoalMacros(BaseModel):
    protein_pct: float
    fat_pct: float
    carb_pct: float


class GoalOut(BaseModel):
    code: str
    title_ru: str
    description: str | None = None
    calorie_delta_pct: float
    macros: GoalMacros


class GoalShort(BaseModel):
    id: int
    code: str
    title_ru: str


class GoalsOut(BaseModel):
    items: list[GoalOut]


class GoalUpdate(BaseModel):
    goal_code: str = Field(min_length=1, max_length=32)


# ------------------------------------------------------------
# Профиль и норма
# ------------------------------------------------------------
class ProfileUpsert(BaseModel):
    age: int = Field(ge=1, le=120)
    height_cm: float = Field(ge=30, le=300)
    weight_kg: float = Field(ge=2, le=500)
    sex: Sex | None = None
    lifestyle: Lifestyle
    goal_code: str | None = Field(default=None, max_length=32)
    target_weight_kg: float | None = Field(default=None, ge=2, le=500)


class ProfilePatch(BaseModel):
    age: int | None = Field(default=None, ge=1, le=120)
    height_cm: float | None = Field(default=None, ge=30, le=300)
    weight_kg: float | None = Field(default=None, ge=2, le=500)
    sex: Sex | None = None
    lifestyle: Lifestyle | None = None
    goal_code: str | None = Field(default=None, max_length=32)
    target_weight_kg: float | None = Field(default=None, ge=2, le=500)

    @model_validator(mode="after")
    def at_least_one(self) -> "ProfilePatch":
        if not self.model_fields_set:
            raise ValueError("Передайте хотя бы одно поле")
        return self


class DailyNormOut(BaseModel):
    bmr: float
    activity_factor: float
    tdee: float
    calorie_delta_pct: float
    calories: float
    protein_g: float
    fat_g: float
    carbs_g: float


class NormResponse(DailyNormOut):
    calculated_at: datetime


class ProfileOut(BaseModel):
    user_id: uuid.UUID
    age: int
    height_cm: float
    weight_kg: float
    sex: str | None = None
    lifestyle: str
    goal: GoalShort | None = None
    target_weight_kg: float | None = None
    daily_norm: DailyNormOut | None = None
    is_complete: bool
    created_at: datetime
    updated_at: datetime


# ------------------------------------------------------------
# Дневные записи
# ------------------------------------------------------------
class DailyEntryUpsert(BaseModel):
    weight_kg: float | None = Field(default=None, ge=2, le=500)
    steps: int | None = Field(default=None, ge=0)
    pulse_avg: int | None = Field(default=None, ge=20, le=300)
    pulse_min: int | None = Field(default=None, ge=20, le=300)
    pulse_max: int | None = Field(default=None, ge=20, le=300)
    wellbeing: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def check_fields(self) -> "DailyEntryUpsert":
        if not self.model_fields_set:
            raise ValueError("Передайте хотя бы один показатель")
        pulses = [self.pulse_min, self.pulse_avg, self.pulse_max]
        if all(value is not None for value in pulses):
            if not (self.pulse_min <= self.pulse_avg <= self.pulse_max):
                raise ValueError("Должно выполняться pulse_min <= pulse_avg <= pulse_max")
        return self


class DailyEntryPatch(DailyEntryUpsert):
    pass


class PulseOut(BaseModel):
    avg: int | None = None
    min: int | None = None
    max: int | None = None


class NutritionValues(BaseModel):
    calories: float
    protein_g: float
    fat_g: float
    carbs_g: float


class BalanceOut(BaseModel):
    calories: float
    protein_g: float
    fat_g: float
    carbs_g: float


class SnackInfo(BaseModel):
    allowed: bool
    remaining_calories: float


class MealShort(BaseModel):
    id: uuid.UUID
    meal_type: str
    name: str | None = None
    portion_grams: float | None = None
    calories: float | None = None
    protein_g: float | None = None
    fat_g: float | None = None
    carbs_g: float | None = None
    analysis_status: str
    is_corrected: bool


class RecommendationShort(BaseModel):
    id: uuid.UUID
    status: str
    created_at: datetime


class DailyEntryOut(BaseModel):
    id: uuid.UUID
    date: date
    weight_kg: float | None = None
    steps: int | None = None
    pulse: PulseOut | None = None
    wellbeing: str | None = None
    norm: NutritionValues | None = None
    totals: NutritionValues
    balance: BalanceOut | None = None
    meals: list[MealShort]
    recommendation: RecommendationShort | None = None
    snack: SnackInfo | None = None
    created_at: datetime
    updated_at: datetime


class DailyEntryListItem(BaseModel):
    date: date
    is_filled: bool
    weight_kg: float | None = None
    steps: int | None = None
    total_calories: float
    norm_calories: float | None = None


class DailyEntryListOut(BaseModel):
    items: list[DailyEntryListItem]


class DailySummaryOut(BaseModel):
    date: date
    norm_calories: float
    consumed_calories: float
    remaining_calories: float
    consumed_percent: float
    status: str
    snack_allowed: bool


# ------------------------------------------------------------
# Блюда
# ------------------------------------------------------------
class MealManualCreate(BaseModel):
    meal_type: MealType
    name: str = Field(min_length=1, max_length=255)
    portion_grams: float = Field(gt=0, le=100000)
    calories: float = Field(ge=0, le=100000)
    protein_g: float = Field(ge=0, le=100000)
    fat_g: float = Field(ge=0, le=100000)
    carbs_g: float = Field(ge=0, le=100000)


class MealPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    portion_grams: float | None = Field(default=None, gt=0, le=100000)
    calories: float | None = Field(default=None, ge=0, le=100000)
    protein_g: float | None = Field(default=None, ge=0, le=100000)
    fat_g: float | None = Field(default=None, ge=0, le=100000)
    carbs_g: float | None = Field(default=None, ge=0, le=100000)

    @model_validator(mode="after")
    def at_least_one(self) -> "MealPatch":
        if not self.model_fields_set:
            raise ValueError("Передайте хотя бы одно поле")
        return self


class MealOut(BaseModel):
    id: uuid.UUID
    daily_entry_id: uuid.UUID
    date: date
    meal_type: str
    name: str | None = None
    photo_url: str | None = None
    portion_grams: float | None = None
    calories: float | None = None
    protein_g: float | None = None
    fat_g: float | None = None
    carbs_g: float | None = None
    source: str
    analysis_status: str
    is_corrected: bool
    corrected_at: datetime | None = None
    confidence: float | None = None
    needs_review: bool = False
    analysis_error: str | None = None
    created_at: datetime
    updated_at: datetime


class MealListOut(BaseModel):
    items: list[MealOut]


class MealPhotoAccepted(BaseModel):
    meal_id: uuid.UUID
    analysis_id: uuid.UUID
    analysis_status: str
    poll_url: str
    estimated_seconds: int = 15


class MealPatchOut(BaseModel):
    meal: MealOut
    daily_totals: NutritionValues


# ------------------------------------------------------------
# Рекомендации
# ------------------------------------------------------------
class RecipeOut(BaseModel):
    title: str = ""
    description: str | None = None
    calories: float | None = None
    protein_g: float | None = None
    fat_g: float | None = None
    carbs_g: float | None = None
    ingredients: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)


class RecommendationContent(BaseModel):
    summary: str = ""
    nutrition_advice: list[str] = Field(default_factory=list)
    activity_advice: list[str] = Field(default_factory=list)
    recipes: list[RecipeOut] = Field(default_factory=list)


class RecommendationAccepted(BaseModel):
    recommendation_id: uuid.UUID
    status: str
    poll_url: str


class RecommendationOut(BaseModel):
    id: uuid.UUID
    date: date
    status: str
    content: RecommendationContent | None = None
    balance_snapshot: dict[str, Any] | None = None
    model_name: str | None = None
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class RecommendationListItem(BaseModel):
    id: uuid.UUID
    status: str
    created_at: datetime
    completed_at: datetime | None = None


class RecommendationListOut(BaseModel):
    items: list[RecommendationListItem]


# ------------------------------------------------------------
# Автомат перекусов
# ------------------------------------------------------------
class SnackRequestIn(BaseModel):
    device_id: str | None = Field(default=None, max_length=100)


class SnackResponse(BaseModel):
    allowed: bool
    reason: str
    message: str
    date: date
    calories_consumed: float
    daily_norm: float
    remaining_calories: float
    checked_at: datetime


# ------------------------------------------------------------
# Статистика
# ------------------------------------------------------------
class CalendarDay(BaseModel):
    date: date
    is_filled: bool
    has_meals: bool
    weight_kg: float | None = None
    steps: int | None = None
    total_calories: float
    norm_calories: float | None = None


class CalendarOut(BaseModel):
    year: int
    month: int
    days: list[CalendarDay]
