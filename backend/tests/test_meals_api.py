import io

from PIL import Image

from app.services.nutrition import today_local


def meal_payload(calories=250, name="Салат"):
    return {
        "meal_type": "lunch",
        "name": name,
        "portion_grams": 200,
        "calories": calories,
        "protein_g": 10,
        "fat_g": 12,
        "carbs_g": 20,
    }


def add_meal(client, headers, calories=250):
    return client.post(
        f"/api/v1/daily-entries/{today_local()}/meals",
        headers=headers,
        json=meal_payload(calories=calories),
    )


def png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), (200, 120, 80)).save(buffer, "PNG")
    return buffer.getvalue()


def test_manual_meal_updates_totals(client, ready_user):
    today = today_local()
    response = add_meal(client, ready_user["headers"])
    assert response.status_code == 201
    meal_id = response.json()["id"]

    entry = client.get(
        f"/api/v1/daily-entries/{today}", headers=ready_user["headers"]
    ).json()
    assert entry["totals"]["calories"] == 250.0
    assert entry["meals"][0]["id"] == meal_id


def test_patch_meal_recalculates_totals(client, ready_user):
    today = today_local()
    meal_id = add_meal(client, ready_user["headers"], calories=250).json()["id"]

    response = client.patch(
        f"/api/v1/meals/{meal_id}",
        headers=ready_user["headers"],
        json={"calories": 400},
    )
    assert response.status_code == 200
    assert response.json()["meal"]["is_corrected"] is True
    assert response.json()["daily_totals"]["calories"] == 400.0

    entry = client.get(
        f"/api/v1/daily-entries/{today}", headers=ready_user["headers"]
    ).json()
    assert entry["totals"]["calories"] == 400.0


def test_delete_meal_clears_totals(client, ready_user):
    today = today_local()
    meal_id = add_meal(client, ready_user["headers"]).json()["id"]

    response = client.delete(f"/api/v1/meals/{meal_id}", headers=ready_user["headers"])
    assert response.status_code == 204

    entry = client.get(
        f"/api/v1/daily-entries/{today}", headers=ready_user["headers"]
    ).json()
    assert entry["totals"]["calories"] == 0
    assert entry["meals"] == []


def test_photo_meal_is_analyzed(client, ready_user):
    today = today_local()
    response = client.post(
        f"/api/v1/daily-entries/{today}/meals/photo",
        headers=ready_user["headers"],
        files={"photo": ("meal.png", png_bytes(), "image/png")},
        data={"meal_type": "breakfast"},
    )
    assert response.status_code == 202
    meal_id = response.json()["meal_id"]

    meal = client.get(f"/api/v1/meals/{meal_id}", headers=ready_user["headers"]).json()
    assert meal["analysis_status"] == "completed"
    assert meal["source"] == "ai"
    assert meal["name"]
    assert meal["calories"] > 0
    assert meal["confidence"] is not None
    assert meal["photo_url"]


def test_wrong_photo_type_is_rejected(client, ready_user):
    today = today_local()
    response = client.post(
        f"/api/v1/daily-entries/{today}/meals/photo",
        headers=ready_user["headers"],
        files={"photo": ("meal.txt", b"hello", "text/plain")},
        data={"meal_type": "lunch"},
    )
    assert response.status_code == 415


def test_foreign_meal_is_not_visible(client, ready_user):
    meal_id = add_meal(client, ready_user["headers"]).json()["id"]

    other = client.post(
        "/api/v1/auth/register",
        json={
            "email": "other@example.com",
            "password": "Passw0rd!123",
            "password_confirm": "Passw0rd!123",
        },
    ).json()
    headers = {"Authorization": f"Bearer {other['access_token']}"}

    assert client.get(f"/api/v1/meals/{meal_id}", headers=headers).status_code == 404
