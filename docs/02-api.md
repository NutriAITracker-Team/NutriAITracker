# REST API NutriAI Tracker

Контракт API для мобильного приложения и эмулятора Raspberry Pi.
Backend реализован на FastAPI в папке `backend/`; Swagger UI доступен по адресу
<http://localhost:8000/docs>.

---

## 1. Общие правила

### 1.1. Базовый URL

| Среда | URL |
|---|---|
| Windows / WSL / браузер | `http://localhost:8000/api/v1` |
| Android-эмулятор | `http://10.0.2.2:8000/api/v1` |
| Raspberry Pi / другой ПК в локальной сети | `http://<IP-компьютера>:8000/api/v1` |
| Production | `https://api.example.com/api/v1` |

`10.0.2.2` — специальный адрес: из Android-эмулятора он указывает на `localhost`
компьютера, на котором запущен эмулятор. В реальном телефоне нужно использовать
IP компьютера в локальной сети, например `192.168.1.50`.

### 1.2. Форматы

- JSON: `Content-Type: application/json`.
- Загрузка фото: `multipart/form-data`.
- Даты: `YYYY-MM-DD` (например, `2026-10-25`).
- Дата-время: ISO 8601 с часовым поясом (например, `2026-10-25T14:30:00+05:00`).
- Часовой пояс сервера задаётся переменной `APP_TIMEZONE` (по умолчанию `Asia/Yekaterinburg`).

### 1.3. Авторизация

Все эндпоинты, кроме `/auth/*` и `/health`, требуют заголовок:

```
Authorization: Bearer <access_token>
```

Токены:

- `access_token` — живёт 30 минут;
- `refresh_token` — живёт 7 дней.

JWT содержит:

```json
{
  "sub": "UUID пользователя",
  "email": "user@example.com",
  "role": "user",
  "type": "access",
  "iat": 1761380000,
  "exp": 1761381800,
  "jti": "UUID токена"
}
```

### 1.4. Формат ошибок

Успешные ответы возвращают объект или массив напрямую. Ошибки — единый конверт:

```json
{
  "error": {
    "code": "FUTURE_DATE",
    "message": "Нельзя вносить данные за будущую дату",
    "field": "entry_date",
    "details": null,
    "request_id": "req_01J8Z6K3"
  }
}
```

`field` указывается, если ошибка связана с конкретным полем. `details` может содержать
список ошибок валидации. Backend приводит ошибки FastAPI к этому формату.

### 1.5. Коды ответов

| Код | Когда используется |
|---|---|
| `200 OK` | Успешный GET/PATCH/PUT, а также бизнес-отказ автомата |
| `201 Created` | Создан пользователь, блюдо |
| `202 Accepted` | Задача ИИ поставлена в очередь |
| `204 No Content` | Успешное удаление / выход |
| `400 Bad Request` | Некорректный запрос |
| `401 Unauthorized` | Нет токена / токен неверный / истёк |
| `403 Forbidden` | Аккаунт отключён |
| `404 Not Found` | Объект не найден или принадлежит другому пользователю |
| `409 Conflict` | Нарушение бизнес-правила (Email занят, профиль не заполнен) |
| `413 Payload Too Large` | Фото больше 10 МБ |
| `415 Unsupported Media Type` | Не JPEG/PNG/WEBP |
| `422 Unprocessable Entity` | Ошибка валидации полей, будущая дата |
| `423 Locked` | Аккаунт временно заблокирован после 5 попыток |
| `500 Internal Server Error` | Внутренняя ошибка |
| `503 Service Unavailable` | Недоступна БД/Redis или очередь Celery |

---

## 2. Сводная таблица эндпоинтов

| Метод | Путь | Назначение | Авторизация |
|---|---|---|---|
| GET | `/health` | Проверка работоспособности | Нет |
| GET | `/health/live` | Процесс жив | Нет |
| POST | `/auth/register` | Регистрация + автоматический вход | Нет |
| POST | `/auth/login` | Вход по Email и паролю | Нет |
| POST | `/auth/refresh` | Обновление пары токенов | Нет |
| POST | `/auth/logout` | Выход | Да |
| GET | `/users/me` | Текущий пользователь | Да |
| GET | `/goals` | Справочник целей | Да |
| GET | `/profile` | Профиль + норма | Да |
| PUT | `/profile` | Создать/полностью обновить профиль | Да |
| PATCH | `/profile` | Частично обновить профиль | Да |
| GET | `/profile/norm` | Рассчитанная суточная норма | Да |
| PUT | `/profile/goal` | Выбрать/сменить цель | Да |
| DELETE | `/profile/goal` | Снять цель | Да |
| GET | `/daily-entries` | Список дней за период | Да |
| GET | `/daily-entries/{date}` | Полная дневная запись | Да |
| PUT | `/daily-entries/{date}` | Создать/обновить день | Да |
| PATCH | `/daily-entries/{date}` | Частично обновить день | Да |
| GET | `/daily-entries/{date}/summary` | Итоги дня и статус перекуса | Да |
| POST | `/daily-entries/{date}/meals/photo` | Загрузить фото еды | Да |
| POST | `/daily-entries/{date}/meals` | Добавить блюдо вручную | Да |
| GET | `/daily-entries/{date}/meals` | Блюда за день | Да |
| GET | `/meals/{meal_id}` | Блюдо + статус анализа | Да |
| PATCH | `/meals/{meal_id}` | Ручная корректировка | Да |
| DELETE | `/meals/{meal_id}` | Удалить блюдо | Да |
| POST | `/daily-entries/{date}/recommendations` | Запустить генерацию рекомендаций | Да |
| GET | `/daily-entries/{date}/recommendations` | История рекомендаций за день | Да |
| GET | `/recommendations/{id}` | Рекомендация + статус | Да |
| POST | `/snack/requests` | Запрос перекуса с автомата | Да |
| GET | `/snack/status` | Текущий статус без записи в журнал | Да |
| GET | `/stats/calendar` | Календарь за месяц | Да |

