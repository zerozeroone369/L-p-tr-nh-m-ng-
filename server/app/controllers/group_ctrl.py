"""M6 Study Groups, Join Requests, Approval Capacity Lock, and Member Management Controller."""

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.controllers.notif_ctrl import send_notification
from app.models.academic_model import Subjects
from app.models.group_campus import GroupMembers, JoinRequests, StudyGroups
from app.models.user_model import Users


def _serialize_group(
    db: Session, group: StudyGroups, current_user_id: int
) -> dict[str, Any]:
    current_members = (
        db.query(func.count(GroupMembers.user_id))
        .filter(GroupMembers.group_id == group.group_id)
        .scalar()
        or 0
    )

    member = (
        db.query(GroupMembers)
        .filter(
            GroupMembers.group_id == group.group_id,
            GroupMembers.user_id == current_user_id,
        )
        .first()
    )
    if member:
        my_status = member.role  # 'Leader' or 'Member'
    else:
        pending = (
            db.query(JoinRequests)
            .filter(
                JoinRequests.group_id == group.group_id,
                JoinRequests.user_id == current_user_id,
                JoinRequests.status == "Pending",
            )
            .first()
        )
        my_status = "Pending" if pending else "None"

    return {
        "group_id": group.group_id,
        "leader_id": group.leader_id,
        "leader_name": group.leader.full_name if group.leader else "Sinh viên",
        "subject_id": group.subject_id,
        "subject_name": group.subject.name if group.subject else "",
        "name": group.name,
        "goal": group.goal,
        "schedule": group.schedule,
        "location": group.location,
        "max_members": group.max_members,
        "current_members": int(current_members),
        "is_full": int(current_members) >= group.max_members,
        "status": group.status,
        "my_status": my_status,
        "created_at": group.created_at.isoformat() if group.created_at else None,
    }


