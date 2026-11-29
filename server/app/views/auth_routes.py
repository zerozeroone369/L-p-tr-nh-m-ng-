"""M1 Authentication and Public Academic Catalog API Routes."""

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.controllers import auth_ctrl
from app.database import get_db
from app.models.academic_model import Classes, Courses, Faculties, Majors, Schools
from app.models.user_model import Users

router = APIRouter(tags=["M1 - Auth & Academic Catalog"])


class RegisterRequest(BaseModel):
    student_code: str
    email: str
    password: str
    full_name: str
    class_id: int | None = None
    phone: str | None = None
    bio: str | None = None


class LoginRequest(BaseModel):
    email: str
    password: str


class UpdateProfileRequest(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    bio: str | None = None
    avatar: str | None = None


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


@router.post("/auth/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    return auth_ctrl.register_user(
        db=db,
        student_code=payload.student_code,
        email=payload.email,
        password=payload.password,
        full_name=payload.full_name,
        class_id=payload.class_id,
        phone=payload.phone,
        bio=payload.bio,
    )


@router.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    return auth_ctrl.login_user(db=db, email=payload.email, password=payload.password)


@router.get("/auth/me")
def get_me(
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return auth_ctrl.serialize_user(db, current_user)


@router.put("/auth/profile")
def update_profile(
    payload: UpdateProfileRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return auth_ctrl.update_profile(
        db=db,
        user=current_user,
        full_name=payload.full_name,
        phone=payload.phone,
        bio=payload.bio,
        avatar=payload.avatar,
    )


@router.put("/auth/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return auth_ctrl.change_password(
        db=db,
        user=current_user,
        old_password=payload.old_password,
        new_password=payload.new_password,
    )


@router.get("/academic/schools")
def list_schools(db: Session = Depends(get_db)):
    rows = db.query(Schools).order_by(Schools.school_id.asc()).all()
    return [
        {"school_id": s.school_id, "name": s.name, "address": s.address} for s in rows
    ]


@router.get("/academic/faculties/{school_id}")
def list_faculties(school_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(Faculties)
        .filter(Faculties.school_id == school_id)
        .order_by(Faculties.faculty_id.asc())
        .all()
    )
    return [
        {"faculty_id": f.faculty_id, "school_id": f.school_id, "name": f.name}
        for f in rows
    ]


@router.get("/academic/majors/{faculty_id}")
def list_majors(faculty_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(Majors)
        .filter(Majors.faculty_id == faculty_id)
        .order_by(Majors.major_id.asc())
        .all()
    )
    return [
        {"major_id": m.major_id, "faculty_id": m.faculty_id, "name": m.name}
        for m in rows
    ]


@router.get("/academic/courses/{major_id}")
def list_courses(major_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(Courses)
        .filter(Courses.major_id == major_id)
        .order_by(Courses.course_id.asc())
        .all()
    )
    return [
        {
            "course_id": c.course_id,
            "major_id": c.major_id,
            "name": c.name,
            "start_year": c.start_year,
        }
        for c in rows
    ]


@router.get("/academic/classes/{course_id}")
def list_classes(course_id: int, db: Session = Depends(get_db)):
    rows = (
        db.query(Classes)
        .filter(Classes.course_id == course_id)
        .order_by(Classes.class_id.asc())
        .all()
    )
    return [
        {"class_id": cl.class_id, "course_id": cl.course_id, "name": cl.name}
        for cl in rows
    ]
