# Автомат перекусов (Raspberry Pi)

Настольный модуль, который имитирует автомат выдачи снеков: кнопка, заслонка
и зелёный/красный индикатор. На компьютере элементы рисует Tkinter, на
Raspberry Pi — GPIO.

## Логика

1. Пользователь нажимает кнопку.
2. Модуль отправляет `POST /api/v1/snack/requests` с JWT и `device_id`.
3. Сервер сравнивает съеденные калории с суточной нормой.
4. Если лимит не превышен — зелёный индикатор, заслонка открывается на
   `SHUTTER_OPEN_SECONDS` секунд.
5. Если лимит превышен или профиль не заполнен — красный индикатор,
   заслонка закрыта.
6. При ошибке сети — fail-closed: закрытая заслонка и красный индикатор.

Каждый запрос сохраняется в `snack_requests`. Для проверки без записи
используется `GET /api/v1/snack/status`.

## Ответ API

```json
{
  "allowed": true,
  "reason": "WITHIN_LIMIT",
  "message": "Перекус разрешён: дневной лимит калорий не превышен.",
  "date": "2026-12-11",
  "calories_consumed": 1450.0,
  "daily_norm": 2300.0,
  "remaining_calories": 850.0,
  "checked_at": "2026-12-11T12:00:00+05:00"
}
```

Причины отказа: `LIMIT_EXCEEDED`, `PROFILE_INCOMPLETE`, `NO_NORM`.

## Запуск

```powershell
pip install -r raspberry\requirements.txt
Copy-Item raspberry\.env.example raspberry\.env
# заполните NUTRIAI_EMAIL и NUTRIAI_PASSWORD

python raspberry\snack_machine.py
```

Без графики:

```bash
python raspberry/snack_machine.py --headless --status
python raspberry/snack_machine.py --headless --once
```

Коды возврата `--once`: `0` — разрешено, `1` — запрещено, `2` — ошибка
связи или настроек.

## GPIO

| Элемент | Пин по умолчанию |
|---|---|
| Зелёный светодиод | GPIO 17 |
| Красный светодиод | GPIO 27 |
| Сервопривод заслонки | GPIO 22 |
| Кнопка (опционально) | `GPIO_BUTTON_PIN` |

`GPIO_MODE=hardware` включает реальные выходы через `gpiozero`. Питание
сервопривода — отдельные 5 В, светодиоды — через резистор 220–330 Ом.

## Ограничения

- Устройство авторизуется под обычным пользователем: отдельного device-токена
  в текущей версии нет.
- Заслонка и индикатор — единственные исполнительные элементы; фактическая
  выдача снека не контролируется.
