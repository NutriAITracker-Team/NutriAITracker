"""Общие фикстуры тестов backend.

Тесты работают с отдельной базой PostgreSQL, схема берётся из db/init.
Адрес задаётся переменной TEST_DATABASE_URL.
"""

import os
import uuid
from pathlib import Path

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@127.0.0.1:5432/nutriai_test",
)
MEDIA_ROOT = Path(__file__).resolve().parents[1] / ".pytest-media"
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

os.environ.setdefault("DATABASE_URL", TEST_DATABASE_URL)
os.environ.setdefault("MEDIA_ROOT", str(MEDIA_ROOT))
os.environ.setdefault("AI_PROVIDER", "mock")
os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("APP_TIMEZONE", "Asia/Yekaterinburg")

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import settings
from app.db import engine
from app.main import app
from app.worker.celery_app import celery_app

celery_app.conf.task_always_eager = True

INIT_DIR = Path(__file__).resolve().parents[2] / "db" / "init"

PROFILE = {
    "age": 30,
    "height_cm": 178,
    "weight_kg": 75,
    "sex": "male",
    "lifestyle": "moderate",
    "goal_code": "maintenance",
}


def _libpq_url() -> str:
    return settings.database_url.replace("postgresql+psycopg://", "postgresql://")


def _ensure_database() -> None:
    base, name = _libpq_url().rsplit("/", 1)
    with psycopg.connect(base + "/postgres", autocommit=True) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (name,)
        ).fetchone()
        if not exists:
            connection.execute(f'CREATE DATABASE "{name}"')


@pytest.fixture(scope="session", autouse=True)
def database() -> None:
    _ensure_database()
    with psycopg.connect(_libpq_url(), autocommit=True) as connection:
        connection.pgconn.exec_(
            b"DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public;"
        )
        for path in sorted(INIT_DIR.glob("*.sql")):
            connection.pgconn.exec_(path.read_bytes())


@pytest.fixture(autouse=True)
def clean_users(database):
    yield
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE users RESTART IDENTITY CASCADE"))


@pytest.fixture
def media_root():
    path = MEDIA_ROOT / uuid.uuid4().hex
    path.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def user(client):
    payload = {
        "email": "user@example.com",
        "password": "Passw0rd!123",
        "password_confirm": "Passw0rd!123",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201, response.text
    data = response.json()
    return {
        "email": payload["email"],
        "password": payload["password"],
        "token": data["access_token"],
        "refresh": data["refresh_token"],
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
    }


@pytest.fixture
def ready_user(client, user):
    response = client.put("/api/v1/profile", headers=user["headers"], json=PROFILE)
    assert response.status_code == 200, response.text
    return user
