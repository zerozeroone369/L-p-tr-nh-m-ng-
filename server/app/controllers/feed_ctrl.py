"""M8 Smart Feed Aggregation & Scope Priority Ranking Controller."""

from typing import Any

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.controllers.academic_helper import resolve_user_hierarchy
from app.models.academic_model import Subjects
from app.models.doc_qa_model import Documents, Questions
from app.models.feed_notif import UserFeedPreferences
from app.models.group_campus import CampusPosts
from app.models.post_model import Posts
from app.models.user_model import Users

SCOPE_WEIGHTS = {
    "Class": 4.0,
    "Course": 3.0,
    "Major": 2.5,
    "Faculty": 2.0,
    "School": 1.0,
}

SCOPE_BADGE_VN = {
    "Class": "Lớp",
    "Course": "Khóa",
    "Major": "Ngành",
    "Faculty": "Khoa",
    "School": "Trường",
}


def _get_or_create_preferences(db: Session, user_id: int) -> UserFeedPreferences:
    pref = (
        db.query(UserFeedPreferences)
        .filter(UserFeedPreferences.user_id == user_id)
        .first()
    )
    if not pref:
        pref = UserFeedPreferences(
            user_id=user_id,
            show_study=True,
            show_community=True,
            show_activity=True,
            show_opportunity=True,
        )
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def get_preferences(db: Session, user: Users) -> dict[str, bool]:
    pref = _get_or_create_preferences(db, user.user_id)
    return {
        "show_study": pref.show_study,
        "show_community": pref.show_community,
        "show_activity": pref.show_activity,
        "show_opportunity": pref.show_opportunity,
    }


def update_preferences(
    db: Session,
    user: Users,
    show_study: bool | None = None,
    show_community: bool | None = None,
    show_activity: bool | None = None,
    show_opportunity: bool | None = None,
) -> dict[str, bool]:
    pref = _get_or_create_preferences(db, user.user_id)
    if show_study is not None:
        pref.show_study = show_study
    if show_community is not None:
        pref.show_community = show_community
    if show_activity is not None:
        pref.show_activity = show_activity
    if show_opportunity is not None:
        pref.show_opportunity = show_opportunity
    db.commit()
    db.refresh(pref)
    return {
        "show_study": pref.show_study,
        "show_community": pref.show_community,
        "show_activity": pref.show_activity,
        "show_opportunity": pref.show_opportunity,
    }


