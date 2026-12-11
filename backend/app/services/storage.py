import io
import uuid
from datetime import date
from pathlib import Path

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from app.core.config import settings
from app.core.errors import AppError

ALLOWED_FORMATS: dict[str, tuple[str, str]] = {
    "JPEG": ("image/jpeg", "jpg"),
    "PNG": ("image/png", "png"),
    "WEBP": ("image/webp", "webp"),
}
ALLOWED_MIME = {"image/jpeg", "image/png", "image/webp", "application/octet-stream"}


def read_and_validate_image(file: UploadFile) -> tuple[bytes, str]:
    if file.content_type and file.content_type not in ALLOWED_MIME:
        raise AppError("UNSUPPORTED_MEDIA_TYPE", "Поддерживаются только JPEG, PNG и WEBP", 415, "photo")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    content = file.file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise AppError("FILE_TOO_LARGE", f"Файл больше {settings.max_upload_mb} МБ", 413, "photo")
    if not content:
        raise AppError("VALIDATION_ERROR", "Файл пустой", 422, "photo")

    try:
        with Image.open(io.BytesIO(content)) as image:
            image_format = image.format
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise AppError("UNSUPPORTED_MEDIA_TYPE", "Не удалось прочитать изображение", 415, "photo") from exc

    if image_format not in ALLOWED_FORMATS:
        raise AppError("UNSUPPORTED_MEDIA_TYPE", "Поддерживаются только JPEG, PNG и WEBP", 415, "photo")

    return content, ALLOWED_FORMATS[image_format][1]


def store_meal_photo(content: bytes, extension: str, entry_date: date) -> str:
    relative_dir = Path("meals") / f"{entry_date.year:04d}" / f"{entry_date.month:02d}" / f"{entry_date.day:02d}"
    absolute_dir = Path(settings.media_root) / relative_dir
    absolute_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.{extension}"
    (absolute_dir / filename).write_bytes(content)
    return (relative_dir / filename).as_posix()


def media_url(relative_path: str | None) -> str | None:
    if not relative_path:
        return None
    return f"/media/{relative_path}"


def mime_for_path(path: str) -> str:
    suffix = Path(path).suffix.lower()
    if suffix == ".png":
        return "image/png"
    if suffix == ".webp":
        return "image/webp"
    return "image/jpeg"


def absolute_media_path(relative_path: str) -> Path:
    return Path(settings.media_root) / relative_path


def delete_photo(relative_path: str | None) -> None:
    if not relative_path:
        return
    path = absolute_media_path(relative_path).resolve()
    media_root = Path(settings.media_root).resolve()
    if media_root not in path.parents:
        return
    try:
        path.unlink()
    except FileNotFoundError:
        pass
