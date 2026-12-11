import httpx
import pytest

from api_client import SnackApiClient, SnackApiError

ALLOWED = {
    "allowed": True,
    "reason": "WITHIN_LIMIT",
    "message": "Перекус разрешён",
    "calories_consumed": 1200.0,
    "daily_norm": 2300.0,
    "remaining_calories": 1100.0,
}


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


class FakeHttp:
    def __init__(self, *responses):
        self._responses = list(responses)
        self.calls = []

    def post(self, path, **kwargs):
        self.calls.append(("POST", path, kwargs))
        return self._responses.pop(0)

    def request(self, method, path, **kwargs):
        self.calls.append((method, path, kwargs))
        return self._responses.pop(0)

    def close(self):
        pass


def make_client(http):
    client = SnackApiClient("http://server/api/v1", email="a@b.c", password="Passw0rd!123")
    client._client = http
    return client


def test_normalize_maps_allowed_to_green():
    data = SnackApiClient._normalize(ALLOWED)
    assert data["indicator"] == "GREEN"
    assert data["remaining_calories"] == 1100.0


def test_normalize_maps_denied_to_red():
    data = SnackApiClient._normalize({"allowed": False, "reason": "LIMIT_EXCEEDED"})
    assert data["indicator"] == "RED"
    assert data["message"] == "Перекус запрещён"


def test_login_sends_credentials():
    http = FakeHttp(FakeResponse(200, {"access_token": "token-1"}))
    client = make_client(http)

    assert client.login() == "token-1"
    method, path, kwargs = http.calls[0]
    assert (method, path) == ("POST", "/auth/login")
    assert kwargs["json"] == {"email": "a@b.c", "password": "Passw0rd!123"}


def test_request_snack_passes_device_id_and_token():
    http = FakeHttp(FakeResponse(200, ALLOWED))
    client = make_client(http)
    client._token = "token-1"

    result = client.request_snack("snack-pi-01")
    assert result["allowed"] is True
    method, path, kwargs = http.calls[0]
    assert (method, path) == ("POST", "/snack/requests")
    assert kwargs["json"] == {"device_id": "snack-pi-01"}
    assert kwargs["headers"]["Authorization"] == "Bearer token-1"


def test_status_refreshes_token_on_401():
    http = FakeHttp(
        FakeResponse(401),
        FakeResponse(200, {"access_token": "token-2"}),
        FakeResponse(200, ALLOWED),
    )
    client = make_client(http)
    client._token = "expired"

    assert client.status()["allowed"] is True
    assert [call[0] for call in http.calls] == ["GET", "POST", "GET"]
    assert http.calls[2][2]["headers"]["Authorization"] == "Bearer token-2"


def test_server_error_message_is_used():
    http = FakeHttp(FakeResponse(409, {"error": {"message": "Заполните профиль"}}))
    client = make_client(http)
    client._token = "token"

    with pytest.raises(SnackApiError) as error:
        client.status()
    assert "Заполните профиль" in str(error.value)


def test_invalid_json_is_reported():
    http = FakeHttp(FakeResponse(200, None, text="oops"))
    client = make_client(http)
    client._token = "token"

    with pytest.raises(SnackApiError):
        client.status()


def test_network_error_is_wrapped():
    class BrokenHttp(FakeHttp):
        def request(self, method, path, **kwargs):
            raise httpx.ConnectError("no route")

    client = make_client(BrokenHttp())
    client._token = "token"

    with pytest.raises(SnackApiError) as error:
        client.status()
    assert "Нет связи" in str(error.value)
