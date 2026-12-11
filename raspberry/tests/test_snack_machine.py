import snack_machine
from api_client import SnackApiError
from config import Config

ALLOWED = {
    "allowed": True,
    "indicator": "GREEN",
    "reason": "WITHIN_LIMIT",
    "message": "Перекус разрешён",
    "remaining_calories": 900.0,
    "daily_norm": 2200.0,
    "calories_consumed": 1300.0,
}

DENIED = {
    "allowed": False,
    "indicator": "RED",
    "reason": "LIMIT_EXCEEDED",
    "message": "Лимит калорий исчерпан.",
    "remaining_calories": -50.0,
    "daily_norm": 2200.0,
    "calories_consumed": 2250.0,
}


def make_config(**overrides) -> Config:
    data = {
        "api_url": "http://server/api/v1",
        "email": "user@example.com",
        "password": "Passw0rd!123",
        "device_id": "snack-pi-01",
        "timeout": 1.0,
        "gpio_mode": "virtual",
        "green_pin": 17,
        "red_pin": 27,
        "shutter_pin": 22,
        "button_pin": None,
        "shutter_open_value": 1.0,
        "shutter_closed_value": 0.0,
        "shutter_open_seconds": 0.0,
    }
    data.update(overrides)
    return Config(**data)


class FakeClient:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error

    def status(self):
        if self.error:
            raise self.error
        return self.result

    def request_snack(self, device_id):
        if self.error:
            raise self.error
        return self.result

    def close(self):
        pass


class FakeOutputs:
    def __init__(self):
        self.events = []
        self.indicator = None
        self.shutter = None
        self.closed = False

    def set_indicator(self, color):
        self.indicator = color
        self.events.append(("indicator", color))

    def set_shutter(self, is_open):
        self.shutter = is_open
        self.events.append(("shutter", is_open))

    def close(self):
        self.closed = True


def test_status_reports_allowed(capsys):
    outputs = FakeOutputs()
    code = snack_machine.run_headless(
        make_config(), FakeClient(ALLOWED), outputs, status_only=True
    )
    assert code == 0
    assert "INDICATOR=GREEN" in capsys.readouterr().out
    assert outputs.events == []


def test_status_reports_connection_error(capsys):
    outputs = FakeOutputs()
    code = snack_machine.run_headless(
        make_config(),
        FakeClient(error=SnackApiError("Нет связи с сервером")),
        outputs,
        status_only=True,
    )
    assert code == 2
    assert "INDICATOR=RED" in capsys.readouterr().out


def test_once_allowed_opens_shutter(capsys):
    outputs = FakeOutputs()
    code = snack_machine.run_headless(make_config(), FakeClient(ALLOWED), outputs, once=True)

    assert code == 0
    assert ("indicator", "GREEN") in outputs.events
    assert ("shutter", True) in outputs.events
    assert outputs.shutter is False
    assert outputs.indicator == "GRAY"
    assert "allowed=True" in capsys.readouterr().out


def test_once_denied_keeps_shutter_closed(capsys):
    outputs = FakeOutputs()
    code = snack_machine.run_headless(make_config(), FakeClient(DENIED), outputs, once=True)

    assert code == 1
    assert ("indicator", "RED") in outputs.events
    assert ("shutter", True) not in outputs.events
    assert "MESSAGE=Лимит калорий исчерпан." in capsys.readouterr().out


def test_once_network_error_is_fail_closed(capsys):
    outputs = FakeOutputs()
    code = snack_machine.run_headless(
        make_config(),
        FakeClient(error=SnackApiError("Нет связи с сервером")),
        outputs,
        once=True,
    )

    assert code == 2
    assert outputs.indicator == "RED"
    assert outputs.shutter is False
    assert "error=Нет связи с сервером" in capsys.readouterr().out
