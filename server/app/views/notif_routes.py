"""M9 Notification History API Routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.controllers import auth_ctrl, notif_ctrl
from app.database import get_db
from app.models.user_model import Users

router = APIRouter(prefix="/notifications", tags=["M9 - Notifications"])


@router.get("")
def get_notifications(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return notif_ctrl.list_notifications(
        db=db, user_id=current_user.user_id, page=page, limit=limit
    )


@router.put("/read-all")
def read_all_notifications(
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return notif_ctrl.mark_all_notifications_read(db=db, user_id=current_user.user_id)


@router.put("/{notification_id}/read")
def read_notification(
    notification_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return notif_ctrl.mark_notification_read(
        db=db, notification_id=notification_id, user_id=current_user.user_id
    )
