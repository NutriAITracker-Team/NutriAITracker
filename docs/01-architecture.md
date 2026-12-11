# Архитектура и база данных NutriAI Tracker

Документ описывает, из каких компонентов состоит система, как устроена база данных
и по каким правилам считаются КБЖУ и разрешение на перекус.

---

## 1. Компоненты системы

| Компонент | Технологии | Назначение |
|---|---|---|
| Мобильное приложение | Android, Java, Retrofit | Регистрация, профиль, дневник, фото еды, статистика, рекомендации |
| Серверная часть | Python, FastAPI, SQLAlchemy, Pydantic | REST API, бизнес-логика, проверка прав, расчёт норм |
| Очередь задач | Celery + Redis | Фоновая обработка фотографий и генерация рекомендаций |
| База данных | PostgreSQL 16 | Пользователи, профили, дневные записи, блюда, результаты ИИ |
| Внешний ИИ | OpenAI Vision API или аналог | Распознавание блюда по фото, КБЖУ, советы и рецепты |
| Настольный модуль | Python, Tkinter/Pygame, эмуляция GPIO | Виртуальный автомат перекусов: кнопка, заслонка, зелёный/красный индикатор |
| Инфраструктура | Docker Compose | PostgreSQL, Redis, Adminer (просмотр БД) |

### Схема взаимодействия

```mermaid
flowchart LR
    A["Android-приложение<br/>Java + Retrofit"] -->|"HTTPS / REST + JWT"| B["FastAPI<br/>Backend"]
    P["Эмулятор Raspberry Pi<br/>Python + виртуальный GPIO"] -->|"HTTPS / REST + JWT"| B

    B --> DB[("PostgreSQL 16")]
    B --> R[("Redis")]
    R --> W["Celery Worker"]
    W -->|"фото + профиль"| AI["Внешний ИИ-сервис"]
    AI -->|"JSON: блюда, КБЖУ"| W
    W --> DB
    B --> FS["Файловое хранилище<br/>media/ (MVP)"]
```

### Почему фото обрабатывается в фоне

Требование ТЗ: анализ фото не должен блокировать остальные функции, а результат
должен появляться не позднее 15 секунд. Поэтому:

1. FastAPI принимает фото, сохраняет его и создаёт запись блюда со статусом `pending`.
2. Задача отправляется в Redis.
3. Celery Worker вызывает внешний ИИ-сервис.
4. Результат записывается в PostgreSQL, статус меняется на `completed`.
5. Android периодически опрашивает `GET /api/v1/meals/{meal_id}` и показывает результат.

---

## 2. Проектные решения

### 2.1. Результат ИИ хранится отдельно от итоговых данных

- `ai_analysis` — «сырой» ответ ИИ: что распознано, с какой уверенностью, полный JSON.
- `meals` — итоговые значения, которые видит пользователь и которые участвуют в статистике.

Когда пользователь исправляет граммовку или КБЖУ, меняется `meals`, а `ai_analysis`
остаётся неизменным для аудита. У блюда появляется флаг `is_corrected = true`.

### 2.2. Норма КБЖУ фиксируется в дневной записи

В `daily_entries` хранятся поля `norm_calories`, `norm_protein_g`, `norm_fat_g`,
`norm_carbs_g`. Это «снимок» нормы на момент заполнения дня.

Зачем: если пользователь через месяц изменит вес или цель, старые дни не должны
пересчитываться задним числом. История остаётся историей.

### 2.3. Итоги дня денормализованы и пересчитываются триггером

В `daily_entries` есть `total_calories`, `total_protein_g`, `total_fat_g`,
`total_carbs_g`. Они пересчитываются автоматически при любом `INSERT/UPDATE/DELETE`
в `meals`. Это нужно, чтобы запрос от автомата перекусов отвечал быстрее 2 секунд
и не считал сумму по всем блюдам каждый раз.

### 2.4. Запрет будущих дат — на двух уровнях

1. FastAPI возвращает `422 FUTURE_DATE`.
2. PostgreSQL-триггер `trg_daily_entries_no_future` не даёт вставить будущую дату
   даже при прямом SQL-запросе.

Важно: `CURRENT_DATE` в PostgreSQL зависит от часового пояса контейнера.
В `docker-compose.yml` он задаётся переменной `APP_TIMEZONE` (по умолчанию
`Asia/Yekaterinburg`, то есть время Перми).

