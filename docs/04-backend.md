# Этап 2. Backend FastAPI: запуск и проверка

Этот документ — практическая инструкция по backend. Полный контракт API
находится в [docs/02-api.md](02-api.md).

---

## 1. Что уже реализовано

- Регистрация, вход, refresh и logout с JWT.
- Блокировка аккаунта после 5 неудачных попыток входа.
- Профиль пользователя и расчёт BMR/TDEE/КБЖУ.
- Выбор цели: снижение веса, набор массы, поддержание, оздоровление.
- Дневные записи: вес, шаги, пульс, самочувствие.
- Ручное добавление блюд.
- Загрузка фото блюда и фоновый анализ через Celery.
- ИИ-провайдер `mock` (работает без ключа) и `openai`/`openai_compatible`.
- Ручная корректировка КБЖУ с пересчётом итогов дня.
- ИИ-рекомендации и рецепты.
- Эндпоинты для Raspberry Pi: проверка лимита калорий и журнал запросов.
- Календарь статистики за месяц.
- Swagger UI: <http://localhost:8000/docs>.

---

## 2. Запуск

Откройте PowerShell в папке проекта:

```powershell
cd "C:\Users\Дмитрий\Desktop\4kurs\NutriAI"
docker compose up -d --build
```

Если вы работаете в WSL и Docker-интеграция включена:

```bash
cd "/mnt/c/Users/Дмитрий/Desktop/4kurs/NutriAI"
docker compose up -d --build
```

Проверьте контейнеры:

```powershell
docker compose ps
```

Ожидаемо:

```
nutriai-postgres   Up (healthy)
nutriai-redis      Up (healthy)
nutriai-adminer    Up
nutriai-backend    Up (healthy)
nutriai-celery     Up
```

Проверьте API:

```powershell
curl.exe http://localhost:8000/health
```

Ожидаемый ответ:

```json
{
  "status": "ok",
  "database": "ok",
  "redis": "ok",
  "version": "0.1.0",
  "time": "2026-10-25T20:00:00+05:00"
}
```

---

## 3. Swagger UI — самый простой способ проверить

Откройте <http://localhost:8000/docs>.

1. Выполните `POST /api/v1/auth/register`.
2. Скопируйте `access_token` из ответа.
3. Нажмите кнопку **Authorize** справа сверху.
4. Вставьте токен (без слова `Bearer`).
5. Выполните `GET /api/v1/users/me` — должен вернуться ваш пользователь.
6. Выполните `GET /api/v1/goals` — получите 4 цели.
7. Выполните `PUT /api/v1/profile` с телом:

```json
{
  "age": 20,
  "height_cm": 180,
  "weight_kg": 80,
  "sex": "male",
  "lifestyle": "moderate",
  "goal_code": "weight_loss",
  "target_weight_kg": 75
}
```

8. Выполните `PUT /api/v1/daily-entries/2026-10-25`:

```json
{
  "weight_kg": 80,
  "steps": 6500,
  "pulse_avg": 72,
  "pulse_min": 60,
  "pulse_max": 95,
  "wellbeing": "Хорошее самочувствие"
}
```

9. Добавьте блюдо вручную через `POST /api/v1/daily-entries/2026-10-25/meals`:

```json
{
  "meal_type": "breakfast",
  "name": "Овсянка с бананом",
  "portion_grams": 300,
  "calories": 350,
  "protein_g": 12,
  "fat_g": 8,
  "carbs_g": 58
}
```

10. Проверьте итоги: `GET /api/v1/daily-entries/2026-10-25`.
11. Загрузите фото через `POST /api/v1/daily-entries/2026-10-25/meals/photo`.
    В поле `photo` выберите JPEG/PNG/WEBP, в `meal_type` — `lunch`.
12. Скопируйте `meal_id` и опрашивайте `GET /api/v1/meals/{meal_id}`,
    пока `analysis_status` не станет `completed` или `failed`.
13. Исправьте данные через `PATCH /api/v1/meals/{meal_id}`.
14. Проверьте автомат: `GET /api/v1/snack/status` и
    `POST /api/v1/snack/requests`.
15. Запустите рекомендации:
    `POST /api/v1/daily-entries/2026-10-25/recommendations`,
    затем опрашивайте `GET /api/v1/recommendations/{id}`.

> Дата в примерах — текущая дата компьютера. Если у вас другой день,
> замените `2026-10-25` на сегодняшнюю дату в формате `YYYY-MM-DD`.

---

## 4. Проверка через curl.exe

В Windows используйте именно `curl.exe`, а не `curl`: в PowerShell `curl` —
это псевдоним `Invoke-WebRequest`, и примеры ниже с ним не сработают.

Регистрация:

```powershell
$body = '{"email":"test@example.com","password":"Nutri12345","password_confirm":"Nutri12345"}'
curl.exe -X POST http://localhost:8000/api/v1/auth/register `
  -H "Content-Type: application/json" `
  -d $body
```

Скопируйте `access_token` из ответа и подставьте в команды:

