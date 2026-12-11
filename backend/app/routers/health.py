from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import get_db
from app.services.nutrition import now_local

router = APIRouter(tags=["health"])


@router.get("/health/live")
def live() -> dict:
    return {"status": "alive"}


@router.get("/health")
def health(response: Response, db: Session = Depends(get_db)) -> dict:
    database = "ok"
    redis_status = "ok"

    try:
        db.execute(text("SELECT 1"))
    except Exception:
        database = "error"

    try:
        import redis

        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        client.ping()
    except Exception:
        redis_status = "error"

    healthy = database == "ok" and redis_status == "ok"
    if not healthy:
        response.status_code = 503

    return {
        "status": "ok" if healthy else "degraded",
        "database": database,
        "redis": redis_status,
        "version": settings.app_version,
        "time": now_local().isoformat(),
    }
