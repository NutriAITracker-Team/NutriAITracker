import base64
import json
import logging
import re
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class AIError(Exception):
    pass


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _parse_json(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise AIError("ИИ вернул ответ не в формате JSON") from exc
    if not isinstance(parsed, dict):
        raise AIError("ИИ вернул JSON неверной структуры")
    return parsed


def _openai_chat(messages: list[dict], max_tokens: int = 900) -> tuple[dict, dict]:
    if not settings.ai_api_key:
        raise AIError("Не задан AI_API_KEY")

    url = f"{settings.ai_base_url.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {settings.ai_api_key}"}
    payload = {
        "model": settings.ai_model,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object"},
    }

    with httpx.Client(timeout=settings.ai_timeout_seconds) as client:
        response = client.post(url, headers=headers, json=payload)
        if response.status_code == 400 and "response_format" in payload:
            payload.pop("response_format", None)
            response = client.post(url, headers=headers, json=payload)

    if response.status_code >= 400:
        raise AIError(f"ИИ-сервис вернул HTTP {response.status_code}: {response.text[:300]}")

    data = response.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AIError("ИИ-сервис вернул неожиданный ответ") from exc
    return _parse_json(content), data


def _mock_meal_analysis(image_bytes: bytes) -> dict:
    dishes = [
        {
            "name": "Куриная грудка с рисом",
            "portion_grams": 250.0,
            "calories": 420.0,
            "protein_g": 35.0,
            "fat_g": 8.0,
            "carbs_g": 50.0,
            "confidence": 0.87,
        },
        {
            "name": "Овсянка с ягодами",
            "portion_grams": 300.0,
            "calories": 310.0,
            "protein_g": 11.0,
            "fat_g": 7.0,
            "carbs_g": 49.0,
            "confidence": 0.78,
        },
        {
            "name": "Салат с тунцом",
            "portion_grams": 220.0,
            "calories": 260.0,
            "protein_g": 24.0,
            "fat_g": 12.0,
            "carbs_g": 14.0,
            "confidence": 0.74,
        },
    ]
    index = sum(image_bytes[:256]) % len(dishes)
    dish = dishes[index]
    return {
        "dishes": [dish],
        "confidence": dish["confidence"],
        "model_name": "mock-ai",
        "raw_response": {"provider": "mock", "selected_dish": dish["name"]},
    }


def _normalize_meal_analysis(parsed: dict, raw: dict, model_name: str) -> dict:
    dishes = parsed.get("dishes")
    if not isinstance(dishes, list) or not dishes:
        raise AIError("ИИ не распознал блюда на фото")

    normalized: list[dict] = []
    for item in dishes:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "Блюдо").strip()[:255] or "Блюдо"
        normalized.append(
            {
                "name": name,
                "portion_grams": round(max(_to_float(item.get("portion_grams")), 0.1), 1),
                "calories": round(max(_to_float(item.get("calories")), 0.0), 1),
                "protein_g": round(max(_to_float(item.get("protein_g")), 0.0), 1),
                "fat_g": round(max(_to_float(item.get("fat_g")), 0.0), 1),
                "carbs_g": round(max(_to_float(item.get("carbs_g")), 0.0), 1),
                "confidence": round(
                    _clamp(_to_float(item.get("confidence"), _to_float(parsed.get("confidence"), 0.5)), 0.0, 1.0),
                    3,
                ),
            }
        )

    if not normalized:
        raise AIError("ИИ не вернул ни одного блюда")

    confidence = round(sum(dish["confidence"] for dish in normalized) / len(normalized), 3)
    return {
        "name": ", ".join(dish["name"] for dish in normalized)[:255],
        "portion_grams": round(sum(dish["portion_grams"] for dish in normalized), 1),
        "calories": round(sum(dish["calories"] for dish in normalized), 1),
        "protein_g": round(sum(dish["protein_g"] for dish in normalized), 1),
        "fat_g": round(sum(dish["fat_g"] for dish in normalized), 1),
        "carbs_g": round(sum(dish["carbs_g"] for dish in normalized), 1),
        "confidence": confidence,
        "detected_dishes": normalized,
        "raw_response": raw,
        "model_name": model_name,
    }


def analyze_meal_image(image_bytes: bytes, mime_type: str, context: dict) -> dict:
    provider = settings.ai_provider.lower()
    if provider == "mock":
        return _normalize_meal_analysis(
            _mock_meal_analysis(image_bytes),
            {"provider": "mock"},
            "mock-ai",
        )

    if provider not in {"openai", "openai_compatible"}:
        raise AIError(f"Неизвестный AI_PROVIDER: {settings.ai_provider}")

    data_url = f"data:{mime_type};base64,{base64.b64encode(image_bytes).decode('ascii')}"
    system_prompt = (
        "Ты — нутрициолог и компьютерное зрение. Проанализируй фотографию еды. "
        "Верни строго JSON без пояснений. Оцени массу порции и КБЖУ. "
        "Если на фото несколько блюд, перечисли каждое отдельно."
    )
    user_prompt = (
        "Контекст пользователя (не обязателен для распознавания): "
        f"{json.dumps(context, ensure_ascii=False)}.\n\n"
        "Формат ответа:\n"
        '{"dishes":[{"name":"название","portion_grams":250,'
        '"calories":420,"protein_g":35,"fat_g":8,"carbs_g":50,'
        '"confidence":0.87}],"confidence":0.87}\n'
        "Все числа положительные. confidence — от 0 до 1."
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": user_prompt},
                {"type": "image_url", "image_url": {"url": data_url}},
            ],
        },
    ]
    parsed, raw = _openai_chat(messages, max_tokens=900)
    model_name = raw.get("model", settings.ai_model)
    return _normalize_meal_analysis(parsed, raw, model_name)