---

## 3. Служебные эндпоинты

### GET `/health`

Проверяет БД и Redis. Не требует токена.

**200 OK**

```json
{
  "status": "ok",
  "database": "ok",
  "redis": "ok",
  "version": "0.1.0",
  "time": "2026-10-25T14:30:00+05:00"
}
```

Если БД недоступна — `503 Service Unavailable`:

```json
{
  "status": "degraded",
  "database": "error",
  "redis": "ok",
  "version": "0.1.0"
}
```

### GET `/health/live`

Всегда `200 OK`, если процесс FastAPI запущен. Нужен для Docker healthcheck.

```json
{"status": "alive"}
```

---

## 4. Аутентификация

### POST `/auth/register`

Регистрация посетителя. Создаёт `users`, сразу выдаёт токены (автоматический вход).
Профиль на этом шаге ещё не создаётся.

**Запрос**

```json
{
  "email": "user@example.com",
  "password": "Secret123!",
  "password_confirm": "Secret123!"
}
```

Правила:

- Email корректный и уникальный (без учёта регистра).
- Пароль от 8 до 72 символов, минимум одна буква и одна цифра.
- `password` и `password_confirm` совпадают.

**201 Created**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": "5f0c2a7e-3b1d-4a8f-9c2e-1a2b3c4d5e6f",
    "email": "user@example.com",
    "role": "user",
    "created_at": "2026-10-25T14:30:00+05:00"
  }
}
```

**Ошибки**

| Код | `code` | Причина |
|---|---|---|
| 409 | `EMAIL_ALREADY_EXISTS` | Email уже зарегистрирован |
| 422 | `VALIDATION_ERROR` | Пароль слабый, Email неверный, пароли не совпадают |

---

### POST `/auth/login`

**Запрос**

```json
{
  "email": "user@example.com",
  "password": "Secret123!"
}
```

**200 OK** — такой же ответ, как у регистрации (токены + пользователь).

**Ошибки**

| Код | `code` | Причина |
|---|---|---|
| 401 | `INVALID_CREDENTIALS` | Неверный Email или пароль |
| 403 | `ACCOUNT_DISABLED` | `is_active = false` |
| 423 | `ACCOUNT_LOCKED` | 5 неудачных попыток, блокировка на 15 минут |

После успешного входа `failed_login_attempts` сбрасывается в 0.

---

### POST `/auth/refresh`

**Запрос**

```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
}
```

**200 OK**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

**401 Unauthorized** — токен истёк, неверная подпись или это не refresh-токен.

---

### POST `/auth/logout`

**204 No Content.**

В MVP refresh-токены stateless, поэтому сервер просто подтверждает выход.
Клиент обязан удалить оба токена из хранилища. В production можно добавить
таблицу `refresh_tokens` для отзыва.

---

### GET `/users/me`

**200 OK**

```json
{
  "id": "5f0c2a7e-3b1d-4a8f-9c2e-1a2b3c4d5e6f",
  "email": "user@example.com",
  "role": "user",
  "is_active": true,
  "created_at": "2026-10-25T14:30:00+05:00",
  "last_login_at": "2026-10-25T14:31:00+05:00",
  "profile_complete": true
}
```

`profile_complete = true`, если заполнены возраст, рост, вес, образ жизни и цель.

---

## 5. Цели и профиль

### GET `/goals`

**200 OK**

```json
{
  "items": [
    {
      "code": "weight_loss",
      "title_ru": "Снижение веса",
      "description": "Умеренный дефицит калорий 20% от TDEE.",
      "calorie_delta_pct": -0.20,
      "macros": {
        "protein_pct": 0.30,
        "fat_pct": 0.30,
        "carb_pct": 0.40
      }
    },
    {
      "code": "muscle_gain",
      "title_ru": "Набор мышечной массы",
      "description": "Профицит калорий 15% от TDEE.",
      "calorie_delta_pct": 0.15,
      "macros": {
        "protein_pct": 0.30,
        "fat_pct": 0.25,
        "carb_pct": 0.45
      }
    }
  ]
}
```

---

### GET `/profile`

**200 OK**

```json
{
  "user_id": "5f0c2a7e-3b1d-4a8f-9c2e-1a2b3c4d5e6f",
  "age": 22,
  "height_cm": 180.0,
  "weight_kg": 75.5,
  "sex": "male",
  "lifestyle": "moderate",
  "goal": {
    "id": 1,
    "code": "weight_loss",
    "title_ru": "Снижение веса"
  },
  "target_weight_kg": 70.0,
  "daily_norm": {
    "bmr": 1775.0,
    "activity_factor": 1.55,
    "tdee": 2751.3,
    "calorie_delta_pct": -0.20,
    "calories": 2201.0,
    "protein_g": 165.1,
    "fat_g": 73.4,
    "carbs_g": 220.1
  },
  "is_complete": true,
  "created_at": "2026-10-25T14:35:00+05:00",
  "updated_at": "2026-10-25T14:35:00+05:00"
}
```

Если профиль ещё не создан — `404 PROFILE_NOT_FOUND`.
Если профиль создан, но цель не выбрана — `goal: null`, `daily_norm: null`,
`is_complete: false`.

---

### PUT `/profile`

Создаёт профиль или полностью его заменяет (upsert).

**Запрос**

```json
{
  "age": 22,
  "height_cm": 180.0,
  "weight_kg": 75.5,
  "sex": "male",
  "lifestyle": "moderate",
  "goal_code": "weight_loss",
  "target_weight_kg": 70.0
}
```

Обязательные поля: `age`, `height_cm`, `weight_kg`, `lifestyle`.
Необязательные: `sex`, `goal_code`, `target_weight_kg`.

**200 OK** — объект профиля, как в `GET /profile`.

**Ошибки**

| Код | `code` | Причина |
|---|---|---|
| 404 | `GOAL_NOT_FOUND` | Неизвестный `goal_code` |
| 422 | `VALIDATION_ERROR` | Отрицательные/нулевые значения, неверный `lifestyle` |

При изменении профиля норма пересчитывается. Если сегодняшняя дневная запись уже
существует, её `norm_*` обновляются. Прошлые дни не меняются.

---

### PATCH `/profile`

Частичное обновление. Можно передать только изменяемые поля.

```json
{
  "weight_kg": 74.8
}
```

**200 OK** — обновлённый профиль. **404** — профиля ещё нет (сначала `PUT /profile`).

---

### GET `/profile/norm`

**200 OK**

```json
{
  "bmr": 1775.0,
  "activity_factor": 1.55,
  "tdee": 2751.3,
  "calorie_delta_pct": -0.20,
  "calories": 2201.0,
  "protein_g": 165.1,
  "fat_g": 73.4,
  "carbs_g": 220.1,
  "calculated_at": "2026-10-25T14:36:00+05:00"
}
```

**409 PROFILE_INCOMPLETE** — не хватает данных:

```json
{
  "error": {
    "code": "PROFILE_INCOMPLETE",
    "message": "Заполните профиль и выберите цель",
    "field": null,
    "details": {
      "missing": ["goal_code"]
    },
    "request_id": "req_01J8Z6K3"
  }
}
```

---

### PUT `/profile/goal`

Выбор или смена цели.

**Запрос**

```json
{
  "goal_code": "muscle_gain"
}
```

**200 OK** — профиль с новой целью и пересчитанной нормой.

Правило: при смене цели пересчитывается норма **только для сегодняшнего дня**.
История остаётся неизменной.

---

### DELETE `/profile/goal`

Снимает выбранную цель. Тело запроса не нужно.

**200 OK** — профиль без цели. Пока цель не выбрана, создание дневных записей,
анализ фото и рекомендации недоступны (`PROFILE_INCOMPLETE`).

---

## 6. Дневные записи

### GET `/daily-entries`

Список дней за период. Параметры:

- `date_from` — `YYYY-MM-DD`, по умолчанию первый день текущего месяца;
- `date_to` — `YYYY-MM-DD`, по умолчанию сегодня.

Максимальный диапазон — 366 дней. `date_from <= date_to`.

**200 OK**

```json
{
  "items": [
    {
      "date": "2026-10-24",
      "is_filled": true,
      "weight_kg": 75.2,
      "steps": 9100,
      "total_calories": 1980.0,
      "norm_calories": 2201.0
    },
    {
      "date": "2026-10-25",
      "is_filled": true,
      "weight_kg": 75.0,
      "steps": 8000,
      "total_calories": 1450.0,
      "norm_calories": 2201.0
    }
  ]
}
```

`is_filled = true`, если есть хотя бы один показатель или хотя бы одно блюдо.
День, созданный автоматически запросом от автомата, но без данных, считается незаполненным.

---

### GET `/daily-entries/{date}`

Полная дневная запись — основной экран дашборда.

**200 OK**

```json
{
  "id": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d",
  "date": "2026-10-25",
  "weight_kg": 75.0,
  "steps": 8000,
  "pulse": {
    "avg": 72,
    "min": 60,
    "max": 110
  },
  "wellbeing": "Чувствую себя хорошо",
  "norm": {
    "calories": 2201.0,
    "protein_g": 165.1,
    "fat_g": 73.4,
    "carbs_g": 220.1
  },
  "totals": {
    "calories": 1450.0,
    "protein_g": 90.0,
    "fat_g": 50.0,
    "carbs_g": 160.0
  },
  "balance": {
    "calories": -751.0,
    "protein_g": -75.1,
    "fat_g": -23.4,
    "carbs_g": -60.1
  },
  "meals": [
    {
      "id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
      "meal_type": "lunch",
      "name": "Куриная грудка с рисом",
      "portion_grams": 250.0,
      "calories": 420.0,
      "protein_g": 35.0,
      "fat_g": 8.0,
      "carbs_g": 50.0,
      "analysis_status": "completed",
      "is_corrected": false
    }
  ],
  "recommendation": {
    "id": "c3d4e5f6-a7b8-4c9d-0e1f-2a3b4c5d6e7f",
    "status": "completed",
    "created_at": "2026-10-25T19:00:00+05:00"
  },
  "snack": {
    "allowed": true,
    "remaining_calories": 751.0
  },
  "created_at": "2026-10-25T08:00:00+05:00",
  "updated_at": "2026-10-25T19:00:00+05:00"
}
```

Пояснения:

- `balance = totals − norm`. Отрицательное значение — дефицит, положительное — профицит.
- `recommendation` — последняя рекомендация за день или `null`.
- `snack.allowed` считается по правилу `totals.calories <= norm.calories`.
- Если норма не рассчитана, `norm` и `snack` равны `null`.

**404 ENTRY_NOT_FOUND** — записи за дату нет.

---

### PUT `/daily-entries/{date}`

Создаёт или полностью обновляет показатели дня. Дату в теле передавать не нужно —
она берётся из URL.

**Запрос**

```json
{
  "weight_kg": 75.0,
  "steps": 8000,
  "pulse_avg": 72,
  "pulse_min": 60,
  "pulse_max": 110,
  "wellbeing": "Чувствую себя хорошо"
}
```

Все поля необязательные, но хотя бы одно должно быть передано.

**200 OK** — полная дневная запись, как в `GET /daily-entries/{date}`.

Правила:

1. Дата не может быть будущей → `422 FUTURE_DATE`.
2. Вес, пульс — положительные; шаги >= 0.
3. `pulse_min <= pulse_avg <= pulse_max`.
4. Если записи ещё нет, она создаётся, и в неё записывается текущая норма КБЖУ.
5. Если профиль не заполнен полностью → `409 PROFILE_INCOMPLETE`.

**Ошибки**

| Код | `code` | Причина |
|---|---|---|
| 409 | `PROFILE_INCOMPLETE` | Нельзя рассчитать норму |
| 422 | `FUTURE_DATE` | Дата в будущем |
| 422 | `VALIDATION_ERROR` | Неверные значения полей |

---

### PATCH `/daily-entries/{date}`

Частичное обновление. Тело — только изменяемые поля. **404**, если записи нет.

**200 OK** — полная дневная запись.

---

### GET `/daily-entries/{date}/summary`

Короткая сводка для дашборда и проверки лимита.

**200 OK**

```json
{
  "date": "2026-10-25",
  "norm_calories": 2201.0,
  "consumed_calories": 1450.0,
  "remaining_calories": 751.0,
  "consumed_percent": 65.9,
  "status": "WITHIN_LIMIT",
  "snack_allowed": true
}
```

`status`:

- `WITHIN_LIMIT` — `consumed <= norm`;
- `LIMIT_EXCEEDED` — `consumed > norm`;
- `PROFILE_INCOMPLETE` — нет нормы.

---

## 7. Приёмы пищи и анализ фото

### POST `/daily-entries/{date}/meals/photo`

Загрузка фотографии. `Content-Type: multipart/form-data`.

| Поле | Тип | Обязательно | Описание |
|---|---|---|---|
| `photo` | file | Да | JPEG, PNG или WEBP, до 10 МБ |
| `meal_type` | string | Да | `breakfast`, `lunch`, `dinner`, `snack` |

Пример через `curl`:

```bash
curl -X POST "http://localhost:8000/api/v1/daily-entries/2026-10-25/meals/photo" \
  -H "Authorization: Bearer $TOKEN" \
  -F "photo=@lunch.jpg" \
  -F "meal_type=lunch"
