from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import CITEXT, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(CITEXT, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, default="user", server_default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    failed_login_attempts: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, default=0, server_default=text("0")
    )
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    tokens_valid_after: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    profile: Mapped[Profile | None] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    daily_entries: Mapped[list[DailyEntry]] = relationship(back_populates="user", cascade="all, delete-orphan")
    recommendations: Mapped[list[AIRecommendation]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    snack_requests: Mapped[list[SnackRequest]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Goal(Base):
    __tablename__ = "goals"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    title_ru: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    calorie_delta_pct: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    protein_pct: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    fat_pct: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    carb_pct: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    profiles: Mapped[list[Profile]] = relationship(back_populates="goal")


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    age: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    height_cm: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(5, 1), nullable=False)
    sex: Mapped[str | None] = mapped_column(String(8))
    lifestyle: Mapped[str] = mapped_column(String(16), nullable=False)
    goal_id: Mapped[int | None] = mapped_column(SmallInteger, ForeignKey("goals.id", ondelete="RESTRICT"))
    target_weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship(back_populates="profile")
    goal: Mapped[Goal | None] = relationship(back_populates="profiles")


class DailyEntry(Base):
    __tablename__ = "daily_entries"
    __table_args__ = (UniqueConstraint("user_id", "entry_date", name="uq_daily_entries_user_date"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))
    steps: Mapped[int | None] = mapped_column(Integer)
    pulse_avg: Mapped[int | None] = mapped_column(SmallInteger)
    pulse_min: Mapped[int | None] = mapped_column(SmallInteger)
    pulse_max: Mapped[int | None] = mapped_column(SmallInteger)
    wellbeing: Mapped[str | None] = mapped_column(Text)

    norm_calories: Mapped[Decimal | None] = mapped_column(Numeric(7, 1))
    norm_protein_g: Mapped[Decimal | None] = mapped_column(Numeric(7, 1))
    norm_fat_g: Mapped[Decimal | None] = mapped_column(Numeric(7, 1))
    norm_carbs_g: Mapped[Decimal | None] = mapped_column(Numeric(7, 1))

    total_calories: Mapped[Decimal] = mapped_column(Numeric(8, 1), nullable=False, default=0, server_default=text("0"))
    total_protein_g: Mapped[Decimal] = mapped_column(Numeric(8, 1), nullable=False, default=0, server_default=text("0"))
    total_fat_g: Mapped[Decimal] = mapped_column(Numeric(8, 1), nullable=False, default=0, server_default=text("0"))
    total_carbs_g: Mapped[Decimal] = mapped_column(Numeric(8, 1), nullable=False, default=0, server_default=text("0"))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship(back_populates="daily_entries")
    meals: Mapped[list[Meal]] = relationship(
        back_populates="daily_entry", cascade="all, delete-orphan", order_by="Meal.created_at"
    )
    recommendations: Mapped[list[AIRecommendation]] = relationship(
        back_populates="daily_entry", cascade="all, delete-orphan"
    )
    snack_requests: Mapped[list[SnackRequest]] = relationship(
        back_populates="daily_entry", passive_deletes=True
    )


class Meal(Base):
    __tablename__ = "meals"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    daily_entry_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("daily_entries.id", ondelete="CASCADE"), nullable=False
    )
    meal_type: Mapped[str] = mapped_column(String(16), nullable=False)
    name: Mapped[str | None] = mapped_column(String(255))
    photo_path: Mapped[str | None] = mapped_column(Text)
    portion_grams: Mapped[Decimal | None] = mapped_column(Numeric(7, 1))
    calories: Mapped[Decimal | None] = mapped_column(Numeric(8, 1))
    protein_g: Mapped[Decimal | None] = mapped_column(Numeric(7, 1))
    fat_g: Mapped[Decimal | None] = mapped_column(Numeric(7, 1))
    carbs_g: Mapped[Decimal | None] = mapped_column(Numeric(7, 1))
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="ai", server_default="ai")
    analysis_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    is_corrected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    corrected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    daily_entry: Mapped[DailyEntry] = relationship(back_populates="meals")
    analyses: Mapped[list[AIAnalysis]] = relationship(
        back_populates="meal", cascade="all, delete-orphan", order_by="AIAnalysis.created_at.desc()"
    )


class AIAnalysis(Base):
    __tablename__ = "ai_analysis"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    meal_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("meals.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    model_name: Mapped[str | None] = mapped_column(String(100))
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    detected_dishes: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    raw_response: Mapped[dict | None] = mapped_column(JSONB)
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    meal: Mapped[Meal] = relationship(back_populates="analyses")


class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    daily_entry_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("daily_entries.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending", server_default="pending"
    )
    content: Mapped[dict | None] = mapped_column(JSONB)
    balance_snapshot: Mapped[dict | None] = mapped_column(JSONB)
    model_name: Mapped[str | None] = mapped_column(String(100))
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="recommendations")
    daily_entry: Mapped[DailyEntry] = relationship(back_populates="recommendations")


class SnackRequest(Base):
    __tablename__ = "snack_requests"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    daily_entry_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("daily_entries.id", ondelete="SET NULL")
    )
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    calories_consumed: Mapped[Decimal] = mapped_column(Numeric(8, 1), nullable=False)
    daily_norm: Mapped[Decimal] = mapped_column(Numeric(7, 1), nullable=False)
    remaining_calories: Mapped[Decimal] = mapped_column(Numeric(8, 1), nullable=False)
    allowed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    reason: Mapped[str] = mapped_column(String(32), nullable=False)
    device_id: Mapped[str | None] = mapped_column(String(100))
    ip_address: Mapped[str | None] = mapped_column(String(45))

    user: Mapped[User] = relationship(back_populates="snack_requests")
    daily_entry: Mapped[DailyEntry | None] = relationship(back_populates="snack_requests")
