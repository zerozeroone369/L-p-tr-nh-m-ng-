"""M10 System Administration, Moderation, Academic Catalog CRUD, and Audit Log Controller."""

from typing import Any

from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.controllers.auth_ctrl import serialize_user
from app.models.academic_model import (
    Classes,
    Courses,
    Faculties,
    Majors,
    Schools,
    Subjects,
)
from app.models.doc_qa_model import Documents, Questions
from app.models.group_campus import CampusPosts, StudyGroups
from app.models.post_model import Posts, Reports
from app.models.user_model import AdminLogs, Users


def _write_log(
    db: Session,
    admin_id: int,
    action: str,
    target_type: str | None = None,
    target_id: int | None = None,
) -> None:
    db.add(
        AdminLogs(
            admin_id=admin_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
        )
    )


def get_dashboard_stats(db: Session) -> dict[str, int]:
    return {
        "total_users": db.query(Users).count(),
        "active_users": db.query(Users).filter(Users.status == "Active").count(),
        "locked_users": db.query(Users).filter(Users.status == "Locked").count(),
        "total_posts": db.query(Posts).count(),
        "total_documents": db.query(Documents).count(),
        "total_questions": db.query(Questions).count(),
        "total_study_groups": db.query(StudyGroups).count(),
        "total_campus_posts": db.query(CampusPosts).count(),
        "pending_reports": db.query(Reports).filter(Reports.status == "Pending").count(),
    }


