import io
from datetime import date

import pytest
from PIL import Image
from starlette.datastructures import Headers, UploadFile

from app.core.config import settings
from app.core.errors import AppError
from app.services.storage import delete_photo, read_and_validate_image, store_meal_photo


def upload(data: bytes, content_type: str) -> UploadFile:
    return UploadFile(
        file=io.BytesIO(data),
        filename="meal.png",
        headers=Headers({"content-type": content_type}),
    )


def png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (32, 32), "red").save(buffer, "PNG")
    return buffer.getvalue()


def test_png_is_accepted():
    content, extension = read_and_validate_image(upload(png_bytes(), "image/png"))
    assert extension == "png"
    assert content


def test_wrong_content_type_is_rejected():
    with pytest.raises(AppError) as error:
        read_and_validate_image(upload(b"data", "text/plain"))
    assert error.value.status_code == 415


def test_broken_image_is_rejected():
    with pytest.raises(AppError) as error:
        read_and_validate_image(upload(b"not an image", "image/png"))
    assert error.value.status_code == 415


def test_size_limit(monkeypatch):
    monkeypatch.setattr(settings, "max_upload_mb", 0)
    with pytest.raises(AppError) as error:
        read_and_validate_image(upload(png_bytes(), "image/png"))
    assert error.value.status_code == 413


def test_store_and_delete_photo(media_root, monkeypatch):
    monkeypatch.setattr(settings, "media_root", str(media_root))
    relative = store_meal_photo(b"data", "jpg", date(2026, 1, 2))
    stored = media_root / relative
    assert stored.exists()
    delete_photo(relative)
    assert not stored.exists()


def test_delete_photo_does_not_escape_media_root(media_root, monkeypatch):
    monkeypatch.setattr(settings, "media_root", str(media_root / "media"))
    secret = media_root / "secret.txt"
    secret.write_text("secret", encoding="utf-8")
    delete_photo("../secret.txt")
    assert secret.exists()