```

**202 Accepted**

```json
{
  "meal_id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "analysis_id": "d4e5f6a7-b8c9-4d0e-1f2a-3b4c5d6e7f80",
  "analysis_status": "pending",
  "poll_url": "/api/v1/meals/b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "estimated_seconds": 15
}
```

Что происходит на сервере:

1. Проверка MIME-типа и сигнатуры файла (не только расширения).
2. Сохранение файла в `media/meals/YYYY/MM/DD/<uuid>.<ext>`.
3. `INSERT meals` со статусом `pending`, пищевые поля `NULL`.
4. `INSERT ai_analysis` со статусом `pending`.
5. Постановка задачи Celery в Redis.
6. Ответ `202` клиенту.

Android опрашивает `poll_url` каждые 2 секунды, максимум 30 секунд.

**Ошибки**

| Код | `code` | Причина |
|---|---|---|
| 413 | `FILE_TOO_LARGE` | Файл больше 10 МБ |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | Не JPEG/PNG/WEBP |
| 422 | `FUTURE_DATE` | Дата в будущем |
| 422 | `VALIDATION_ERROR` | Не передан `meal_type` |

---

### POST `/daily-entries/{date}/meals`

Добавление блюда вручную, без фото. Используется, если ИИ не смог распознать блюдо
или пользователь хочет ввести данные сам.

**Запрос**

```json
{
  "meal_type": "snack",
  "name": "Яблоко",
  "portion_grams": 150.0,
  "calories": 78.0,
  "protein_g": 0.4,
  "fat_g": 0.2,
  "carbs_g": 20.6
}
```

Все поля обязательны и положительные (кроме БЖУ — они могут быть 0).

**201 Created**

```json
{
  "id": "e5f6a7b8-c9d0-4e1f-2a3b-4c5d6e7f8091",
  "daily_entry_id": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d",
  "date": "2026-10-25",
  "meal_type": "snack",
  "name": "Яблоко",
  "photo_url": null,
  "portion_grams": 150.0,
  "calories": 78.0,
  "protein_g": 0.4,
  "fat_g": 0.2,
  "carbs_g": 20.6,
  "source": "manual",
  "analysis_status": "completed",
  "is_corrected": false,
  "confidence": null,
  "needs_review": false,
  "created_at": "2026-10-25T15:00:00+05:00",
  "updated_at": "2026-10-25T15:00:00+05:00"
}
```

Если дневной записи ещё нет, сервер создаёт её автоматически (при заполненном профиле).
Итоги дня пересчитываются триггером БД.

---

### GET `/daily-entries/{date}/meals`

**200 OK**

```json
{
  "items": [
    {
      "id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
      "meal_type": "lunch",
      "name": "Куриная грудка с рисом",
      "portion_grams": 250.0,
      "calories": 420.0,
      "protein_g": 35.0,
      "fat_g": 8.0,
      "carbs_g": 50.0,
      "analysis_status": "completed",
      "is_corrected": false
    }
  ]
}
```

---

### GET `/meals/{meal_id}`

Используется для опроса статуса анализа.

**200 OK, анализ завершён**

```json
{
  "id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "daily_entry_id": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d",
  "date": "2026-10-25",
  "meal_type": "lunch",
  "name": "Куриная грудка с рисом",
  "photo_url": "/media/meals/2026/10/25/b2c3d4e5.jpg",
  "portion_grams": 250.0,
  "calories": 420.0,
  "protein_g": 35.0,
  "fat_g": 8.0,
  "carbs_g": 50.0,
  "source": "ai",
  "analysis_status": "completed",
  "is_corrected": false,
  "confidence": 0.87,
  "needs_review": false,
  "analysis_error": null,
  "created_at": "2026-10-25T13:00:00+05:00",
  "updated_at": "2026-10-25T13:00:12+05:00"
}
```

**200 OK, анализ ещё идёт**

```json
{
  "id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "date": "2026-10-25",
  "meal_type": "lunch",
  "name": null,
  "photo_url": "/media/meals/2026/10/25/b2c3d4e5.jpg",
  "portion_grams": null,
  "calories": null,
  "protein_g": null,
  "fat_g": null,
  "carbs_g": null,
  "source": "ai",
  "analysis_status": "processing",
  "is_corrected": false,
  "confidence": null,
  "needs_review": false,
  "analysis_error": null,
  "created_at": "2026-10-25T13:00:00+05:00",
  "updated_at": "2026-10-25T13:00:02+05:00"
}
```

**200 OK, ошибка ИИ**

```json
{
  "id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
  "date": "2026-10-25",
  "meal_type": "lunch",
  "name": null,
  "photo_url": "/media/meals/2026/10/25/b2c3d4e5.jpg",
  "portion_grams": null,
  "calories": null,
  "protein_g": null,
  "fat_g": null,
  "carbs_g": null,
  "source": "ai",
  "analysis_status": "failed",
  "is_corrected": false,
  "confidence": null,
  "needs_review": true,
  "analysis_error": "Не удалось распознать блюдо. Введите данные вручную.",
  "created_at": "2026-10-25T13:00:00+05:00",
  "updated_at": "2026-10-25T13:00:15+05:00"
}
```

`needs_review = true`, если `confidence < 0.5` или анализ завершился ошибкой.
В этом случае Android предлагает форму ручного ввода.

`photo_url` — относительный путь. Клиент добавляет свой базовый URL
(`http://10.0.2.2:8000` для эмулятора).