### 2.5. Авторизация

- Пароль хранится только в виде bcrypt-хэша.
- После входа выдаются JWT:
  - `access_token` — 30 минут;
  - `refresh_token` — 7 дней.
- Все защищённые эндпоинты требуют заголовок `Authorization: Bearer <access_token>`.
- Пользователь видит только свои `user_id`; проверка владельца выполняется в сервисном слое.
- После 5 неудачных попыток входа аккаунт блокируется на 15 минут
  (`users.failed_login_attempts`, `users.locked_until`).
- Для MVP эмулятор Raspberry Pi входит тем же способом, что и мобильное приложение,
  и хранит JWT. В production лучше выпускать отдельный долгоживущий device-токен
  с ограниченной областью прав (`snack:request`).

---

## 3. Структура базы данных

Всего 8 таблиц. Шесть обязательных по ТЗ плюс две служебные:
`ai_recommendations` (рекомендации и рецепты) и `snack_requests` (журнал запросов автомата).

### 3.1. `users` — учётные записи

| Поле | Тип | Ограничения | Смысл |
|---|---|---|---|
| `id` | UUID | PK, `gen_random_uuid()` | Идентификатор |
| `email` | CITEXT | NOT NULL, UNIQUE | Email без учёта регистра |
| `password_hash` | TEXT | NOT NULL | bcrypt-хэш пароля |
| `role` | VARCHAR(16) | `user` / `admin` | Роль |
| `is_active` | BOOLEAN | DEFAULT TRUE | Активен ли аккаунт |
| `failed_login_attempts` | SMALLINT | >= 0 | Неудачные попытки входа |
| `locked_until` | TIMESTAMPTZ | NULL | До какого времени вход заблокирован |
| `last_login_at` | TIMESTAMPTZ | NULL | Последний успешный вход |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | Создан |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | Обновлён (триггер) |

### 3.2. `goals` — справочник целей

| Поле | Тип | Смысл |
|---|---|---|
| `id` | SMALLINT | PK |
| `code` | VARCHAR(32) | `weight_loss`, `muscle_gain`, `maintenance`, `health` |
| `title_ru` | VARCHAR(100) | Название для интерфейса |
| `description` | TEXT | Пояснение |
| `calorie_delta_pct` | NUMERIC(5,4) | Изменение калорийности: `-0.20` = дефицит 20% |
| `protein_pct` | NUMERIC(5,4) | Доля калорий из белков |
| `fat_pct` | NUMERIC(5,4) | Доля калорий из жиров |
| `carb_pct` | NUMERIC(5,4) | Доля калорий из углеводов |
| `is_active` | BOOLEAN | Показывать ли цель в приложении |
| `created_at` | TIMESTAMPTZ | Создана |

Сумма `protein_pct + fat_pct + carb_pct` должна быть равна 1 (проверяется ограничением).

Заполняется при первом запуске:

| Код | Цель | Дельта калорий | Б / Ж / У |
|---|---|---|---|
| `weight_loss` | Снижение веса | −20% | 30% / 30% / 40% |
| `muscle_gain` | Набор мышечной массы | +15% | 30% / 25% / 45% |
| `maintenance` | Поддержание веса | 0% | 25% / 30% / 45% |
| `health` | Оздоровление | −5% | 25% / 30% / 45% |

### 3.3. `profiles` — профиль пользователя

| Поле | Тип | Ограничения | Смысл |
|---|---|---|---|
| `id` | UUID | PK | Идентификатор |
| `user_id` | UUID | FK → `users.id`, UNIQUE, CASCADE | Владелец |
| `age` | SMALLINT | 1…120 | Возраст |
| `height_cm` | NUMERIC(5,1) | 30…300 | Рост, см |
| `weight_kg` | NUMERIC(5,1) | 2…500 | Текущий вес, кг |
| `sex` | VARCHAR(8) | `male` / `female` / NULL | Пол (необязательно, для BMR) |
| `lifestyle` | VARCHAR(16) | `sedentary`, `light`, `moderate`, `active`, `very_active` | Образ жизни |
| `goal_id` | SMALLINT | FK → `goals.id`, NULL | Выбранная цель |
| `target_weight_kg` | NUMERIC(5,1) | 2…500, NULL | Желаемый вес |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | Создан |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | Обновлён |

