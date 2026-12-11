import pytest

from app.services.nutrition import today_local
from tests.conftest import PROFILE


def test_profile_is_empty_before_filling(client, user):
    response = client.get("/api/v1/profile", headers=user["headers"])
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PROFILE_NOT_FOUND"


def test_profile_upsert_calculates_norm(client, user):
    response = client.put("/api/v1/profile", headers=user["headers"], json=PROFILE)
    assert response.status_code == 200
    body = response.json()
    assert body["is_complete"] is True
    assert body["goal"]["code"] == "maintenance"
    assert body["daily_norm"]["calories"] > 0

    norm = client.get("/api/v1/profile/norm", headers=user["headers"])
    assert norm.status_code == 200
    assert norm.json()["calories"] == pytest.approx(
        body["daily_norm"]["calories"], abs=0.1
    )


def test_goal_can_be_changed_and_cleared(client, ready_user):
    changed = client.put(
        "/api/v1/profile/goal",
        headers=ready_user["headers"],
        json={"goal_code": "weight_loss"},
    )
    assert changed.status_code == 200
    assert changed.json()["goal"]["code"] == "weight_loss"

    cleared = client.delete("/api/v1/profile/goal", headers=ready_user["headers"])
    assert cleared.status_code == 200
    assert cleared.json()["goal"] is None
    assert cleared.json()["is_complete"] is False


def test_profile_validation(client, user):
    invalid = dict(PROFILE, age=0)
    assert (
        client.put("/api/v1/profile", headers=user["headers"], json=invalid).status_code
        == 422
    )
    assert (
        client.patch("/api/v1/profile", headers=user["headers"], json={}).status_code
        == 422
    )


def test_incomplete_profile_blocks_daily_entry(client, user):
    without_goal = {key: value for key, value in PROFILE.items() if key != "goal_code"}
    assert (
        client.put("/api/v1/profile", headers=user["headers"], json=without_goal).status_code
        == 200
    )
    response = client.put(
        f"/api/v1/daily-entries/{today_local()}",
        headers=user["headers"],
        json={"steps": 100},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PROFILE_INCOMPLETE"