```powershell
$TOKEN = "ВСТАВЬТЕ_ACCESS_TOKEN"
curl.exe http://localhost:8000/api/v1/users/me -H "Authorization: Bearer $TOKEN"
```

Проверка перекуса:

```powershell
curl.exe -X POST http://localhost:8000/api/v1/snack/requests `
  -H "Authorization: Bearer $TOKEN" `
  -H "Content-Type: application/json" `
  -H "X-Device-Id: rpi-emulator-01" `
  -d '{}'
```

---

## 5. ИИ: mock и OpenAI

По умолчанию в `.env` стоит:

```env
AI_PROVIDER=mock
```

В этом режиме анализ фото и рекомендации работают **без внешнего API и без
ключа**. Mock-анализ возвращает одно из демонстрационных блюд с КБЖУ. Этого
достаточно, чтобы проверить весь сценарий Android-приложения и Raspberry Pi.

Чтобы подключить OpenAI (или совместимый сервис), измените `.env`:

```env
AI_PROVIDER=openai
AI_API_KEY=sk-ваш-ключ
AI_BASE_URL=https://api.openai.com/v1
AI_MODEL=gpt-4o-mini
```

Затем пересоздайте backend и Celery:

```powershell
docker compose up -d --force-recreate backend celery-worker
```

Для совместимого сервиса укажите его `AI_BASE_URL`, например
`https://api.proxy.example/v1`.

Важно:

- при `AI_PROVIDER=openai` без ключа задача завершится статусом `failed`,
  а в `analysis_error` будет причина;
- внешний ИИ может отвечать дольше 15 секунд — backend вернёт `failed`,
  и пользователь сможет ввести КБЖУ вручную;
- расходы на OpenAI оплачиваются отдельно.

---

## 6. Celery и Redis

Фотография не анализируется прямо в HTTP-запросе. Схема такая:

```
Android → POST /meals/photo → файл на диске + запись в БД
                              ↓
                         Redis (очередь)
                              ↓
                    Celery worker → ИИ → БД
                              ↓
Android ← GET /meals/{id} ← статус completed/failed
```

Логи Celery:

```powershell
docker compose logs -f celery-worker
```

Если фото долго остаётся в `pending`:

1. Проверьте, что контейнер `nutriai-celery` запущен: `docker compose ps`.
2. Посмотрите логи Celery.
3. Проверьте Redis: `docker compose logs -f redis`.
4. Убедитесь, что папка `media` доступна и backend, и Celery
   (в Docker Compose она подключена как общий volume).

---

## 7. Фотографии

Файлы сохраняются в:

```
media/meals/ГГГГ/ММ/ДД/<uuid>.jpg|png|webp
```

В API возвращается относительный URL:

```
/media/meals/2026/10/25/abc123.jpg
```

Клиент добавляет базовый адрес:

- браузер: `http://localhost:8000`;
- Android-эмулятор: `http://10.0.2.2:8000`;
- Raspberry Pi: `http://<IP-компьютера>:8000`.

Папка `media/` добавлена в `.gitignore`, поэтому фотографии не попадут в Git.
Очистить тестовые фотографии:

```powershell
docker compose exec backend rm -rf /app/media/meals
```

---

## 8. Частые ошибки

| Симптом | Причина и решение |
|---|---|
| `docker: command not found` в WSL | Включите Docker Desktop → Settings → Resources → WSL Integration или выполняйте команды в PowerShell. |
| `port is already allocated` | Порт занят. Измените `BACKEND_PORT` в `.env` и перезапустите compose. |
| `401 TOKEN_INVALID` | Не передан токен, истёк access-токен или он скопирован с `Bearer`. |
| `409 PROFILE_INCOMPLETE` | Сначала выполните `PUT /profile` с возрастом, ростом, весом, образом жизни и целью. |
| `422 FUTURE_DATE` | Нельзя вносить данные за будущую дату. |
| `415 UNSUPPORTED_MEDIA_TYPE` | Файл не JPEG/PNG/WEBP или повреждён. |
| `503 QUEUE_UNAVAILABLE` | Redis/Celery недоступны. Проверьте `docker compose ps` и логи. |
| `analysis_status = failed` | ИИ не смог обработать фото. Введите КБЖУ вручную через `PATCH /meals/{id}`. |
| Backend `unhealthy` | `docker compose logs backend` — обычно ошибка подключения к БД или Redis. |

В каждом ответе об ошибке есть `request_id`. По нему удобно искать запись
в логах backend.

---

## 9. Полный сброс базы

> **Осторожно:** команда удаляет все данные PostgreSQL и Redis.

```powershell
docker compose down -v
docker compose up -d --build
```

SQL-скрипты из `db/init/` выполнятся заново и создадут чистую базу.
Фотографии в `media/` при этом не удаляются — их нужно очистить отдельно.

---

## 10. Что дальше

Backend готов для Этапа 3. Android-приложение будет обращаться к:

- `http://10.0.2.2:8000/api/v1` из эмулятора;
- `http://<IP-компьютера>:8000/api/v1` с реального телефона.

На Этапе 3 мы создадим Android-проект на Java, настроим Retrofit и сделаем
экраны входа, профиля, дневника и загрузки фото.
