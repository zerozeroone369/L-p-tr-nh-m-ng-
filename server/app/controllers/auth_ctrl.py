"""M1 Authentication, User Profile, and JWT Security Controller."""

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import ACCESS_TOKEN_EXPIRE_MINUTES, ALGORITHM, JWT_SECRET
from app.controllers.academic_helper import resolve_user_hierarchy
from app.database import get_db
from app.models.academic_model import Classes
from app.models.feed_notif import UserFeedPreferences
from app.models.user_model import Users

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: int, role: str) -> str:
    """Create a signed JWT access token."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": expire,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        if "sub" not in payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token không hợp lệ",
            )
        return payload
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên đăng nhập đã hết hạn",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token xác thực không hợp lệ",
        ) from exc


def serialize_user(db: Session, user: Users) -> dict[str, Any]:
    """Serialize a Users ORM object with 5-level academic community summary."""
    hierarchy = resolve_user_hierarchy(db, user)
    return {
        "user_id": user.user_id,
        "student_code": user.student_code,
        "email": user.email,
        "full_name": user.full_name,
        "avatar": user.avatar,
        "phone": user.phone,
        "bio": user.bio,
        "role": user.role,
        "status": user.status,
        "class_id": user.class_id,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "community": {
            "school": hierarchy["school"],
            "faculty": hierarchy["faculty"],
            "major": hierarchy["major"],
            "course": hierarchy["course"],
            "class": hierarchy["class"],
        },
    }


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Users:
    """FastAPI dependency that validates Bearer JWT and returns the active Users row."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thiếu token xác thực Bearer",
        )

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Payload token không hợp lệ",
        ) from exc

    user = db.query(Users).filter(Users.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Người dùng không tồn tại",
        )
    if user.status == "Locked":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa",
        )
    return user


def require_admin(current_user: Users = Depends(get_current_user)) -> Users:
    """FastAPI dependency restricting access to Admin users only."""
    if current_user.role != "Admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ Quản trị viên mới có quyền thực hiện thao tác này",
        )
    return current_user


def register_user(
    db: Session,
    student_code: str,
    email: str,
    password: str,
    full_name: str,
    class_id: int | None = None,
    phone: str | None = None,
    bio: str | None = None,
) -> dict[str, Any]:
    """Register a new student account after validating uniqueness and class reference."""
    clean_email = email.strip().lower()
    clean_code = student_code.strip().upper()
    clean_name = full_name.strip()

    if not clean_email or "@" not in clean_email:
        raise HTTPException(status_code=400, detail="Email không hợp lệ")
    if not clean_code:
        raise HTTPException(status_code=400, detail="Mã sinh viên không được để trống")
    if not clean_name:
        raise HTTPException(status_code=400, detail="Họ và tên không được để trống")
    if not password or len(password) < 6:
        raise HTTPException(status_code=400, detail="Mật khẩu phải có ít nhất 6 ký tự")

    if db.query(Users).filter(Users.email == clean_email).first():
        raise HTTPException(status_code=400, detail="Email đã được đăng ký")
    if db.query(Users).filter(Users.student_code == clean_code).first():
        raise HTTPException(status_code=400, detail="Mã sinh viên đã tồn tại")

    if class_id is not None:
        cls_obj = db.query(Classes).filter(Classes.class_id == class_id).first()
        if not cls_obj:
            raise HTTPException(status_code=400, detail="Lớp học không tồn tại")

    user = Users(
        student_code=clean_code,
        email=clean_email,
        password_hash=hash_password(password),
        full_name=clean_name,
        phone=phone.strip() if phone else None,
        bio=bio.strip() if bio else None,
        role="Student",
        status="Active",
        class_id=class_id,
    )
    db.add(user)
    db.flush()

    pref = UserFeedPreferences(user_id=user.user_id)
    db.add(pref)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.user_id, user.role)
    return {
        "message": "Đăng ký tài khoản thành công",
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(db, user),
    }


def login_user(db: Session, email: str, password: str) -> dict[str, Any]:
    """Authenticate credentials, enforce Locked account check, and issue JWT."""
    identifier = email.strip()
    user = db.query(Users).filter(Users.email == identifier.lower()).first()
    if not user:
        user = db.query(Users).filter(Users.student_code == identifier.upper()).first()

    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email/Mã SV hoặc mật khẩu không chính xác",
        )

    if user.status == "Locked":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa. Vui lòng liên hệ quản trị viên.",
        )

    token = create_access_token(user.user_id, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(db, user),
    }


def update_profile(
    db: Session,
    user: Users,
    full_name: str | None = None,
    phone: str | None = None,
    bio: str | None = None,
    avatar: str | None = None,
) -> dict[str, Any]:
    """Update mutable profile attributes for the current user."""
    if full_name is not None:
        clean_name = full_name.strip()
        if not clean_name:
            raise HTTPException(status_code=400, detail="Họ và tên không được để trống")
        user.full_name = clean_name
    if phone is not None:
        user.phone = phone.strip() or None
    if bio is not None:
        user.bio = bio.strip() or None
    if avatar is not None:
        user.avatar = avatar.strip() or None

    db.commit()
    db.refresh(user)
    return {
        "message": "Cập nhật hồ sơ thành công",
        "user": serialize_user(db, user),
    }


def change_password(
    db: Session,
    user: Users,
    old_password: str,
    new_password: str,
) -> dict[str, str]:
    """Verify current password and store new bcrypt password hash."""
    if not verify_password(old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không đúng")
    if not new_password or len(new_password) < 6:
        raise HTTPException(status_code=400, detail="Mật khẩu mới phải có ít nhất 6 ký tự")
    if old_password == new_password:
        raise HTTPException(
            status_code=400, detail="Mật khẩu mới không được trùng mật khẩu cũ"
        )

    user.password_hash = hash_password(new_password)
    db.commit()
    return {"message": "Đổi mật khẩu thành công"}
