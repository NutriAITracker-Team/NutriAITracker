import calendar

from app.services.nutrition import today_local


def calendar_url(year: int, month: int) -> str:
    return f"/api/v1/stats/calendar?year={year}&month={month}"


def test_calendar_has_all_days_of_month(client, ready_user):
    today = today_local()
    response = client.get(
        calendar_url(today.year, today.month), headers=ready_user["headers"]
    )
    assert response.status_code == 200
    body = response.json()
    assert body["year"] == today.year
    assert body["month"] == today.month
    assert len(body["days"]) == calendar.monthrange(today.year, today.month)[1]
    today_item = next(item for item in body["days"] if item["date"] == today.isoformat())
    assert today_item["is_filled"] is False


def test_calendar_marks_day_with_meals(client, ready_user):
    today = today_local()
    client.post(
        f"/api/v1/daily-entries/{today}/meals",
        headers=ready_user["headers"],
        json={
            "meal_type": "dinner",
            "name": "Ужин",
            "portion_grams": 200,
            "calories": 350,
            "protein_g": 20,
            "fat_g": 15,
            "carbs_g": 30,
        },
    )

    body = client.get(
        calendar_url(today.year, today.month), headers=ready_user["headers"]
    ).json()
    today_item = next(item for item in body["days"] if item["date"] == today.isoformat())
    assert today_item["is_filled"] is True
    assert today_item["has_meals"] is True
    assert today_item["total_calories"] == 350.0


def test_calendar_validates_month(client, ready_user):
    response = client.get(calendar_url(2026, 13), headers=ready_user["headers"])
    assert response.status_code == 422
