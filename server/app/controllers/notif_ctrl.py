"""M9 Realtime Notification Socket.IO & Persistence Controller."""

from typing import Any
from urllib.parse import parse_qs

import socketio
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.controllers.auth_ctrl import decode_access_token
from app.database import SessionLocal
from app.models.feed_notif import Notifications
from app.models.user_model import Users

sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*")

# Mapping user_id <-> set of active Socket.IO session IDs
user_sockets: dict[int, set[str]] = {}
sid_to_user: dict[str, int] = {}


def _extract_token(environ: dict[str, Any], auth: Any) -> str | None:
    if isinstance(auth, dict) and auth.get("token"):
        return str(auth["token"]).strip()
    query_str = environ.get("QUERY_STRING", "")
    if query_str:
        params = parse_qs(query_str)
        if "token" in params and params["token"]:
            return params["token"][0].strip()
    return None


@sio.event
async def connect(sid: str, environ: dict[str, Any], auth: Any = None):
    """Authenticate Socket.IO client via JWT during handshake and map user_id <-> sid."""
    token = _extract_token(environ, auth)
    if not token:
        raise socketio.exceptions.ConnectionRefusedError("Missing authentication token")

    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except Exception as exc:
        raise socketio.exceptions.ConnectionRefusedError("Invalid or expired JWT") from exc

    db = SessionLocal()
    try:
        user = db.query(Users).filter(Users.user_id == user_id).first()
        if not user or user.status == "Locked":
            raise socketio.exceptions.ConnectionRefusedError("User inactive or locked")
    finally:
        db.close()

    sid_to_user[sid] = user_id
    user_sockets.setdefault(user_id, set()).add(sid)
    await sio.enter_room(sid, f"user_{user_id}")


@sio.event
async def disconnect(sid: str):
    """Clean up user_id <-> sid mappings on disconnect."""
    user_id = sid_to_user.pop(sid, None)
    if user_id is not None and user_id in user_sockets:
        user_sockets[user_id].discard(sid)
        if not user_sockets[user_id]:
            user_sockets.pop(user_id, None)


def serialize_notification(notif: Notifications) -> dict[str, Any]:
    return {
        "notification_id": notif.notification_id,
        "user_id": notif.user_id,
        "type": notif.type,
        "ref_id": notif.ref_id,
        "content": notif.content,
        "is_read": notif.is_read,
        "created_at": notif.created_at.isoformat() if notif.created_at else None,
    }


async def send_notification(
    db: Session,
    user_id: int,
    notif_type: str,
    ref_id: int | None,
    content: str,
) -> Notifications:
    """Persist a notification in PostgreSQL first, then push realtime via Socket.IO."""
    notif = Notifications(
        user_id=user_id,
        type=notif_type,
        ref_id=ref_id,
        content=content,
        is_read=False,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)

    payload = serialize_notification(notif)
    active_sids = list(user_sockets.get(user_id, set()))
    for sid in active_sids:
        try:
            await sio.emit("new_notification", payload, to=sid)
        except Exception:
            pass

    return notif


async def send_bulk_notifications(
    db: Session,
    user_ids: list[int],
    notif_type: str,
    ref_id: int | None,
    content: str,
) -> None:
    """Persist and push notifications to multiple recipients efficiently."""
    unique_ids = list(dict.fromkeys(user_ids))
    if not unique_ids:
        return

    notifs = [
        Notifications(
            user_id=uid,
            type=notif_type,
            ref_id=ref_id,
            content=content,
            is_read=False,
        )
        for uid in unique_ids
    ]
    db.add_all(notifs)
    db.commit()

    for notif in notifs:
        db.refresh(notif)
        active_sids = list(user_sockets.get(notif.user_id, set()))
        if active_sids:
            payload = serialize_notification(notif)
            for sid in active_sids:
                try:
                    await sio.emit("new_notification", payload, to=sid)
                except Exception:
                    pass


def list_notifications(
    db: Session, user_id: int, page: int = 1, limit: int = 20
) -> dict[str, Any]:
    """Fetch paginated notification history and unread counter for a user."""
    query = db.query(Notifications).filter(Notifications.user_id == user_id)
    total = query.count()
    unread_count = query.filter(Notifications.is_read.is_(False)).count()
    items = (
        query.order_by(Notifications.created_at.desc(), Notifications.notification_id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": [serialize_notification(n) for n in items],
        "unread_count": unread_count,
        "total": total,
        "page": page,
        "limit": limit,
    }


def mark_notification_read(
    db: Session, notification_id: int, user_id: int
) -> dict[str, Any]:
    """Mark a specific notification as read after checking ownership."""
    notif = (
        db.query(Notifications)
        .filter(Notifications.notification_id == notification_id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông báo")
    if notif.user_id != user_id:
        raise HTTPException(
            status_code=403, detail="Bạn không có quyền thao tác thông báo này"
        )
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return serialize_notification(notif)


def mark_all_notifications_read(db: Session, user_id: int) -> dict[str, Any]:
    """Mark all unread notifications for the user as read."""
    updated = (
        db.query(Notifications)
        .filter(Notifications.user_id == user_id, Notifications.is_read.is_(False))
        .update({"is_read": True}, synchronize_session=False)
    )
    db.commit()
    return {"message": "Đã đánh dấu tất cả thông báo là đã đọc", "updated_count": updated}
