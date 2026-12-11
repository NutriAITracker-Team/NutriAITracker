from sqlalchemy import text

from app.db import engine
from app.services.nutrition import today_local


def snack_requests_count() -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM snack_requests")).scalar_one()


def test_status_requires_complete_profile(client, user):
    response = client.get("/api/v1/snack/status", headers=user["headers"])
    assert response.status_code == 200
    assert response.json()["allowed"] is False
    assert response.json()["reason"] == "PROFILE_INCOMPLETE"


def test_status_allows_when_limit_is_free(client, ready_user):
    body = client.get("/api/v1/snack/status", headers=ready_user["headers"]).json()
    assert body["allowed"] is True
    assert body["reason"] == "WITHIN_LIMIT"
    assert body["remaining_calories"] == body["daily_norm"]


def test_status_denies_when_limit_exceeded(client, ready_user):
    norm = client.get(
        "/api/v1/profile/norm", headers=ready_user["headers"]
    ).json()["calories"]

    client.post(
        f"/api/v1/daily-entries/{today_local()}/meals",
        headers=ready_user["headers"],
        json={
            "meal_type": "lunch",
            "name": "Торт",
            "portion_grams": 300,
            "calories": int(norm) + 100,
            "protein_g": 5,
            "fat_g": 30,
            "carbs_g": 60,
        },
    )

    body = client.get("/api/v1/snack/status", headers=ready_user["headers"]).json()
    assert body["allowed"] is False
    assert body["reason"] == "LIMIT_EXCEEDED"
    assert body["remaining_calories"] < 0


def test_request_is_logged(client, ready_user):
    before = snack_requests_count()
    response = client.post(
        "/api/v1/snack/requests",
        headers=ready_user["headers"],
        json={"device_id": "test-pi"},
    )
    assert response.status_code == 200
    assert response.json()["allowed"] is True
    assert snack_requests_count() == before + 1


def test_status_does_not_write_to_journal(client, ready_user):
    before = snack_requests_count()
    client.get("/api/v1/snack/status", headers=ready_user["headers"])
    client.get("/api/v1/snack/status", headers=ready_user["headers"])
    assert snack_requests_count() == before