def _mock_recommendation(context: dict) -> dict:
    balance = context.get("balance") or {}
    calories = balance.get("calories") or {}
    protein = balance.get("protein_g") or {}
    calorie_delta = _to_float(calories.get("delta"))
    protein_delta = _to_float(protein.get("delta"))

    if calorie_delta < -200:
        summary = f"Сегодня дефицит около {abs(calorie_delta):.0f} ккал. Это нормально для цели снижения веса, но не допускайте слишком большого недобора."
    elif calorie_delta > 200:
        summary = f"Сегодня профицит около {calorie_delta:.0f} ккал. Стоит уменьшить порции или добавить активности."
    else:
        summary = "Калорийность близка к суточной норме. Продолжайте в том же режиме."

    nutrition_advice = [
        "Следите за достаточным количеством овощей и клетчатки.",
        "Распределяйте белок равномерно между приёмами пищи.",
    ]
    if protein_delta < -20:
        nutrition_advice.insert(0, "Добавьте белковый продукт: творог, курицу, рыбу или яйца.")
    if calorie_delta > 200:
        nutrition_advice.insert(0, "Уменьшите калорийность следующего приёма пищи на 150–200 ккал.")

    return {
        "summary": summary,
        "nutrition_advice": nutrition_advice,
        "activity_advice": [
            "Пройдите 2000–3000 шагов после еды.",
            "Сделайте 10-минутную разминку или растяжку.",
        ],
        "recipes": [
            {
                "title": "Творог с ягодами",
                "description": "Быстрый белковый перекус",
                "calories": 220,
                "protein_g": 25,
                "fat_g": 6,
                "carbs_g": 18,
                "ingredients": ["творог 200 г", "ягоды 80 г"],
                "steps": ["Смешать творог с ягодами."],
            },
            {
                "title": "Омлет с овощами",
                "description": "Сбалансированный завтрак",
                "calories": 280,
                "protein_g": 20,
                "fat_g": 18,
                "carbs_g": 9,
                "ingredients": ["2 яйца", "помидор", "перец", "зелень"],
                "steps": ["Взбить яйца.", "Обжарить овощи.", "Залить яйцами и готовить 5 минут."],
            },
        ],
    }


def _normalize_recommendation(parsed: dict, raw: dict, model_name: str) -> dict:
    def as_string_list(value: Any) -> list[str]:
        if not isinstance(value, list):
            return []
        return [str(item).strip() for item in value if str(item).strip()]

    recipes: list[dict] = []
    raw_recipes = parsed.get("recipes")
    if isinstance(raw_recipes, list):
        for item in raw_recipes:
            if not isinstance(item, dict):
                continue
            recipes.append(
                {
                    "title": str(item.get("title") or "Рецепт")[:120],
                    "description": str(item.get("description") or "")[:500] or None,
                    "calories": round(_to_float(item.get("calories")), 1),
                    "protein_g": round(_to_float(item.get("protein_g")), 1),
                    "fat_g": round(_to_float(item.get("fat_g")), 1),
                    "carbs_g": round(_to_float(item.get("carbs_g")), 1),
                    "ingredients": as_string_list(item.get("ingredients")),
                    "steps": as_string_list(item.get("steps")),
                }
            )

    content = {
        "summary": str(parsed.get("summary") or "").strip(),
        "nutrition_advice": as_string_list(parsed.get("nutrition_advice")),
        "activity_advice": as_string_list(parsed.get("activity_advice")),
        "recipes": recipes,
    }
    return {"content": content, "model_name": model_name, "raw_response": raw}


def generate_recommendation_content(context: dict) -> dict:
    provider = settings.ai_provider.lower()
    if provider == "mock":
        content = _mock_recommendation(context)
        return {"content": content, "model_name": "mock-ai", "raw_response": {"provider": "mock"}}

    if provider not in {"openai", "openai_compatible"}:
        raise AIError(f"Неизвестный AI_PROVIDER: {settings.ai_provider}")

    system_prompt = (
        "Ты — персональный нутрициолог. На основе цели, нормы КБЖУ, фактического рациона "
        "и баланса дай короткие практичные рекомендации на русском языке. "
        "Верни строго JSON без пояснений."
    )
    user_prompt = (
        f"Данные пользователя: {json.dumps(context, ensure_ascii=False)}.\n\n"
        "Формат ответа:\n"
        '{"summary":"краткий вывод",'
        '"nutrition_advice":["совет 1","совет 2"],'
        '"activity_advice":["совет 1"],'
        '"recipes":[{"title":"название","description":"описание",'
        '"calories":320,"protein_g":25,"fat_g":10,"carbs_g":35,'
        '"ingredients":["..."],"steps":["..."]}]}'
    )
    parsed, raw = _openai_chat(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=1200,
    )
    model_name = raw.get("model", settings.ai_model)
    return _normalize_recommendation(parsed, raw, model_name)
