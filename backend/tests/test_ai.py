import pytest

from app.core.config import settings
from app.services.ai import (
    AIError,
    _mock_meal_analysis,
    _normalize_meal_analysis,
    generate_recommendation_content,
)


def test_mock_analysis_is_deterministic():
    data = b"\x01" * 300
    first = _mock_meal_analysis(data)
    second = _mock_meal_analysis(data)
    assert first["dishes"][0]["name"] == second["dishes"][0]["name"]
    assert 0.0 <= first["confidence"] <= 1.0


def test_normalization_sums_dishes():
    parsed = {
        "dishes": [
            {
                "name": "Суп",
                "portion_grams": 250,
                "calories": 150,
                "protein_g": 5,
                "fat_g": 7,
                "carbs_g": 15,
                "confidence": 0.9,
            },
            {
                "name": "Хлеб",
                "portion_grams": 50,
                "calories": 120,
                "protein_g": 4,
                "fat_g": 1,
                "carbs_g": 24,
                "confidence": 0.7,
            },
        ]
    }
    result = _normalize_meal_analysis(parsed, {}, "test-model")
    assert result["name"] == "Суп, Хлеб"
    assert result["portion_grams"] == 300.0
    assert result["calories"] == 270.0
    assert result["confidence"] == 0.8
    assert result["model_name"] == "test-model"


def test_confidence_is_clamped():
    parsed = {"dishes": [{"name": "Блюдо", "portion_grams": 10, "calories": 1, "confidence": 5}]}
    assert _normalize_meal_analysis(parsed, {}, "t")["confidence"] == 1.0


def test_empty_dishes_raise_error():
    with pytest.raises(AIError):
        _normalize_meal_analysis({"dishes": []}, {}, "t")


def test_mock_recommendation_content():
    context = {
        "balance": {"calories": {"delta": 400}, "protein_g": {"delta": -30}},
        "meals": [{"name": "Салат", "calories": 200}],
    }
    result = generate_recommendation_content(context)
    content = result["content"]
    assert result["model_name"] == "mock-ai"
    assert content["summary"]
    assert content["nutrition_advice"]
    assert content["recipes"]


def test_openai_without_key_raises(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "openai")
    monkeypatch.setattr(settings, "ai_api_key", "")
    with pytest.raises(AIError):
        generate_recommendation_content({})
