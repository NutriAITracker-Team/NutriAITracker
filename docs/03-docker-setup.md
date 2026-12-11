# Этап 1–2. Как развернуть NutriAI через Docker

Инструкция рассчитана на новичка. Все команды можно выполнять в терминале
Ubuntu (WSL) или в PowerShell. Где это важно — различия указаны отдельно.

---

## 1. Что мы запускаем

`docker-compose.yml` поднимает пять контейнеров:

| Контейнер | Что это | Порт на компьютере |
|---|---|---|
| `nutriai-postgres` | PostgreSQL 16 — база данных | `5432` |
| `nutriai-redis` | Redis 7 — очередь задач для Celery | `6380` (снаружи), `6379` внутри Docker |
| `nutriai-adminer` | Adminer — веб-интерфейс для просмотра БД | `8080` |
| `nutriai-backend` | FastAPI — REST API | `8000` |
| `nutriai-celery` | Celery worker — анализ фото и ИИ-рекомендации | нет |

Backend и Celery собираются из папки `backend/` по `backend/Dockerfile`.
Они используют один образ `nutriai-backend:dev`.

Данные PostgreSQL и Redis хранятся в Docker-томах, поэтому не пропадают
после `docker compose down` или перезагрузки компьютера.

SQL-файлы из `db/init/` выполняются автоматически **при первом создании**
пустого тома. Они создают 8 таблиц и заполняют справочник целей.

---

## 2. Проверьте виртуализацию

Docker Desktop в Windows использует WSL 2. Виртуализация должна быть включена
в BIOS/UEFI.

1. Откройте **Диспетчер задач** (`Ctrl + Shift + Esc`).
2. Вкладка **Производительность** → **ЦП**.
3. Найдите строку **Виртуализация**. Должно быть **Включено**.

Если выключено — включите `Intel VT-x` / `AMD-V` в BIOS. Без этого Docker
не запустится.

---

## 3. Установите или запустите Docker Desktop

### Если Docker Desktop уже установлен

На этом компьютере Docker Desktop установлен, но, судя по проверке,
интеграция с WSL ещё не включена. Сделайте так:

1. Запустите **Docker Desktop** из меню «Пуск».
2. Дождитесь статуса **Engine running** в левом нижнем углу.
3. Откройте **Settings** (шестерёнка).
4. **General** → убедитесь, что включено **Use the WSL 2 based engine**.
5. **Resources** → **WSL Integration** → включите переключатель для вашего
   дистрибутива (например, `Ubuntu`).
6. Нажмите **Apply & restart**.
7. Закройте и снова откройте терминал WSL.

### Если Docker Desktop не установлен

1. Скачайте Docker Desktop: <https://www.docker.com/products/docker-desktop/>.
2. Запустите установщик.
3. Оставьте включённым **Use WSL 2 instead of Hyper-V**.
4. После установки перезагрузите компьютер.
5. Запустите Docker Desktop и примите лицензию.
6. Повторите настройку WSL Integration из пункта выше.

### Если не хотите включать WSL-интеграцию

Можно запускать Docker-команды из PowerShell. Откройте PowerShell и перейдите
в папку проекта:

```powershell
cd "C:\Users\Дмитрий\Desktop\4kurs\NutriAI"
```

Дальше все команды `docker compose ...` выполняйте там.

---

## 4. Проверьте, что Docker работает

В терминале WSL:

```bash
docker --version
docker compose version
```

Ожидаемый вывод примерно такой:

```
Docker version 28.x.x, build ...
Docker Compose version v2.x.x
```

Проверка запуска контейнера:

```bash
docker run --rm hello-world
```

Если появилось `Hello from Docker!` — всё готово.

### Если `docker: command not found`

Это значит, что WSL не видит Docker Desktop. Вернитесь к разделу 3 и включите
**WSL Integration** для вашего дистрибутива. После `Apply & restart` обязательно
закройте и откройте терминал заново.

Проверить имя дистрибутива можно в PowerShell:

```powershell
wsl -l -v
```

---

## 5. Перейдите в папку проекта

В WSL:

```bash
cd "/mnt/c/Users/Дмитрий/Desktop/4kurs/NutriAI"
```

В PowerShell:

```powershell
cd "C:\Users\Дмитрий\Desktop\4kurs\NutriAI"
```

Проверьте, что файлы на месте:

```bash
ls -la
```

Вы должны увидеть:

```
docker-compose.yml
.env
.env.example
db/
docs/
```

---

## 6. Проверьте настройки

Файл `.env` уже создан. Посмотрите его:

```bash
cat .env
```

Основные параметры:

