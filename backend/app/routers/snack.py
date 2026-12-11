from fastapi import APIRouter, Body, Depends, Header, Request
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_client_ip, get_current_user
from app.models import User
from app.schemas import SnackRequestIn, SnackResponse
from app.services.snack import check_snack, status_response

router = APIRouter(prefix="/snack", tags=["snack"])


@router.post("/requests", response_model=SnackResponse)
def request_snack(
    request: Request,
    data: SnackRequestIn | None = Body(default=None),
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SnackResponse:
    device_id = data.device_id if data and data.device_id else x_device_id
    return check_snack(
        db,
        current_user,
        device_id=device_id,
        ip_address=get_client_ip(request),
    )


@router.get("/status", response_model=SnackResponse)
def get_snack_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SnackResponse:
    return status_response(db, current_user)
