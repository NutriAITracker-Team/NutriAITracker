from types import SimpleNamespace

import pytest

from app.services.nutrition import calculate_norm, entry_balance, entry_totals


def profile(**overrides):
    data = {
        "age": 30,
        "height_cm": 178,
        "weight_kg": 75,
        "sex": "male",
        "lifestyle": "moderate",
        "goal_id": 1,
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def goal(**overrides):
    data = {"calorie_delta_pct": 0.0, "protein_pct": 0.25, "fat_pct": 0.30, "carb_pct": 0.45}
    data.update(overrides)
    return SimpleNamespace(**data)


def test_male_bmr_and_calories():
    norm = calculate_norm(profile(), goal())
    assert norm["bmr"] == pytest.approx(1717.5, abs=0.1)
    assert norm["calories"] == pytest.approx(2662.1, abs=0.2)
    assert norm["activity_factor"] == 1.55


def test_female_formula_differs_by_166_points():
    male = calculate_norm(profile(), goal())
    female = calculate_norm(profile(sex="female"), goal())
    assert male["bmr"] - female["bmr"] == pytest.approx(166.0, abs=0.1)
    assert male["calories"] - female["calories"] == pytest.approx(257.3, abs=0.5)


def test_neutral_sex_uses_average_constant():
    norm = calculate_norm(profile(sex=None), goal())
    assert norm["bmr"] == pytest.approx(1634.5, abs=0.1)


def test_calorie_floor_for_small_profile():
    small = calculate_norm(
        profile(age=70, height_cm=150, weight_kg=40, sex="female", lifestyle="sedentary"),
        goal(),
    )
    assert small["calories"] == pytest.approx(1200.0, abs=0.1)


def test_goal_delta_is_applied():
    loss = calculate_norm(profile(), goal(calorie_delta_pct=-0.2))
    assert loss["calories"] == pytest.approx(2662.1 * 0.8, abs=0.5)


def test_macros_are_calculated_from_calories():
    norm = calculate_norm(profile(), goal())
    total = norm["protein_g"] * 4 + norm["fat_g"] * 9 + norm["carbs_g"] * 4
    assert total == pytest.approx(norm["calories"], abs=1.0)


def test_entry_balance_and_totals():
    entry = SimpleNamespace(
        norm_calories=2000.0,
        norm_protein_g=100.0,
        norm_fat_g=70.0,
        norm_carbs_g=200.0,
        total_calories=1500.0,
        total_protein_g=80.0,
        total_fat_g=60.0,
        total_carbs_g=150.0,
    )
    assert entry_totals(entry)["calories"] == 1500.0
    balance = entry_balance(entry)
    assert balance["calories"] == -500.0
    assert balance["carbs_g"] == -50.0
