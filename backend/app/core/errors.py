from typing import Any


class AppError(Exception):
    """Бизнес-ошибка, которую FastAPI превращает в единый JSON-конверт."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        field: str | None = None,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.field = field
        self.details = details


def not_found(code: str, message: str, field: str | None = None) -> AppError:
    return AppError(code, message, 404, field)


def unauthorized(code: str = "TOKEN_INVALID", message: str = "Требуется авторизация") -> AppError:
    return AppError(code, message, 401)