`goal_id` допускает `NULL`: пользователь может сначала заполнить рост/вес,
а цель выбрать отдельным шагом. Пока цель не выбрана, суточная норма не рассчитывается.

### 3.4. `daily_entries` — дневные записи

| Поле | Тип | Ограничения | Смысл |
|---|---|---|---|
| `id` | UUID | PK | Идентификатор |
| `user_id` | UUID | FK → `users.id`, CASCADE | Владелец |
| `entry_date` | DATE | NOT NULL | Дата дня |
| `weight_kg` | NUMERIC(5,1) | NULL, 2…500 | Вес в этот день |
| `steps` | INTEGER | NULL, >= 0 | Шаги |
| `pulse_avg` | SMALLINT | NULL, 20…300 | Средний пульс |
| `pulse_min` | SMALLINT | NULL, 20…300 | Минимальный пульс |
| `pulse_max` | SMALLINT | NULL, 20…300 | Максимальный пульс |
| `wellbeing` | TEXT | <= 2000 символов | Самочувствие |
| `norm_calories` | NUMERIC(7,1) | NULL, > 0 | Норма калорий на день |
| `norm_protein_g` | NUMERIC(7,1) | NULL, >= 0 | Норма белков |
| `norm_fat_g` | NUMERIC(7,1) | NULL, >= 0 | Норма жиров |
| `norm_carbs_g` | NUMERIC(7,1) | NULL, >= 0 | Норма углеводов |
| `total_calories` | NUMERIC(8,1) | DEFAULT 0, >= 0 | Факт калорий |
| `total_protein_g` | NUMERIC(8,1) | DEFAULT 0, >= 0 | Факт белков |
| `total_fat_g` | NUMERIC(8,1) | DEFAULT 0, >= 0 | Факт жиров |
| `total_carbs_g` | NUMERIC(8,1) | DEFAULT 0, >= 0 | Факт углеводов |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | Создана |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | Обновлена |

Ограничения:

- `UNIQUE (user_id, entry_date)` — одна запись на пользователя в день.
- `pulse_min <= pulse_avg <= pulse_max`.
- Триггер запрещает `entry_date > CURRENT_DATE`.
- Итоги `total_*` пересчитываются триггером из `meals`.

### 3.5. `meals` — приёмы пищи и блюда

| Поле | Тип | Ограничения | Смысл |
|---|---|---|---|
| `id` | UUID | PK | Идентификатор |
| `daily_entry_id` | UUID | FK → `daily_entries.id`, CASCADE | День |
| `meal_type` | VARCHAR(16) | `breakfast`, `lunch`, `dinner`, `snack` | Приём пищи |
| `name` | VARCHAR(255) | NULL | Название блюда |
| `photo_path` | TEXT | NULL | Путь к фото |
| `portion_grams` | NUMERIC(7,1) | NULL, > 0 | Масса порции |
| `calories` | NUMERIC(8,1) | NULL, >= 0 | Калории |
| `protein_g` | NUMERIC(7,1) | NULL, >= 0 | Белки |
| `fat_g` | NUMERIC(7,1) | NULL, >= 0 | Жиры |
| `carbs_g` | NUMERIC(7,1) | NULL, >= 0 | Углеводы |
| `source` | VARCHAR(16) | `ai` / `manual` | Источник данных |
| `analysis_status` | VARCHAR(16) | `pending`, `processing`, `completed`, `failed` | Статус анализа |
| `is_corrected` | BOOLEAN | DEFAULT FALSE | Пользователь исправлял данные |
| `corrected_at` | TIMESTAMPTZ | NULL | Когда исправлял |
| `created_at` | TIMESTAMPTZ | DEFAULT now() | Создано |
| `updated_at` | TIMESTAMPTZ | DEFAULT now() | Обновлено |

Пока фото анализируется, пищевые поля могут быть `NULL`. Как только статус
становится `completed`, ограничение требует заполнить название, массу и все КБЖУ.
В итоги дня попадают только блюда со статусом `completed`.

### 3.6. `ai_analysis` — результаты анализа фото

