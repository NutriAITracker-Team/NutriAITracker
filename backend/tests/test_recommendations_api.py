from app.services.nutrition import today_local


def add_meal(client, headers, calories=300):
    return client.post(
        f"/api/v1/daily-entries/{today_local()}/meals",
        headers=headers,
        json={
            "meal_type": "lunch",
            "name": "Обед",
            "portion_grams": 250,
            "calories": calories,
            "protein_g": 20,
            "fat_g": 10,
            "carbs_g": 30,
        },
    )


def request_recommendation(client, headers):
    return client.post(
        f"/api/v1/daily-entries/{today_local()}/recommendations", headers=headers
    )


def test_requires_at_least_one_meal(client, ready_user):
    response = request_recommendation(client, ready_user["headers"])
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INSUFFICIENT_DATA"


def test_generates_recommendation_with_mock(client, ready_user):
    add_meal(client, ready_user["headers"])
    response = request_recommendation(client, ready_user["headers"])
    assert response.status_code == 202
    recommendation_id = response.json()["recommendation_id"]

    recommendation = client.get(
        f"/api/v1/recommendations/{recommendation_id}",
        headers=ready_user["headers"],
    ).json()
    assert recommendation["status"] == "completed"
    assert recommendation["model_name"] == "mock-ai"
    assert recommendation["content"]["summary"]
    assert recommendation["content"]["recipes"]


def test_second_request_returns_cached(client, ready_user):
    add_meal(client, ready_user["headers"])
    first = request_recommendation(client, ready_user["headers"])
    second = request_recommendation(client, ready_user["headers"])

    assert first.status_code == 202
    assert second.status_code == 200
    assert second.json()["recommendation_id"] == first.json()["recommendation_id"]


def test_changed_meal_invalidates_cache(client, ready_user):
    meal_id = add_meal(client, ready_user["headers"]).json()["id"]
    first = request_recommendation(client, ready_user["headers"])

    client.patch(
        f"/api/v1/meals/{meal_id}",
        headers=ready_user["headers"],
        json={"calories": 500},
    )

    second = request_recommendation(client, ready_user["headers"])
    assert second.status_code == 202
    assert second.json()["recommendation_id"] != first.json()["recommendation_id"]


def test_recommendation_history(client, ready_user):
    add_meal(client, ready_user["headers"])
    request_recommendation(client, ready_user["headers"])

    response = client.get(
        f"/api/v1/daily-entries/{today_local()}/recommendations",
        headers=ready_user["headers"],
    )
    assert response.status_code == 200
    assert response.json()["items"]