---

### PATCH `/meals/{meal_id}`

Ручная корректировка данных ИИ. Можно изменить название, массу и КБЖУ.

**Запрос**

```json
{
  "name": "Куриная грудка с рисом",
  "portion_grams": 150.0,
  "calories": 315.0,
  "protein_g": 26.0,
  "fat_g": 6.0,
  "carbs_g": 37.0
}
```

Все поля необязательные, но хотя бы одно должно быть передано.

Правила:

- Разрешено только для `analysis_status = completed` или `failed`.
- Если анализ ещё идёт (`pending`/`processing`) → `409 ANALYSIS_IN_PROGRESS`.
- Если после изменения не хватает данных для `completed` → `422 INCOMPLETE_MEAL_DATA`.
- Если блюдо было в статусе `failed` и после корректировки заполнены все поля,
  сервер переводит его в `completed`, и оно начинает учитываться в итогах дня.
- Устанавливаются `is_corrected = true` и `corrected_at = now()`.
- Итоги дня пересчитываются триггером.

**200 OK**

```json
{
  "meal": {
    "id": "b2c3d4e5-f6a7-4b8c-9d0e-1f2a3b4c5d6e",
    "name": "Куриная грудка с рисом",
    "portion_grams": 150.0,
    "calories": 315.0,
    "protein_g": 26.0,
    "fat_g": 6.0,
    "carbs_g": 37.0,
    "analysis_status": "completed",
    "is_corrected": true,
    "corrected_at": "2026-10-25T13:05:00+05:00"
  },
  "daily_totals": {
    "calories": 1345.0,
    "protein_g": 81.0,
    "fat_g": 48.0,
    "carbs_g": 147.0
  }
}
```

