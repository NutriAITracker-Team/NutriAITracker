from datetime import timedelta

from app.services.nutrition import today_local


def entry_url(day):
    return f"/api/v1/daily-entries/{day}"


def test_future_date_is_rejected(client, ready_user):
    future = today_local() + timedelta(days=1)
    response = client.put(
        entry_url(future), headers=ready_user["headers"], json={"steps": 100}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "FUTURE_DATE"


def test_entry_upsert_and_read(client, ready_user):
    today = today_local()
    response = client.put(
        entry_url(today),
        headers=ready_user["headers"],
        json={
            "weight_kg": 74.5,
            "steps": 8000,
            "pulse_avg": 70,
            "pulse_min": 55,
            "pulse_max": 120,
            "wellbeing": "нормально",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["steps"] == 8000
    assert body["pulse"] == {"avg": 70, "min": 55, "max": 120}
    assert body["totals"]["calories"] == 0
    assert body["norm"]["calories"] > 0

    read = client.get(entry_url(today), headers=ready_user["headers"])
    assert read.status_code == 200
    assert read.json()["weight_kg"] == 74.5


def test_pulse_order_is_validated(client, ready_user):
    today = today_local()
    response = client.put(
        entry_url(today),
        headers=ready_user["headers"],
        json={"pulse_min": 90, "pulse_avg": 60, "pulse_max": 100},
    )
    assert response.status_code == 422


def test_patch_updates_entry(client, ready_user):
    today = today_local()
    client.put(entry_url(today), headers=ready_user["headers"], json={"steps": 1000})
    response = client.patch(
        entry_url(today), headers=ready_user["headers"], json={"steps": 2000}
    )
    assert response.status_code == 200
    assert response.json()["steps"] == 2000


def test_entry_list_marks_filled_days(client, ready_user):
    today = today_local()
    client.put(entry_url(today), headers=ready_user["headers"], json={"steps": 10})
    items = client.get(
        "/api/v1/daily-entries", headers=ready_user["headers"]
    ).json()["items"]
    today_item = next(item for item in items if item["date"] == today.isoformat())
    assert today_item["is_filled"] is True
    assert today_item["steps"] == 10


def test_missing_entry_returns_404(client, ready_user):
    day = today_local() - timedelta(days=3)
    response = client.get(entry_url(day), headers=ready_user["headers"])
    assert response.status_code == 404
