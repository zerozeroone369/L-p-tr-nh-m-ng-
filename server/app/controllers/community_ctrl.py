"""M2 Community & Subject Lookup Controller."""

from typing import Any

from sqlalchemy.orm import Session

from app.controllers.academic_helper import resolve_user_hierarchy
from app.models.academic_model import Faculties, Subjects
from app.models.user_model import Users


def get_my_communities(db: Session, user: Users) -> dict[str, Any]:
    """Return the 5-level academic community hierarchy for the authenticated user."""
    hierarchy = resolve_user_hierarchy(db, user)
    return {
        "user_id": user.user_id,
        "class_id": user.class_id,
        "school": hierarchy["school"],
        "faculty": hierarchy["faculty"],
        "major": hierarchy["major"],
        "course": hierarchy["course"],
        "class": hierarchy["class"],
        "scopes": hierarchy["scopes"],
    }


def list_subjects(
    db: Session,
    user: Users,
    faculty_id: int | None = None,
    my_faculty_only: bool = False,
) -> list[dict[str, Any]]:
    """List subjects optionally filtered by explicit faculty_id or user's faculty."""
    query = db.query(Subjects, Faculties.name.label("faculty_name")).join(
        Faculties, Subjects.faculty_id == Faculties.faculty_id
    )
    if faculty_id is not None:
        query = query.filter(Subjects.faculty_id == faculty_id)
    elif my_faculty_only:
        hierarchy = resolve_user_hierarchy(db, user)
        if hierarchy["faculty"]:
            query = query.filter(
                Subjects.faculty_id == hierarchy["faculty"]["faculty_id"]
            )

    rows = query.order_by(Subjects.subject_id.asc()).all()
    return [
        {
            "subject_id": sub.subject_id,
            "faculty_id": sub.faculty_id,
            "faculty_name": fac_name,
            "name": sub.name,
        }
        for sub, fac_name in rows
    ]