```
POSTGRES_DB=nutriai
POSTGRES_USER=nutriai
POSTGRES_PASSWORD=nutriai_dev_password_change_me
POSTGRES_PORT=5432
REDIS_PORT=6379
ADMINER_PORT=8080
APP_TIMEZONE=Asia/Yekaterinburg
```

- `APP_TIMEZONE` — часовой пояс. Для Перми оставьте `Asia/Yekaterinburg`,
  для Москвы поставьте `Europe/Moscow`.
- `REDIS_PORT` — порт Redis на компьютере. В этом проекте по умолчанию
  стоит `6380`, потому что на некоторых Windows-машинах порт `6379`
  зарезервирован системой. Внутри Docker Redis всё равно слушает `6379`;
  наружу он проброшен как `6380`.
- Пароль в учебном проекте можно оставить как есть. Для реального сервера
  обязательно замените его.
- `.env` уже добавлен в `.gitignore` и не попадёт в Git.

Проверьте, что Docker Compose правильно подставляет переменные:

```bash
docker compose config
```

Если команда вывела большой YAML без ошибок — всё хорошо.

---

## 7. Запустите контейнеры

```bash
docker compose up -d --build
```

Что означает:

- `-d` — запустить в фоне, чтобы терминал не был занят;
- `--build` — собрать образ backend из `backend/Dockerfile`.

Первый запуск занимает 3–7 минут: Docker скачивает образы PostgreSQL, Redis,
Adminer и Python, а затем устанавливает зависимости backend.

---

## 8. Проверьте статус

```bash
docker compose ps
```

Ожидаемо:

```
NAME               IMAGE                 STATUS
nutriai-postgres   postgres:16-alpine    Up (healthy)
nutriai-redis      redis:7-alpine        Up (healthy)
nutriai-adminer    adminer:4             Up
nutriai-backend    nutriai-backend:dev   Up (healthy)
nutriai-celery     nutriai-backend:dev   Up
```

Если PostgreSQL ещё `starting` — подождите 10–20 секунд и повторите.
Backend может быть `starting`, пока не пройдёт первый healthcheck.

Посмотреть логи PostgreSQL:

```bash
docker compose logs -f postgres
```

Выход из просмотра логов — `Ctrl + C` (контейнеры продолжат работать).

В логах должны быть строки вида:

```
database system is ready to accept connections
```

---

## 9. Проверьте, что таблицы создались

Выполните команду внутри контейнера:

```bash
docker compose exec postgres psql -U nutriai -d nutriai -c "\dt"
```

Ожидаемый список:

```
 public | ai_analysis         | table | nutriai
 public | ai_recommendations  | table | nutriai
 public | daily_entries       | table | nutriai
 public | goals               | table | nutriai
 public | meals               | table | nutriai
 public | profiles            | table | nutriai
 public | snack_requests      | table | nutriai
 public | users               | table | nutriai
```

Проверьте справочник целей:

```bash
docker compose exec postgres psql -U nutriai -d nutriai \
  -c "SELECT code, title_ru, calorie_delta_pct FROM goals ORDER BY id;"
```

Ожидаемо 4 строки:

```
     code      |        title_ru         | calorie_delta_pct
---------------+-------------------------+-------------------
 weight_loss   | Снижение веса           |           -0.2000
 muscle_gain   | Набор мышечной массы    |            0.1500
 maintenance   | Поддержание веса        |            0.0000
 health        | Оздоровление            |           -0.0500
```

---

## 10. Подключитесь к базе

### Вариант А. Adminer в браузере (самый простой)

1. Откройте <http://localhost:8080>.
2. Заполните форму:

| Поле | Значение |
|---|---|
| System | PostgreSQL |
| Server | `postgres` |
| Username | `nutriai` |
| Password | из `.env` |
| Database | `nutriai` |

Важно: **Server = `postgres`**, а не `localhost`. Adminer работает внутри
Docker-сети и видит базу по имени контейнера.

3. Нажмите **Login**.
4. Слева появится список таблиц. Можно открывать их и смотреть данные.

### Вариант Б. DBeaver на Windows

1. Скачайте DBeaver: <https://dbeaver.io/download/>.
2. Установите и откройте.
3. **Database** → **New Database Connection** → **PostgreSQL** → **Next**.
4. Заполните:

| Поле | Значение |
|---|---|
| Host | `localhost` |
| Port | `5432` |
| Database | `nutriai` |
| Username | `nutriai` |
| Password | из `.env` |

5. Нажмите **Test Connection**. Если драйвер не установлен, DBeaver предложит
   скачать его — согласитесь.
6. **Finish**.

### Вариант В. `psql` внутри контейнера

```bash
docker compose exec postgres psql -U nutriai -d nutriai
```

Внутри `psql`:

```sql
\dt
\d users
\d daily_entries
SELECT * FROM goals;
\q
```

`\q` — выход.

---

## 11. Полезные SQL-запросы для проверки схемы

```sql
-- Все таблицы
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;

-- Все триггеры
SELECT trigger_name, event_object_table
FROM information_schema.triggers
WHERE trigger_schema = 'public'
ORDER BY event_object_table, trigger_name;

-- Структура дневной записи
\d daily_entries

-- Структура блюда
\d meals
```

Ожидаемые триггеры:

- `trg_users_updated_at`
- `trg_profiles_updated_at`
- `trg_daily_entries_updated_at`
- `trg_meals_updated_at`
- `trg_daily_entries_no_future`
- `trg_meals_recalc_daily_totals`

---

## 12. Остановка и удаление

### Остановить, но сохранить данные

```bash
docker compose stop
```

Запустить снова:

```bash
docker compose start
```

### Удалить контейнеры, но сохранить данные

```bash
docker compose down
```

Тома `nutriai_pgdata` и `nutriai_redisdata` остаются. При следующем
`docker compose up -d` данные будут на месте.

### Полностью удалить базу и начать с нуля

```bash
docker compose down -v
docker compose up -d
```

**Осторожно:** `-v` удаляет тома, то есть все данные. Используйте, только если
действительно хотите чистую базу.

Это также нужно, если вы изменили SQL-файлы в `db/init/`: при существующем
томе они повторно не выполняются.

---

## 13. Частые проблемы

| Симптом | Причина | Решение |
|---|---|---|
| `docker: command not found` | WSL не видит Docker Desktop | Включить **WSL Integration** и перезапустить терминал |
| `Cannot connect to the Docker daemon` | Docker Desktop не запущен | Запустить Docker Desktop, дождаться **Engine running** |
| `port is already allocated` | Порт 5432/6379/8080 занят | Поменять порт в `.env`, например `POSTGRES_PORT=5433` или `REDIS_PORT=6381`, и выполнить `docker compose up -d` |
| `password authentication failed` | Пароль в `.env` изменён после создания тома | Либо вернуть старый пароль, либо `docker compose down -v` и создать базу заново |
| Adminer не подключается к `localhost` | Внутри контейнера `localhost` — это сам Adminer | В поле Server указать `postgres` |
| Таблицы не появились | Том уже существовал, init-скрипты не выполнились | `docker compose down -v`, затем `docker compose up -d` |
| `no space left on device` | Закончилось место в Docker | `docker system prune -a` (удалит неиспользуемые образы) |
| Русские буквы в SQL выглядят странно | Кодировка терминала | Использовать UTF-8; в Adminer/DBeaver искать вкладку Encoding |
| Медленно работают файлы из `/mnt/c` | WSL медленно читает диск Windows | Для разработки можно перенести проект в `~/projects/NutriAI` |

### Как поменять пароль PostgreSQL

Пароль задаётся **только при первом создании** тома. Если вы поменяли
`POSTGRES_PASSWORD` в `.env`, но том уже существует, база продолжит использовать
старый пароль.

Варианты:

1. Вернуть старый пароль в `.env`.
2. Если данные не нужны: `docker compose down -v && docker compose up -d`.
3. Если данные нужны: подключиться старым паролем и выполнить
   `ALTER USER nutriai WITH PASSWORD 'новый_пароль';`, затем обновить `.env`.

---

## 14. Адреса, которые понадобятся дальше

| Кто | Адрес API |
|---|---|
| Браузер / Swagger на компьютере | `http://localhost:8000/docs` |
| Android-эмулятор | `http://10.0.2.2:8000/api/v1` |
| Raspberry Pi / другой ПК в сети | `http://<IP-компьютера>:8000/api/v1` |

Узнать IP компьютера в WSL:

```bash
hostname -I
```

В Windows (PowerShell):

```powershell
ipconfig
```

Для эмулятора Raspberry Pi и реального телефона компьютер и устройство должны
быть в одной Wi-Fi/локальной сети. Windows Firewall может блокировать порт
`8000` — при первом запуске сервера разрешите доступ.

---

## 15. Что дальше

Сейчас работают PostgreSQL, Redis, Adminer, backend FastAPI и Celery worker.

- Swagger UI: <http://localhost:8000/docs>
- Проверка backend: `curl http://localhost:8000/health`
- Логи backend: `docker compose logs -f backend`
- Логи Celery: `docker compose logs -f celery-worker`

Подробный сценарий проверки backend — в [docs/04-backend.md](04-backend.md).

На Этапе 3 добавляем Android-приложение на Java: экраны входа, профиля,
дневника, загрузки фото и рекомендаций.