---

### DELETE `/meals/{meal_id}`

**204 No Content.** Итоги дня пересчитываются автоматически. **404**, если блюда нет.

---

## 8. Рекомендации ИИ

### POST `/daily-entries/{date}/recommendations`

Запускает генерацию советов и рецептов в Celery.

Предусловия:

- профиль заполнен;
- за день есть хотя бы одно блюдо со статусом `completed`;
- дата не в будущем.

**202 Accepted**

```json
{
  "recommendation_id": "c3d4e5f6-a7b8-4c9d-0e1f-2a3b4c5d6e7f",
  "status": "pending",
  "poll_url": "/api/v1/recommendations/c3d4e5f6-a7b8-4c9d-0e1f-2a3b4c5d6e7f"
}
```

Идемпотентность:

- если по этому дню уже есть `pending`-рекомендация, возвращается она же с `200 OK`;
- если последняя рекомендация завершена менее 10 минут назад и рацион не менялся,
  возвращается она с `200 OK`;
- если после генерации блюда правили, создаётся новая рекомендация;
- иначе создаётся новая.

**409 PROFILE_INCOMPLETE** — профиль не заполнен.
**409 INSUFFICIENT_DATA** — за день нет записи или нет ни одного блюда со статусом `completed`.

---

### GET `/daily-entries/{date}/recommendations`

