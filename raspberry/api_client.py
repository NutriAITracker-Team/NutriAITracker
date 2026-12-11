"""HTTP-клиент эмулятора к backend NutriAI Tracker."""

from __future__ import annotations

from typing import Any

import httpx


class SnackApiError(RuntimeError):
    """Ошибка, которую можно показать пользователю."""


class SnackApiClient:
    def __init__(
        self,
        base_url: str,
        timeout: float = 5.0,
        email: str | None = None,
        password: str | None = None,
    ) -> None:
        self._client = httpx.Client(base_url=base_url, timeout=timeout)
        self._email = (email or "").strip() or None
        self._password = password or None
        self._token: str | None = None

    def close(self) -> None:
        self._client.close()

    def login(self) -> str:
        if not self._email or not self._password:
            raise SnackApiError(
                "Задайте NUTRIAI_EMAIL и NUTRIAI_PASSWORD в raspberry/.env"
            )
        try:
            response = self._client.post(
                "/auth/login",
                json={"email": self._email, "password": self._password},
            )
        except httpx.HTTPError as exc:
            raise SnackApiError("Нет связи с сервером") from exc

        if response.status_code == 401:
            raise SnackApiError("Неверный email или пароль")
        if response.status_code >= 400:
            raise SnackApiError(f"Ошибка входа: HTTP {response.status_code}")

        token = (response.json() or {}).get("access_token")
        if not token:
            raise SnackApiError("Сервер не вернул токен доступа")
        self._token = token
        return token

    def _ensure_token(self) -> None:
        if not self._token:
            self.login()

    def _request(self, method: str, path: str, **kwargs: Any) -> dict:
        self._ensure_token()
        try:
            response = self._client.request(
                method,
                path,
                headers={"Authorization": f"Bearer {self._token}"},
                **kwargs,
            )
        except httpx.HTTPError as exc:
            raise SnackApiError("Нет связи с сервером") from exc

        if response.status_code == 401:
            self._token = None
            self._ensure_token()
            try:
                response = self._client.request(
                    method,
                    path,
                    headers={"Authorization": f"Bearer {self._token}"},
                    **kwargs,
                )
            except httpx.HTTPError as exc:
                raise SnackApiError("Нет связи с сервером") from exc

        if response.status_code >= 400:
            try:
                detail = response.json().get("error", {}).get("message")
            except ValueError:
                detail = None
            raise SnackApiError(
                f"Сервер вернул HTTP {response.status_code}: "
                f"{detail or response.text[:200]}"
            )

        try:
            return response.json()
        except ValueError as exc:
            raise SnackApiError("Сервер вернул ответ не в формате JSON") from exc

    def request_snack(self, device_id: str) -> dict:
        payload = {"device_id": device_id}
        return self._normalize(
            self._request("POST", "/snack/requests", json=payload)
        )

    def status(self) -> dict:
        return self._normalize(self._request("GET", "/snack/status"))

    @staticmethod
    def _normalize(data: dict) -> dict:
        allowed = bool(data.get("allowed"))
        return {
            "allowed": allowed,
            "indicator": "GREEN" if allowed else "RED",
            "reason": data.get("reason"),
            "message": data.get("message") or (
                "Перекус разрешён" if allowed else "Перекус запрещён"
            ),
            "date": data.get("date"),
            "calories_consumed": data.get("calories_consumed"),
            "daily_norm": data.get("daily_norm"),
            "remaining_calories": data.get("remaining_calories"),
        }
