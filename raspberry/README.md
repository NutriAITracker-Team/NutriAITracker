# Эмулятор умного автомата перекусов

Программный модуль NutriAI Tracker: виртуальная кнопка, заслонка и
зелёный/красный индикатор. На Raspberry Pi те же функции выполняют GPIO.

Логика:

1. Пользователь нажимает кнопку.
2. Модуль отправляет `POST /api/v1/snack/requests` с JWT и `device_id`.
3. Если дневной лимит калорий не превышен — зелёный индикатор, заслонка
   открывается на `SHUTTER_OPEN_SECONDS` секунд.
4. Если лимит превышен или профиль не заполнен — красный индикатор,
   заслонка остаётся закрытой.
5. При ошибке сети, таймауте или некорректном ответе — fail-closed:
   красный индикатор и закрытая заслонка.

Каждый запрос попадает в журнал `snack_requests` и доступен в приложении
и через `GET /api/v1/snack/status` (без записи в журнал).

## Быстрый старт

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r raspberry\requirements.txt

Copy-Item raspberry\.env.example raspberry\.env
# заполните NUTRIAI_EMAIL и NUTRIAI_PASSWORD

python raspberry\snack_machine.py
```

Пользователь должен быть зарегистрирован, профиль заполнен, цель выбрана —
иначе сервер вернёт отказ `PROFILE_INCOMPLETE`.

## Проверка

```bash
python raspberry/snack_machine.py --headless --status
python raspberry/snack_machine.py --headless --once
```

Коды возврата `--once`:

- `0` — перекус разрешён (зелёный, заслонка открыта);
- `1` — перекус запрещён (красный, заслонка закрыта);
- `2` — ошибка связи или настроек (fail-closed).

## Raspberry Pi

```bash
sudo apt update
sudo apt install -y python3-venv python3-tk
python3 -m venv .venv
source .venv/bin/activate
pip install -r raspberry/requirements.txt gpiozero
cp raspberry/.env.example raspberry/.env
```

В `raspberry/.env` укажите адрес backend и включите GPIO:

```dotenv
NUTRIAI_API_URL=http://192.168.1.10:8000/api/v1
GPIO_MODE=hardware
GPIO_GREEN_PIN=17
GPIO_RED_PIN=27
GPIO_SHUTTER_PIN=22
```

| Элемент | Пин по умолчанию |
|---|---|
| Зелёный светодиод | GPIO 17 |
| Красный светодиод | GPIO 27 |
| Сервопривод заслонки | GPIO 22 |
| Кнопка (опционально) | `GPIO_BUTTON_PIN` |

Запуск без монитора: `python raspberry/snack_machine.py --headless`,
с физической кнопкой: `GPIO_BUTTON_PIN=23 python raspberry/snack_machine.py --headless`.

## Настройки

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `NUTRIAI_API_URL` | `http://localhost:8000/api/v1` | Адрес backend с префиксом |
| `NUTRIAI_EMAIL` | — | Email пользователя автомата |
| `NUTRIAI_PASSWORD` | — | Пароль |
| `NUTRIAI_DEVICE_ID` | `snack-pi-01` | Идентификатор устройства |
| `NUTRIAI_TIMEOUT` | `5` | Таймаут запроса, секунды |
| `GPIO_MODE` | `virtual` | `virtual` или `hardware` |
| `GPIO_GREEN_PIN` | `17` | Пин зелёного светодиода |
| `GPIO_RED_PIN` | `27` | Пин красного светодиода |
| `GPIO_SHUTTER_PIN` | `22` | Пин сервопривода |
| `GPIO_BUTTON_PIN` | — | Пин физической кнопки |
| `SHUTTER_OPEN_VALUE` | `1` | Положение «открыто» |
| `SHUTTER_CLOSED_VALUE` | `0` | Положение «закрыто» |
| `SHUTTER_OPEN_SECONDS` | `4` | Время открытой заслонки |