**200 OK**

```json
{
  "items": [
    {
      "id": "c3d4e5f6-a7b8-4c9d-0e1f-2a3b4c5d6e7f",
      "status": "completed",
      "created_at": "2026-10-25T19:00:00+05:00",
      "completed_at": "2026-10-25T19:00:08+05:00"
    }
  ]
}
```

---

### GET `/recommendations/{id}`

**200 OK, готово**

```json
{
  "id": "c3d4e5f6-a7b8-4c9d-0e1f-2a3b4c5d6e7f",
  "date": "2026-10-25",
  "status": "completed",
  "content": {
    "summary": "Сегодня небольшой дефицит калорий, но не хватает белков.",
    "nutrition_advice": [
      "Добавьте порцию творога или куриной грудки.",
      "Увеличьте количество овощей в ужине."
    ],
    "activity_advice": [
      "Пройдите ещё 2000 шагов.",
      "Сделайте 10-минутную разминку."
    ],
    "recipes": [
      {
        "title": "Творог с ягодами",
        "description": "Быстрый белковый перекус",
        "calories": 220.0,
        "protein_g": 25.0,
        "fat_g": 6.0,
        "carbs_g": 18.0,
        "ingredients": ["творог 200 г", "ягоды 80 г"],
        "steps": ["Смешать творог с ягодами."]
      }
    ]
  },
  "balance_snapshot": {
    "calories": {"norm": 2201.0, "actual": 1450.0, "delta": -751.0},
    "protein_g": {"norm": 165.1, "actual": 90.0, "delta": -75.1},
    "fat_g": {"norm": 73.4, "actual": 50.0, "delta": -23.4},
    "carbs_g": {"norm": 220.1, "actual": 160.0, "delta": -60.1}
  },
  "model_name": "gpt-4o-mini",
  "error_message": null,
  "created_at": "2026-10-25T19:00:00+05:00",
  "completed_at": "2026-10-25T19:00:08+05:00"
}
```

Пока идёт генерация, `status = pending` или `processing`, `content = null`.
Android опрашивает endpoint каждые 2 секунды.

