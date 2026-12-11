import pytest

from config import Config

ENV_KEYS = (
    "NUTRIAI_API_URL",
    "NUTRIAI_EMAIL",
    "NUTRIAI_PASSWORD",
    "NUTRIAI_DEVICE_ID",
    "NUTRIAI_TIMEOUT",
    "GPIO_MODE",
    "GPIO_GREEN_PIN",
    "GPIO_RED_PIN",
    "GPIO_SHUTTER_PIN",
    "GPIO_BUTTON_PIN",
    "SHUTTER_OPEN_VALUE",
    "SHUTTER_CLOSED_VALUE",
    "SHUTTER_OPEN_SECONDS",
)


def make_config(**overrides) -> Config:
    data = {
        "api_url": "http://server/api/v1",
        "email": "user@example.com",
        "password": "Passw0rd!123",
        "device_id": "pi-1",
        "timeout": 5.0,
        "gpio_mode": "virtual",
        "green_pin": 17,
        "red_pin": 27,
        "shutter_pin": 22,
        "button_pin": None,
        "shutter_open_value": 1.0,
        "shutter_closed_value": 0.0,
        "shutter_open_seconds": 4.0,
    }
    data.update(overrides)
    return Config(**data)


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for key in ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def test_defaults():
    config = Config.from_env()
    assert config.api_url == "http://localhost:8000/api/v1"
    assert config.device_id == "snack-pi-01"
    assert config.gpio_mode == "virtual"
    assert config.button_pin is None


def test_env_values(monkeypatch):
    monkeypatch.setenv("NUTRIAI_API_URL", "http://host:9000/api/v1/")
    monkeypatch.setenv("NUTRIAI_EMAIL", "demo@example.com")
    monkeypatch.setenv("NUTRIAI_PASSWORD", "secret")
    monkeypatch.setenv("NUTRIAI_DEVICE_ID", "snack-pi-07")
    monkeypatch.setenv("GPIO_MODE", "HARDWARE")
    monkeypatch.setenv("GPIO_BUTTON_PIN", "23")
    monkeypatch.setenv("SHUTTER_OPEN_SECONDS", "2.5")

    config = Config.from_env()
    assert config.api_url == "http://host:9000/api/v1"
    assert config.email == "demo@example.com"
    assert config.gpio_mode == "hardware"
    assert config.button_pin == 23
    assert config.shutter_open_seconds == 2.5


def test_validate_auth_requires_credentials():
    with pytest.raises(ValueError):
        make_config(email="", password="").validate_auth()
    make_config().validate_auth()


def test_validate_gpio_rejects_unknown_mode():
    with pytest.raises(ValueError):
        make_config(gpio_mode="fake").validate_gpio()