| Поле | Тип | Смысл |
|---|---|---|
| `id` | UUID | PK |
| `meal_id` | UUID | FK → `meals.id`, CASCADE |
| `status` | VARCHAR(16) | `pending`, `processing`, `completed`, `failed` |
| `model_name` | VARCHAR(100) | Например, `gpt-4o-mini` |
| `confidence` | NUMERIC(4,3) | Уверенность 0…1 |
| `detected_dishes` | JSONB | Массив распознанных блюд |
| `raw_response` | JSONB | Полный ответ ИИ |
| `error_message` | TEXT | Текст ошибки |
| `started_at` | TIMESTAMPTZ | Начало обработки |
| `completed_at` | TIMESTAMPTZ | Конец обработки |
| `created_at` | TIMESTAMPTZ | Создано |

Пример `detected_dishes`:

```json
[
  {
    "name": "Куриная грудка с рисом",
    "portion_grams": 250,
    "calories": 420,
    "protein_g": 35,
    "fat_g": 8,
    "carbs_g": 50,
    "confidence": 0.87
  }
]
```

### 3.7. `ai_recommendations` — рекомендации и рецепты

| Поле | Тип | Смысл |
|---|---|---|
| `id` | UUID | PK |
| `user_id` | UUID | FK → `users.id`, CASCADE |
| `daily_entry_id` | UUID | FK → `daily_entries.id`, CASCADE |
| `status` | VARCHAR(16) | `pending`, `processing`, `completed`, `failed` |
| `content` | JSONB | Советы и рецепты |
| `balance_snapshot` | JSONB | Баланс КБЖУ на момент генерации |
| `model_name` | VARCHAR(100) | Модель ИИ |
| `error_message` | TEXT | Ошибка |
| `created_at` | TIMESTAMPTZ | Создано |
| `completed_at` | TIMESTAMPTZ | Готово |

Пример `content`:

```json
{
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
      "calories": 220,
      "protein_g": 25,
      "fat_g": 6,
      "carbs_g": 18,
      "ingredients": ["творог 200 г", "ягоды 80 г"],
      "steps": ["Смешать творог с ягодами."]
    }
  ]
}
```

### 3.8. `snack_requests` — журнал запросов автомата

| Поле | Тип | Смысл |
|---|---|---|
| `id` | UUID | PK |
| `user_id` | UUID | FK → `users.id`, CASCADE |
| `daily_entry_id` | UUID | FK → `daily_entries.id`, SET NULL |
| `requested_at` | TIMESTAMPTZ | Когда нажали кнопку |
| `calories_consumed` | NUMERIC(8,1) | Сколько съедено на момент запроса |
| `daily_norm` | NUMERIC(7,1) | Норма на день (0, если профиль не заполнен) |
| `remaining_calories` | NUMERIC(8,1) | Остаток (может быть отрицательным) |
| `allowed` | BOOLEAN | Разрешён ли перекус |
| `reason` | VARCHAR(32) | `WITHIN_LIMIT`, `LIMIT_EXCEEDED`, `PROFILE_INCOMPLETE`, `NO_NORM`, `ERROR` |
| `device_id` | VARCHAR(100) | Идентификатор устройства |
| `ip_address` | VARCHAR(45) | IP устройства |

Журнал нужен для аудита и для проверки требования «запросы автомата авторизуются».

---

## 4. ER-диаграмма

```mermaid
erDiagram
    USERS ||--o| PROFILES : has
    USERS ||--o{ DAILY_ENTRIES : owns
    GOALS ||--o{ PROFILES : selected_by
    DAILY_ENTRIES ||--o{ MEALS : contains
    MEALS ||--o{ AI_ANALYSIS : analyzed_by
    USERS ||--o{ AI_RECOMMENDATIONS : receives
    DAILY_ENTRIES ||--o{ AI_RECOMMENDATIONS : has
    USERS ||--o{ SNACK_REQUESTS : makes
    DAILY_ENTRIES ||--o{ SNACK_REQUESTS : checked_in
```

---

## 5. Расчёт суточной нормы КБЖУ

### 5.1. BMR (базовый метаболизм)

Формула Миффлина — Сан Жеора:

- мужчины: `BMR = 10 × вес_кг + 6.25 × рост_см − 5 × возраст + 5`
- женщины: `BMR = 10 × вес_кг + 6.25 × рост_см − 5 × возраст − 161`
- пол не указан: среднее между двумя формулами
  (`... − 78`)

### 5.2. TDEE (суточный расход)

