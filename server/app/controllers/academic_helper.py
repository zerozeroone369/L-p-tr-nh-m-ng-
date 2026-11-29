"""Shared helper to resolve 5-level academic community hierarchy from a user's class_id."""

from typing import Any

from sqlalchemy.orm import Session

from app.models.academic_model import Classes, Courses, Faculties, Majors, Schools
from app.models.user_model import Users


def resolve_user_hierarchy(db: Session, user: Users) -> dict[str, Any]:
    """Trace Classes -> Courses -> Majors -> Faculties -> Schools for a user."""
    empty = {
        "school": None,
        "faculty": None,
        "major": None,
        "course": None,
        "class": None,
        "scopes": {},
    }
    if not user.class_id:
        return empty

    row = (
        db.query(Classes, Courses, Majors, Faculties, Schools)
        .join(Courses, Classes.course_id == Courses.course_id)
        .join(Majors, Courses.major_id == Majors.major_id)
        .join(Faculties, Majors.faculty_id == Faculties.faculty_id)
        .join(Schools, Faculties.school_id == Schools.school_id)
        .filter(Classes.class_id == user.class_id)
        .first()
    )
    if not row:
        return empty

    cls_obj, course_obj, major_obj, faculty_obj, school_obj = row
    return {
        "school": {
            "school_id": school_obj.school_id,
            "name": school_obj.name,
            "address": school_obj.address,
        },
        "faculty": {
            "faculty_id": faculty_obj.faculty_id,
            "school_id": faculty_obj.school_id,
            "name": faculty_obj.name,
        },
        "major": {
            "major_id": major_obj.major_id,
            "faculty_id": major_obj.faculty_id,
            "name": major_obj.name,
        },
        "course": {
            "course_id": course_obj.course_id,
            "major_id": course_obj.major_id,
            "name": course_obj.name,
            "start_year": course_obj.start_year,
        },
        "class": {
            "class_id": cls_obj.class_id,
            "course_id": cls_obj.course_id,
            "name": cls_obj.name,
        },
        "scopes": {
            "School": school_obj.school_id,
            "Faculty": faculty_obj.faculty_id,
            "Major": major_obj.major_id,
            "Course": course_obj.course_id,
            "Class": cls_obj.class_id,
        },
    }


def get_user_community_scopes(db: Session, user: Users) -> dict[str, int]:
    """Return mapping {School: id, Faculty: id, Major: id, Course: id, Class: id}."""
    return resolve_user_hierarchy(db, user)["scopes"]