---

## 9. Автомат перекусов (Raspberry Pi)

### POST `/snack/requests`

Главный эндпоинт настольного модуля. Требует JWT.

**Заголовки**

```
Authorization: Bearer <access_token>
X-Device-Id: rpi-emulator-01
```

**Тело (необязательно)**

```json
{
  "device_id": "rpi-emulator-01"
}
```

**200 OK, разрешено**

```json
{
  "allowed": true,
  "reason": "WITHIN_LIMIT",
  "message": "Перекус разрешён: дневной лимит калорий не превышен.",
  "date": "2026-10-25",
  "calories_consumed": 1450.0,
  "daily_norm": 2201.0,
  "remaining_calories": 751.0,
  "checked_at": "2026-10-25T14:30:00+05:00"
}
```

**200 OK, запрещено**

```json
{
  "allowed": false,
  "reason": "LIMIT_EXCEEDED",
  "message": "Перекус запрещён: дневной лимит калорий уже превышен.",
  "date": "2026-10-25",
  "calories_consumed": 2300.0,
  "daily_norm": 2201.0,
  "remaining_calories": -99.0,
  "checked_at": "2026-10-25T14:31:00+05:00"
}
```

**200 OK, профиль не заполнен**

```json
{
  "allowed": false,
  "reason": "PROFILE_INCOMPLETE",
  "message": "Сначала заполните профиль и выберите цель.",
  "date": "2026-10-25",
  "calories_consumed": 0.0,
  "daily_norm": 0.0,
  "remaining_calories": 0.0,
  "checked_at": "2026-10-25T14:32:00+05:00"
}
```

```json
{
  "allowed": false,
  "reason": "NO_NORM",
  "message": "Не удалось рассчитать дневную норму калорий.",
  "date": "2026-10-25",
  "calories_consumed": 0.0,
  "daily_norm": 0.0,
  "remaining_calories": 0.0,
  "checked_at": "2026-10-25T14:33:00+05:00"
}
```

Причины (`reason`):

- `WITHIN_LIMIT` — лимит не превышен;
- `LIMIT_EXCEEDED` — лимит превышен;
- `PROFILE_INCOMPLETE` — профиль не заполнен;
- `NO_NORM` — не удалось рассчитать норму.

Правило:

```
allowed = (calories_consumed <= daily_norm)
```

Если дневной записи за сегодня ещё нет, сервер создаёт её автоматически
(при заполненном профиле) и считает норму.

Каждый запрос пишется в `snack_requests` с `allowed`, `reason`, `device_id`, IP.

**Ошибки**

| Код | `code` | Причина |
|---|---|---|
| 401 | `TOKEN_INVALID` | Нет/неверный JWT |
| 401 | `TOKEN_EXPIRED` | Истёк access-токен |
| 500 | `INTERNAL_ERROR` | Ошибка сервера |

Бизнес-отказ (`allowed: false`) — это **не** HTTP-ошибка, поэтому возвращается `200`.
Эмулятор должен различать:

- `200` + `allowed: false` → закрыть заслонку, красный свет;
- `401` → попробовать обновить токен; если не вышло — красный свет;
- сеть недоступна / таймаут → закрыть заслонку, красный свет (требование надёжности).

---

### GET `/snack/status`

То же, что `POST /snack/requests`, но **не** пишет в журнал. Удобно для проверки
статуса при запуске эмулятора.

**200 OK**

```json
{
  "allowed": true,
  "reason": "WITHIN_LIMIT",
  "message": "Перекус разрешён: дневной лимит калорий не превышен.",
  "date": "2026-10-25",
  "calories_consumed": 1450.0,
  "daily_norm": 2201.0,
  "remaining_calories": 751.0,
  "checked_at": "2026-10-25T14:30:00+05:00"
}
```

---

## 10. Статистика

### GET `/stats/calendar`

Параметры:

- `year` — например, `2026`;
- `month` — от `1` до `12`.

**200 OK**

```json
{
  "year": 2026,
  "month": 10,
  "days": [
    {
      "date": "2026-10-01",
      "is_filled": true,
      "has_meals": true,
      "weight_kg": 75.2,
      "steps": 9100,
      "total_calories": 1980.0,
      "norm_calories": 2201.0
    },
    {
      "date": "2026-10-02",
      "is_filled": false,
      "has_meals": false,
      "weight_kg": null,
      "steps": null,
      "total_calories": 0.0,
      "norm_calories": 2201.0
    }
  ]
}
```

Возвращаются все дни месяца. Заполненные визуально отличаются от незаполненных —
это требование ТЗ к календарю.

---

## 11. Перечисления

### `lifestyle`

| Значение | Коэффициент | Смысл |
|---|---|---|
| `sedentary` | 1.20 | Сидячий образ жизни |
| `light` | 1.375 | Лёгкая активность |
| `moderate` | 1.55 | Умеренная активность |
| `active` | 1.725 | Высокая активность |
| `very_active` | 1.90 | Очень высокая активность |

### `meal_type`