def list_users(
    db: Session,
    q: str | None = None,
    status_filter: str | None = None,
    role_filter: str | None = None,
    page: int = 1,
    limit: int = 20,
) -> dict[str, Any]:
    query = db.query(Users)
    if status_filter and status_filter != "All":
        query = query.filter(Users.status == status_filter)
    if role_filter and role_filter != "All":
        query = query.filter(Users.role == role_filter)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Users.full_name.ilike(pattern),
                Users.email.ilike(pattern),
                Users.student_code.ilike(pattern),
            )
        )

    total = query.count()
    users = (
        query.order_by(Users.user_id.asc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": [serialize_user(db, u) for u in users],
        "total": total,
        "page": page,
        "limit": limit,
    }


def set_user_status(
    db: Session, admin: Users, target_user_id: int, new_status: str
) -> dict[str, Any]:
    if new_status not in ("Active", "Locked"):
        raise HTTPException(
            status_code=400, detail="Trạng thái phải là 'Active' hoặc 'Locked'"
        )

    target = db.query(Users).filter(Users.user_id == target_user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    if target.user_id == admin.user_id and new_status == "Locked":
        raise HTTPException(
            status_code=400, detail="Không thể tự khóa tài khoản Quản trị viên đang đăng nhập"
        )

    target.status = new_status
    _write_log(
        db=db,
        admin_id=admin.user_id,
        action=f"SET_USER_STATUS_{new_status.upper()}",
        target_type="User",
        target_id=target.user_id,
    )
    db.commit()
    db.refresh(target)
    return {
        "message": f"Đã cập nhật trạng thái tài khoản thành {new_status}",
        "user": serialize_user(db, target),
    }


def list_reports(
    db: Session, status_filter: str | None = None, page: int = 1, limit: int = 20
) -> dict[str, Any]:
    query = db.query(Reports)
    if status_filter and status_filter != "All":
        query = query.filter(Reports.status == status_filter)

    total = query.count()
    rows = (
        query.order_by(Reports.created_at.desc(), Reports.report_id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    items: list[dict[str, Any]] = []
    for r in rows:
        preview = ""
        if r.target_type == "Post":
            p = db.query(Posts).filter(Posts.post_id == r.target_id).first()
            preview = p.content[:120] if p else "[Nội dung đã bị xóa]"
        elif r.target_type == "Document":
            d = db.query(Documents).filter(Documents.document_id == r.target_id).first()
            preview = d.title if d else "[Tài liệu đã bị xóa]"
        items.append(
            {
                "report_id": r.report_id,
                "reporter_id": r.reporter_id,
                "reporter_name": r.reporter.full_name if r.reporter else "Sinh viên",
                "target_type": r.target_type,
                "target_id": r.target_id,
                "target_preview": preview,
                "reason": r.reason,
                "description": r.description,
                "status": r.status,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
        )

    return {"items": items, "total": total, "page": page, "limit": limit}


def handle_report(
    db: Session, admin: Users, report_id: int, action: str
) -> dict[str, Any]:
    if action not in ("Keep", "Hide", "Delete"):
        raise HTTPException(
            status_code=400, detail="Hành động xử lý phải là 'Keep', 'Hide' hoặc 'Delete'"
        )

    report = db.query(Reports).filter(Reports.report_id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo vi phạm")

    if action == "Keep":
        report.status = "Dismissed"
    else:
        if report.target_type == "Post":
            post = db.query(Posts).filter(Posts.post_id == report.target_id).first()
            if post:
                if action == "Hide":
                    post.status = "Hidden"
                else:
                    db.delete(post)
        elif report.target_type == "Document":
            doc = (
                db.query(Documents)
                .filter(Documents.document_id == report.target_id)
                .first()
            )
            if doc:
                if action == "Hide":
                    doc.status = "Hidden"
                else:
                    db.delete(doc)
        report.status = "Resolved"

    _write_log(
        db=db,
        admin_id=admin.user_id,
        action=f"REPORT_{action.upper()}",
        target_type=report.target_type,
        target_id=report.target_id,
    )
    db.commit()
    db.refresh(report)
    return {
        "report_id": report.report_id,
        "status": report.status,
        "action": action,
        "message": f"Đã xử lý báo cáo với hành động '{action}'",
    }


def list_admin_logs(db: Session, page: int = 1, limit: int = 30) -> dict[str, Any]:
    query = db.query(AdminLogs)
    total = query.count()
    logs = (
        query.order_by(AdminLogs.created_at.desc(), AdminLogs.log_id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": [
            {
                "log_id": lg.log_id,
                "admin_id": lg.admin_id,
                "admin_name": lg.admin.full_name if lg.admin else "Admin",
                "action": lg.action,
                "target_type": lg.target_type,
                "target_id": lg.target_id,
                "created_at": lg.created_at.isoformat() if lg.created_at else None,
            }
            for lg in logs
        ],
        "total": total,
        "page": page,
        "limit": limit,
    }


def get_academic_overview(db: Session) -> dict[str, list[dict[str, Any]]]:
    return {
        "schools": [
            {"school_id": s.school_id, "name": s.name, "address": s.address}
            for s in db.query(Schools).order_by(Schools.school_id.asc()).all()
        ],
        "faculties": [
            {"faculty_id": f.faculty_id, "school_id": f.school_id, "name": f.name}
            for f in db.query(Faculties).order_by(Faculties.faculty_id.asc()).all()
        ],
        "majors": [
            {"major_id": m.major_id, "faculty_id": m.faculty_id, "name": m.name}
            for m in db.query(Majors).order_by(Majors.major_id.asc()).all()
        ],
        "courses": [
            {
                "course_id": c.course_id,
                "major_id": c.major_id,
                "name": c.name,
                "start_year": c.start_year,
            }
            for c in db.query(Courses).order_by(Courses.course_id.asc()).all()
        ],
        "classes": [
            {"class_id": cl.class_id, "course_id": cl.course_id, "name": cl.name}
            for cl in db.query(Classes).order_by(Classes.class_id.asc()).all()
        ],
        "subjects": [
            {"subject_id": sb.subject_id, "faculty_id": sb.faculty_id, "name": sb.name}
            for sb in db.query(Subjects).order_by(Subjects.subject_id.asc()).all()
        ],
    }


ACADEMIC_ENTITY_CONFIG: dict[str, dict[str, Any]] = {
    "schools": {
        "model": Schools,
        "pk": "school_id",
        "parent_model": None,
        "parent_fk": None,
        "child_checks": [(Faculties, "school_id", "Khoa trực thuộc")],
    },
    "faculties": {
        "model": Faculties,
        "pk": "faculty_id",
        "parent_model": Schools,
        "parent_fk": "school_id",
        "child_checks": [
            (Majors, "faculty_id", "Ngành đào tạo"),
            (Subjects, "faculty_id", "Môn học"),
        ],
    },
    "majors": {
        "model": Majors,
        "pk": "major_id",
        "parent_model": Faculties,
        "parent_fk": "faculty_id",
        "child_checks": [(Courses, "major_id", "Niên khóa")],
    },
    "courses": {
        "model": Courses,
        "pk": "course_id",
        "parent_model": Majors,
        "parent_fk": "major_id",
        "child_checks": [(Classes, "course_id", "Lớp sinh hoạt")],
    },
    "classes": {
        "model": Classes,
        "pk": "class_id",
        "parent_model": Courses,
        "parent_fk": "course_id",
        "child_checks": [(Users, "class_id", "Sinh viên thuộc lớp")],
    },
    "subjects": {
        "model": Subjects,
        "pk": "subject_id",
        "parent_model": Faculties,
        "parent_fk": "faculty_id",
        "child_checks": [
            (Documents, "subject_id", "Tài liệu học tập"),
            (Questions, "subject_id", "Câu hỏi học thuật"),
            (StudyGroups, "subject_id", "Nhóm học"),
        ],
    },
}


def _get_entity_cfg(entity: str) -> dict[str, Any]:
    cfg = ACADEMIC_ENTITY_CONFIG.get(entity)
    if not cfg:
        raise HTTPException(status_code=404, detail=f"Danh mục '{entity}' không tồn tại")
    return cfg


def create_academic_item(
    db: Session,
    admin: Users,
    entity: str,
    name: str,
    parent_id: int | None = None,
    address: str | None = None,
    start_year: int | None = None,
) -> dict[str, Any]:
    cfg = _get_entity_cfg(entity)
    clean_name = name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Tên danh mục không được để trống")

    kwargs: dict[str, Any] = {"name": clean_name}
    if cfg["parent_model"] is not None:
        if parent_id is None:
            raise HTTPException(status_code=400, detail="Thiếu ID danh mục cấp cha")
        parent_pk = getattr(cfg["parent_model"], cfg["parent_fk"])
        if not db.query(cfg["parent_model"]).filter(parent_pk == parent_id).first():
            raise HTTPException(status_code=404, detail="Danh mục cấp cha không tồn tại")
        kwargs[cfg["parent_fk"]] = parent_id

    if entity == "schools" and address is not None:
        kwargs["address"] = address.strip() or None
    if entity == "courses" and start_year is not None:
        kwargs["start_year"] = start_year

    obj = cfg["model"](**kwargs)
    db.add(obj)
    db.flush()

    pk_val = getattr(obj, cfg["pk"])
    _write_log(
        db=db,
        admin_id=admin.user_id,
        action=f"CREATE_{entity.upper()}",
        target_type=entity,
        target_id=pk_val,
    )
    db.commit()
    db.refresh(obj)
    return {
        "id": pk_val,
        "name": obj.name,
        "entity": entity,
    }


def update_academic_item(
    db: Session,
    admin: Users,
    entity: str,
    item_id: int,
    name: str | None = None,
    address: str | None = None,
    start_year: int | None = None,
) -> dict[str, Any]:
    cfg = _get_entity_cfg(entity)
    pk_col = getattr(cfg["model"], cfg["pk"])
    obj = db.query(cfg["model"]).filter(pk_col == item_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Không tìm thấy mục cần cập nhật")

    if name is not None:
        clean_name = name.strip()
        if not clean_name:
            raise HTTPException(status_code=400, detail="Tên không được để trống")
        obj.name = clean_name
    if entity == "schools" and address is not None:
        obj.address = address.strip() or None
    if entity == "courses" and start_year is not None:
        obj.start_year = start_year

    _write_log(
        db=db,
        admin_id=admin.user_id,
        action=f"UPDATE_{entity.upper()}",
        target_type=entity,
        target_id=item_id,
    )
    db.commit()
    return {"id": item_id, "name": obj.name, "entity": entity}


def delete_academic_item(
    db: Session, admin: Users, entity: str, item_id: int
) -> dict[str, str]:
    cfg = _get_entity_cfg(entity)
    pk_col = getattr(cfg["model"], cfg["pk"])
    obj = db.query(cfg["model"]).filter(pk_col == item_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Không tìm thấy mục cần xóa")

    for child_model, fk_col_name, label in cfg["child_checks"]:
        fk_col = getattr(child_model, fk_col_name)
        if db.query(child_model).filter(fk_col == item_id).first():
            raise HTTPException(
                status_code=400,
                detail=f"Không thể xóa vì vẫn còn {label} phụ thuộc",
            )

    db.delete(obj)
    _write_log(
        db=db,
        admin_id=admin.user_id,
        action=f"DELETE_{entity.upper()}",
        target_type=entity,
        target_id=item_id,
    )
    db.commit()
    return {"message": f"Đã xóa {entity} #{item_id}"}
