"""M7 Campus News, Events, Scholarships, Jobs, and Club Announcements Controller."""

from datetime import datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.controllers.notif_ctrl import send_bulk_notifications
from app.models.group_campus import CampusPosts
from app.models.user_model import AdminLogs, Users

VALID_CAMPUS_TYPES = ("Event", "Scholarship", "Job", "Club")


def _serialize_campus(item: CampusPosts) -> dict[str, Any]:
    return {
        "campus_id": item.campus_id,
        "admin_id": item.admin_id,
        "admin_name": item.admin.full_name if item.admin else "Quản trị viên",
        "type": item.type,
        "title": item.title,
        "content": item.content,
        "start_time": item.start_time.isoformat() if item.start_time else None,
        "end_time": item.end_time.isoformat() if item.end_time else None,
        "status": item.status,
        "created_at": item.created_at.isoformat() if item.created_at else None,
    }


def list_campus_posts(
    db: Session,
    post_type: str | None = None,
    page: int = 1,
    limit: int = 10,
) -> dict[str, Any]:
    query = db.query(CampusPosts).filter(CampusPosts.status == "Published")
    if post_type and post_type.strip() and post_type.strip() != "All":
        if post_type not in VALID_CAMPUS_TYPES:
            raise HTTPException(status_code=400, detail="Loại tin Campus không hợp lệ")
        query = query.filter(CampusPosts.type == post_type)

    total = query.count()
    items = (
        query.order_by(CampusPosts.created_at.desc(), CampusPosts.campus_id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": [_serialize_campus(item) for item in items],
        "total": total,
        "page": page,
        "limit": limit,
    }


async def create_campus_post(
    db: Session,
    admin: Users,
    post_type: str,
    title: str,
    content: str,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
) -> dict[str, Any]:
    if post_type not in VALID_CAMPUS_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Loại tin Campus phải là Event, Scholarship, Job hoặc Club",
        )
    clean_title = title.strip()
    clean_content = content.strip()
    if not clean_title or not clean_content:
        raise HTTPException(
            status_code=400, detail="Tiêu đề và nội dung tin Campus không được để trống"
        )

    post = CampusPosts(
        admin_id=admin.user_id,
        type=post_type,
        title=clean_title,
        content=clean_content,
        start_time=start_time,
        end_time=end_time,
        status="Published",
    )
    db.add(post)
    db.flush()

    db.add(
        AdminLogs(
            admin_id=admin.user_id,
            action="CREATE_CAMPUS_POST",
            target_type="CampusPost",
            target_id=post.campus_id,
        )
    )
    db.commit()
    db.refresh(post)

    student_ids = [
        row[0]
        for row in db.query(Users.user_id)
        .filter(Users.status == "Active", Users.user_id != admin.user_id)
        .all()
    ]
    await send_bulk_notifications(
        db=db,
        user_ids=student_ids,
        notif_type="CAMPUS",
        ref_id=post.campus_id,
        content=f"[Campus - {post.type}] {post.title}",
    )

    return _serialize_campus(post)


def update_campus_post(
    db: Session,
    admin: Users,
    campus_id: int,
    post_type: str | None = None,
    title: str | None = None,
    content: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    status_val: str | None = None,
) -> dict[str, Any]:
    post = db.query(CampusPosts).filter(CampusPosts.campus_id == campus_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Không tìm thấy bản tin Campus")

    if post_type is not None:
        if post_type not in VALID_CAMPUS_TYPES:
            raise HTTPException(status_code=400, detail="Loại tin Campus không hợp lệ")
        post.type = post_type
    if title is not None:
        clean_title = title.strip()
        if not clean_title:
            raise HTTPException(status_code=400, detail="Tiêu đề không được để trống")
        post.title = clean_title
    if content is not None:
        clean_content = content.strip()
        if not clean_content:
            raise HTTPException(status_code=400, detail="Nội dung không được để trống")
        post.content = clean_content
    if start_time is not None:
        post.start_time = start_time
    if end_time is not None:
        post.end_time = end_time
    if status_val is not None:
        post.status = status_val

    db.add(
        AdminLogs(
            admin_id=admin.user_id,
            action="UPDATE_CAMPUS_POST",
            target_type="CampusPost",
            target_id=post.campus_id,
        )
    )
    db.commit()
    db.refresh(post)
    return _serialize_campus(post)


def delete_campus_post(db: Session, admin: Users, campus_id: int) -> dict[str, str]:
    post = db.query(CampusPosts).filter(CampusPosts.campus_id == campus_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Không tìm thấy bản tin Campus")

    db.delete(post)
    db.add(
        AdminLogs(
            admin_id=admin.user_id,
            action="DELETE_CAMPUS_POST",
            target_type="CampusPost",
            target_id=campus_id,
        )
    )
    db.commit()
    return {"message": "Đã xóa bản tin Campus"}