`breakfast`, `lunch`, `dinner`, `snack`.

### `analysis_status`

`pending`, `processing`, `completed`, `failed`.

### `snack reason`

`WITHIN_LIMIT`, `LIMIT_EXCEEDED`, `PROFILE_INCOMPLETE`, `NO_NORM`.

### Коды ошибок

| `code` | HTTP | Смысл |
|---|---|---|
| `VALIDATION_ERROR` | 422 | Ошибка полей |
| `EMAIL_ALREADY_EXISTS` | 409 | Email занят |
| `INVALID_CREDENTIALS` | 401 | Неверный логин/пароль |
| `ACCOUNT_LOCKED` | 423 | Временная блокировка |
| `ACCOUNT_DISABLED` | 403 | Аккаунт отключён |
| `TOKEN_EXPIRED` | 401 | Истёк токен |
| `TOKEN_INVALID` | 401 | Неверный токен |
| `PROFILE_NOT_FOUND` | 404 | Профиля нет |
| `PROFILE_INCOMPLETE` | 409 | Не хватает данных профиля |
| `GOAL_NOT_FOUND` | 404 | Неизвестная цель |
| `FUTURE_DATE` | 422 | Дата в будущем |
| `ENTRY_NOT_FOUND` | 404 | Нет дневной записи |
| `MEAL_NOT_FOUND` | 404 | Нет блюда |
| `ANALYSIS_IN_PROGRESS` | 409 | Анализ ещё идёт |
| `INCOMPLETE_MEAL_DATA` | 422 | Не хватает КБЖУ для завершения |
| `UNSUPPORTED_MEDIA_TYPE` | 415 | Не JPEG/PNG/WEBP |
| `FILE_TOO_LARGE` | 413 | Файл > 10 МБ |
| `INSUFFICIENT_DATA` | 409 | Нет данных для рекомендаций |
| `RECOMMENDATION_NOT_FOUND` | 404 | Рекомендация не найдена |
| `QUEUE_UNAVAILABLE` | 503 | Redis/Celery недоступны |
| `INTERNAL_ERROR` | 500 | Внутренняя ошибка |

---

## 12. Последовательности вызовов

### Загрузка фото и анализ

```mermaid
sequenceDiagram
    participant A as Android
    participant API as FastAPI
    participant DB as PostgreSQL
    participant R as Redis
    participant C as Celery
    participant AI as AI Service

    A->>API: POST /daily-entries/2026-10-25/meals/photo
    API->>DB: INSERT meals (pending)
    API->>DB: INSERT ai_analysis (pending)
    API->>R: enqueue analyze_meal(analysis_id)
    API-->>A: 202 {meal_id, poll_url}

    C->>R: take task
    C->>DB: UPDATE ai_analysis (processing)
    C->>AI: image + prompt
    AI-->>C: JSON {dishes, KBJU, confidence}
    C->>DB: UPDATE ai_analysis (completed, raw_response)
    C->>DB: UPDATE meals (completed, values)
    Note over DB: Триггер пересчитывает total_* в daily_entries

    A->>API: GET /meals/{meal_id}
    API-->>A: 200 {analysis_status: completed, values}
```

### Запрос перекуса

```mermaid
sequenceDiagram
    participant P as Raspberry Pi
    participant API as FastAPI
    participant DB as PostgreSQL

    P->>API: POST /snack/requests (JWT)
    API->>DB: SELECT профиль, дневную запись, итоги
    alt calories <= norm
        API->>DB: INSERT snack_requests (allowed=true)
        API-->>P: 200 {allowed: true}
        P->>P: открыть заслонку, зелёный свет
    else calories > norm
        API->>DB: INSERT snack_requests (allowed=false)
        API-->>P: 200 {allowed: false}
        P->>P: заслонка закрыта, красный свет
    else нет сети
        P->>P: заслонка закрыта, красный свет, ошибка
    end
```

---

## 13. Безопасность и HTTPS

- В разработке используется HTTP. Для production — HTTPS через Caddy/Nginx.
- JWT-секрет хранится в `.env` и не коммитится.
- Пароли — bcrypt, никогда не в открытом виде.
- Пользователь может читать/менять только свои `daily_entries`, `meals`,
  `ai_recommendations` и `snack_requests`.
- Для Android-эмулятора при HTTP нужно разрешить cleartext-трафик только в debug-сборке:
  `android:usesCleartextTraffic="true"` или `network_security_config.xml`.
  В release-сборке — только HTTPS.
- Эмулятор Raspberry Pi хранит токен в файле с правами `600` и не логирует его.
- Запросы автомата логируются в `snack_requests`, чтобы можно было обнаружить злоупотребления.

---

## 14. Что не входит в API MVP

- Восстановление пароля по email.
- OAuth-вход через VK/Google (US-02, US-04 — Should have).
- Push-уведомления.
- Экспорт в PDF/CSV.
- Загрузка нескольких фото одним запросом.
- Отзыв refresh-токенов на сервере.
- Отдельный device-токен для Raspberry Pi.