def get_smart_feed(
    db: Session,
    user: Users,
    page: int = 1,
    limit: int = 10,
    show_study: bool | None = None,
    show_community: bool | None = None,
    show_activity: bool | None = None,
    show_opportunity: bool | None = None,
) -> dict[str, Any]:
    """Aggregate scoped Posts, Documents, Questions, and CampusPosts ranked by Class > Course > Major > Faculty > School."""
    pref = _get_or_create_preferences(db, user.user_id)
    use_study = pref.show_study if show_study is None else show_study
    use_community = pref.show_community if show_community is None else show_community
    use_activity = pref.show_activity if show_activity is None else show_activity
    use_opportunity = (
        pref.show_opportunity if show_opportunity is None else show_opportunity
    )

    hierarchy = resolve_user_hierarchy(db, user)
    scopes = hierarchy["scopes"]
    faculty_id = hierarchy["faculty"]["faculty_id"] if hierarchy["faculty"] else None

    feed_items: list[dict[str, Any]] = []

    # 1. Community Posts (strictly inside user's 5-level scopes)
    if use_community and scopes:
        scope_filters = [
            and_(Posts.scope_type == stype, Posts.scope_id == sid)
            for stype, sid in scopes.items()
        ]
        posts = (
            db.query(Posts)
            .filter(Posts.status == "Visible", or_(*scope_filters))
            .all()
        )
        for p in posts:
            weight = SCOPE_WEIGHTS.get(p.scope_type, 1.0)
            badge = SCOPE_BADGE_VN.get(p.scope_type, p.scope_type)
            scope_detail = hierarchy.get(p.scope_type.lower())
            scope_name = scope_detail["name"] if scope_detail else str(p.scope_id)
            feed_items.append(
                {
                    "item_type": "Post",
                    "item_id": p.post_id,
                    "title": f"[{p.category or 'Cộng đồng'}] {badge} {scope_name}",
                    "content": p.content,
                    "author_name": p.author.full_name if p.author else "Sinh viên",
                    "scope_level": p.scope_type,
                    "scope_label": f"[{badge}] {scope_name}",
                    "priority_rank": weight,
                    "category": p.category,
                    "created_at": p.created_at.isoformat() if p.created_at else None,
                    "_sort_ts": p.created_at.timestamp() if p.created_at else 0.0,
                }
            )

    # 2. Study Content (Documents + Questions scoped to user's class/faculty)
    if use_study:
        doc_query = db.query(Documents).filter(Documents.status == "Visible")
        if user.role != "Admin":
            doc_query = doc_query.filter(
                or_(Documents.class_id.is_(None), Documents.class_id == user.class_id)
            )
            if faculty_id is not None:
                doc_query = doc_query.join(
                    Subjects, Documents.subject_id == Subjects.subject_id
                ).filter(Subjects.faculty_id == faculty_id)
        for d in doc_query.all():
            is_class_doc = d.class_id is not None and d.class_id == user.class_id
            rank = 4.0 if is_class_doc else 2.0
            badge = "Lớp" if is_class_doc else "Khoa"
            feed_items.append(
                {
                    "item_type": "Document",
                    "item_id": d.document_id,
                    "title": f"[Tài liệu {d.doc_type}] {d.title}",
                    "content": d.description or f"Môn: {d.subject.name if d.subject else ''}",
                    "author_name": d.uploader.full_name if d.uploader else "Sinh viên",
                    "scope_level": "Class" if is_class_doc else "Faculty",
                    "scope_label": f"[{badge}] {d.subject.name if d.subject else 'Học tập'}",
                    "priority_rank": rank,
                    "category": "Học tập",
                    "created_at": d.created_at.isoformat() if d.created_at else None,
                    "_sort_ts": d.created_at.timestamp() if d.created_at else 0.0,
                }
            )

        q_query = db.query(Questions)
        if user.role != "Admin" and faculty_id is not None:
            q_query = q_query.join(
                Subjects, Questions.subject_id == Subjects.subject_id
            ).filter(Subjects.faculty_id == faculty_id)
        for q_obj in q_query.all():
            feed_items.append(
                {
                    "item_type": "Question",
                    "item_id": q_obj.question_id,
                    "title": f"[Hỏi đáp] {q_obj.title}",
                    "content": q_obj.content,
                    "author_name": q_obj.author.full_name if q_obj.author else "Sinh viên",
                    "scope_level": "Faculty",
                    "scope_label": f"[Khoa] {q_obj.subject.name if q_obj.subject else 'Học thuật'}",
                    "priority_rank": 2.0,
                    "category": "Hỏi đáp",
                    "created_at": q_obj.created_at.isoformat() if q_obj.created_at else None,
                    "_sort_ts": q_obj.created_at.timestamp() if q_obj.created_at else 0.0,
                }
            )

    # 3 & 4. Campus Activities (Event, Club) & Opportunities (Scholarship, Job)
    campus_types: list[str] = []
    if use_activity:
        campus_types.extend(["Event", "Club"])
    if use_opportunity:
        campus_types.extend(["Scholarship", "Job"])

    if campus_types:
        campus_items = (
            db.query(CampusPosts)
            .filter(
                CampusPosts.status == "Published",
                CampusPosts.type.in_(campus_types),
            )
            .all()
        )
        for c in campus_items:
            feed_items.append(
                {
                    "item_type": "CampusPost",
                    "item_id": c.campus_id,
                    "title": f"[{c.type}] {c.title}",
                    "content": c.content,
                    "author_name": c.admin.full_name if c.admin else "Nhà trường",
                    "scope_level": "School",
                    "scope_label": "[Trường] Campus",
                    "priority_rank": 1.0,
                    "category": c.type,
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                    "_sort_ts": c.created_at.timestamp() if c.created_at else 0.0,
                }
            )

    # Sort strictly by priority_rank DESC (Class 4 > Course 3 > Major 2.5 > Faculty 2 > School 1),
    # then newest timestamp DESC
    feed_items.sort(
        key=lambda item: (item["priority_rank"], item["_sort_ts"], item["item_id"]),
        reverse=True,
    )

    total = len(feed_items)
    start = (page - 1) * limit
    paged = feed_items[start : start + limit]
    for item in paged:
        item.pop("_sort_ts", None)

    return {
        "items": paged,
        "total": total,
        "page": page,
        "limit": limit,
        "preferences": {
            "show_study": use_study,
            "show_community": use_community,
            "show_activity": use_activity,
            "show_opportunity": use_opportunity,
        },
    }