def create_group(
    db: Session,
    user: Users,
    name: str,
    subject_id: int,
    goal: str | None = None,
    schedule: str | None = None,
    location: str | None = None,
    max_members: int = 10,
) -> dict[str, Any]:
    clean_name = name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Tên nhóm học không được để trống")
    if max_members < 2 or max_members > 200:
        raise HTTPException(
            status_code=400, detail="Sĩ số tối đa phải nằm trong khoảng 2 đến 200"
        )

    subject = db.query(Subjects).filter(Subjects.subject_id == subject_id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Môn học không tồn tại")

    group = StudyGroups(
        leader_id=user.user_id,
        subject_id=subject_id,
        name=clean_name,
        goal=goal.strip() if goal else None,
        schedule=schedule.strip() if schedule else None,
        location=location.strip() if location else None,
        max_members=max_members,
        status="Open",
    )
    db.add(group)
    db.flush()

    db.add(
        GroupMembers(
            group_id=group.group_id,
            user_id=user.user_id,
            role="Leader",
        )
    )
    db.commit()
    db.refresh(group)
    return _serialize_group(db, group, user.user_id)


def list_groups(
    db: Session,
    user: Users,
    q: str | None = None,
    subject_id: int | None = None,
    page: int = 1,
    limit: int = 10,
) -> dict[str, Any]:
    query = db.query(StudyGroups)
    if subject_id is not None:
        query = query.filter(StudyGroups.subject_id == subject_id)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                StudyGroups.name.ilike(pattern),
                StudyGroups.goal.ilike(pattern),
                StudyGroups.location.ilike(pattern),
            )
        )

    total = query.count()
    items = (
        query.order_by(StudyGroups.created_at.desc(), StudyGroups.group_id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": [_serialize_group(db, g, user.user_id) for g in items],
        "total": total,
        "page": page,
        "limit": limit,
    }


async def request_join_group(
    db: Session,
    user: Users,
    group_id: int,
    message: str | None = None,
) -> dict[str, Any]:
    group = db.query(StudyGroups).filter(StudyGroups.group_id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm học")
    if group.status == "Closed":
        raise HTTPException(status_code=400, detail="Nhóm học đã đóng tuyển thành viên")

    existing_member = (
        db.query(GroupMembers)
        .filter(
            GroupMembers.group_id == group_id, GroupMembers.user_id == user.user_id
        )
        .first()
    )
    if existing_member:
        raise HTTPException(status_code=400, detail="Bạn đã là thành viên của nhóm này")

    existing_req = (
        db.query(JoinRequests)
        .filter(
            JoinRequests.group_id == group_id,
            JoinRequests.user_id == user.user_id,
            JoinRequests.status == "Pending",
        )
        .first()
    )
    if existing_req:
        raise HTTPException(
            status_code=400, detail="Bạn đã gửi đơn xin tham gia và đang chờ duyệt"
        )

    req = JoinRequests(
        group_id=group_id,
        user_id=user.user_id,
        message=message.strip() if message else None,
        status="Pending",
    )
    db.add(req)
    db.commit()
    db.refresh(req)

    await send_notification(
        db=db,
        user_id=group.leader_id,
        notif_type="JOIN_REQUEST",
        ref_id=group_id,
        content=f"{user.full_name} xin tham gia nhóm {group.name}",
    )

    return {
        "request_id": req.request_id,
        "group_id": req.group_id,
        "user_id": req.user_id,
        "message": req.message,
        "status": req.status,
        "created_at": req.created_at.isoformat() if req.created_at else None,
    }


def list_join_requests(
    db: Session, user: Users, group_id: int
) -> list[dict[str, Any]]:
    group = db.query(StudyGroups).filter(StudyGroups.group_id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm học")
    if group.leader_id != user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ Trưởng nhóm mới được xem danh sách đơn xin tham gia",
        )

    rows = (
        db.query(JoinRequests)
        .filter(JoinRequests.group_id == group_id)
        .order_by(JoinRequests.created_at.desc(), JoinRequests.request_id.desc())
        .all()
    )
    return [
        {
            "request_id": r.request_id,
            "group_id": r.group_id,
            "user_id": r.user_id,
            "applicant_name": r.user.full_name if r.user else "Sinh viên",
            "applicant_code": r.user.student_code if r.user else "",
            "message": r.message,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


async def process_join_request(
    db: Session, user: Users, request_id: int, decision: str
) -> dict[str, Any]:
    if decision not in ("Accepted", "Rejected"):
        raise HTTPException(
            status_code=400, detail="Trạng thái xử lý phải là 'Accepted' hoặc 'Rejected'"
        )

    req = db.query(JoinRequests).filter(JoinRequests.request_id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn xin tham gia")

    # Lock StudyGroups row to guarantee atomic capacity check under concurrent requests
    group = (
        db.query(StudyGroups)
        .filter(StudyGroups.group_id == req.group_id)
        .with_for_update()
        .first()
    )
    if not group:
        raise HTTPException(status_code=404, detail="Nhóm học không tồn tại")

    if group.leader_id != user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ Trưởng nhóm mới có quyền duyệt đơn tham gia",
        )

    if req.status != "Pending":
        raise HTTPException(
            status_code=400, detail="Đơn tham gia này đã được xử lý trước đó"
        )

    if decision == "Accepted":
        current_members = (
            db.query(func.count(GroupMembers.user_id))
            .filter(GroupMembers.group_id == group.group_id)
            .scalar()
            or 0
        )
        if current_members >= group.max_members:
            db.rollback()
            raise HTTPException(status_code=400, detail="Nhóm đã đủ sĩ số")

        already_member = (
            db.query(GroupMembers)
            .filter(
                GroupMembers.group_id == group.group_id,
                GroupMembers.user_id == req.user_id,
            )
            .first()
        )
        if not already_member:
            db.add(
                GroupMembers(
                    group_id=group.group_id, user_id=req.user_id, role="Member"
                )
            )
        req.status = "Accepted"
        db.commit()
        await send_notification(
            db=db,
            user_id=req.user_id,
            notif_type="JOIN_ACCEPTED",
            ref_id=group.group_id,
            content=f"Đơn xin tham gia nhóm '{group.name}' của bạn đã được chấp nhận!",
        )
    else:
        req.status = "Rejected"
        db.commit()
        await send_notification(
            db=db,
            user_id=req.user_id,
            notif_type="JOIN_REJECTED",
            ref_id=group.group_id,
            content=f"Đơn xin tham gia nhóm '{group.name}' của bạn đã bị từ chối.",
        )

    db.refresh(req)
    return {
        "request_id": req.request_id,
        "group_id": req.group_id,
        "user_id": req.user_id,
        "status": req.status,
    }


def list_members(db: Session, group_id: int) -> list[dict[str, Any]]:
    group = db.query(StudyGroups).filter(StudyGroups.group_id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm học")

    rows = (
        db.query(GroupMembers)
        .filter(GroupMembers.group_id == group_id)
        .order_by(GroupMembers.role.asc(), GroupMembers.joined_at.asc())
        .all()
    )
    return [
        {
            "group_id": m.group_id,
            "user_id": m.user_id,
            "full_name": m.user.full_name if m.user else "Sinh viên",
            "student_code": m.user.student_code if m.user else "",
            "role": m.role,
            "joined_at": m.joined_at.isoformat() if m.joined_at else None,
        }
        for m in rows
    ]


def leave_group(db: Session, user: Users, group_id: int) -> dict[str, str]:
    group = db.query(StudyGroups).filter(StudyGroups.group_id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm học")

    member = (
        db.query(GroupMembers)
        .filter(
            GroupMembers.group_id == group_id, GroupMembers.user_id == user.user_id
        )
        .first()
    )
    if not member:
        raise HTTPException(status_code=400, detail="Bạn không phải thành viên nhóm này")
    if member.role == "Leader":
        raise HTTPException(
            status_code=400,
            detail="Trưởng nhóm không thể rời nhóm trực tiếp. Hãy giải tán hoặc chuyển quyền trước.",
        )

    db.delete(member)
    db.commit()
    return {"message": "Bạn đã rời khỏi nhóm học"}


def remove_member(
    db: Session, leader: Users, group_id: int, target_user_id: int
) -> dict[str, str]:
    group = db.query(StudyGroups).filter(StudyGroups.group_id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhóm học")
    if group.leader_id != leader.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ Trưởng nhóm mới có quyền xóa thành viên",
        )
    if target_user_id == leader.user_id:
        raise HTTPException(status_code=400, detail="Không thể tự xóa Trưởng nhóm")

    member = (
        db.query(GroupMembers)
        .filter(
            GroupMembers.group_id == group_id, GroupMembers.user_id == target_user_id
        )
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Thành viên không tồn tại trong nhóm")

    db.delete(member)
    db.commit()
    return {"message": "Đã xóa thành viên khỏi nhóm"}