`TDEE = BMR × коэффициент активности`

| `lifestyle` | Коэффициент |
|---|---|
| `sedentary` (сидячий) | 1.20 |
| `light` (лёгкая активность) | 1.375 |
| `moderate` (умеренная) | 1.55 |
| `active` (высокая) | 1.725 |
| `very_active` (очень высокая) | 1.90 |

### 5.3. Целевая калорийность

`calories = TDEE × (1 + calorie_delta_pct)`

Защитный минимум:

- мужчины — не ниже 1500 ккал;
- женщины — не ниже 1200 ккал;
- пол не указан — не ниже 1350 ккал.

### 5.4. БЖУ

- `protein_g = calories × protein_pct / 4`
- `fat_g = calories × fat_pct / 9`
- `carbs_g = calories × carb_pct / 4`

Округление — до 1 знака после запятой.

### 5.5. Пример

Профиль: мужчина, 22 года, 180 см, 75.5 кг, умеренная активность,
цель «Снижение веса».

```
BMR      = 10×75.5 + 6.25×180 − 5×22 + 5 = 1775.0
TDEE     = 1775.0 × 1.55                 = 2751.3
calories = 2751.3 × (1 − 0.20)           = 2201.0
protein  = 2201.0 × 0.30 / 4             = 165.1 г
fat      = 2201.0 × 0.30 / 9             = 73.4 г
carbs    = 2201.0 × 0.40 / 4             = 220.1 г
```

Эти значения сохраняются в `daily_entries.norm_*` при первом заполнении дня.

### 5.6. Когда норма пересчитывается

- При создании новой дневной записи — рассчитывается и сохраняется.
- При изменении профиля или цели — пересчитывается **только для сегодняшнего дня**
  (если запись уже есть). Прошлые дни не меняются.
- При изменении веса в профиле — норма для новых дней считается по новому весу.

---

## 6. Логика автомата перекусов

```
1. Raspberry Pi отправляет POST /api/v1/snack/requests с JWT.
2. Сервер берёт профиль пользователя.
3. Если профиль или цель не заполнены:
      allowed = false, reason = PROFILE_INCOMPLETE.
4. Сервер находит дневную запись за сегодня.
   Если её нет — создаёт с текущей нормой и нулевыми итогами.
5. Сравнивает total_calories с norm_calories.
6. allowed = (total_calories <= norm_calories).
7. Записывает событие в snack_requests.
8. Возвращает JSON: allowed, reason, calories_consumed, daily_norm, remaining_calories.
```

Важно: в ТЗ встречается формулировка «калории < нормы», а в постановке задачи —
`calories_consumed <= daily_norm`. В MVP используем `<=`: если человек ровно
добрал норму, перекус ещё разрешён. Если нужно строгое правило, в Stage 2
достаточно поменять один оператор на `<`.

Если сеть недоступна, эмулятор по требованию надёжности показывает блокировку:
заслонка закрыта, красный индикатор, сообщение об ошибке.

---

## 7. Ограничения MVP

- Один часовой пояс на всю систему (задаётся `APP_TIMEZONE`).
- Фото хранятся локально в `media/`; для production — S3/MinIO.
- Нет push-уведомлений, экспорта в PDF/CSV, iOS, фитнес-браслетов и соцфункций.
- Нет отдельного device-токена для Raspberry Pi: используется JWT пользователя.
- Пароль восстанавливается только вручную администратором (нет email-рассылки).

---

## 8. Этап 2: что реализовано

На Этапе 2 по этой схеме создан backend:

- структура проекта FastAPI;
- SQLAlchemy-модели, соответствующие таблицам;
- регистрация, вход, refresh и JWT;
- профиль и расчёт нормы;
- дневные записи;
- ручные блюда и загрузка фото;
- Celery-задачи анализа фото и генерации рекомендаций;
- эндпоинт `POST /snack/requests`;
- календарь статистики.

Схема БД остаётся источником истины в `db/init/*.sql`. Alembic в MVP
намеренно не используется: при изменении схемы база пересоздаётся командой
`docker compose down -v`.

## 9. Что дальше

- pytest-набор для сервисов и CI.
- Device-токен для Raspberry Pi вместо пользовательского JWT.
- HTTPS и хранение фото в S3/MinIO.
- Ротация refresh-токенов и ретеншн журнала `snack_requests`.
