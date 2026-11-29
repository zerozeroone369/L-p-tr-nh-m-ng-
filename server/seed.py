"""Database initialization & idempotent seed script for StudentLife."""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Allow running directly via `python seed.py` inside server/
SERVER_DIR = Path(__file__).resolve().parent
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

from app.controllers.auth_ctrl import hash_password  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
import app.models  # noqa: E402, F401 - register all 24 ORM models
from app.models.academic_model import (  # noqa: E402
    Classes,
    Courses,
    Faculties,
    Majors,
    Schools,
    Subjects,
)
from app.models.doc_qa_model import Questions  # noqa: E402
from app.models.feed_notif import UserFeedPreferences  # noqa: E402
from app.models.group_campus import CampusPosts, GroupMembers, StudyGroups  # noqa: E402
from app.models.post_model import Posts  # noqa: E402
from app.models.user_model import SystemSettings, Users  # noqa: E402


def seed_database() -> None:
    """Create all 24 tables in PostgreSQL and populate default academic/user seed data."""
    print("[Seed] Đang tạo toàn bộ 24 bảng trong PostgreSQL...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # 1. School
        school = (
            db.query(Schools)
            .filter(Schools.name == "Đại học Kiến trúc Đà Nẵng")
            .first()
        )
        if not school:
            school = Schools(
                name="Đại học Kiến trúc Đà Nẵng",
                address="566 Núi Thành, Hải Châu, Đà Nẵng",
            )
            db.add(school)
            db.flush()

        # 2. Faculty
        faculty = (
            db.query(Faculties)
            .filter(
                Faculties.school_id == school.school_id,
                Faculties.name == "Công nghệ thông tin",
            )
            .first()
        )
        if not faculty:
            faculty = Faculties(school_id=school.school_id, name="Công nghệ thông tin")
            db.add(faculty)
            db.flush()

        # 3. Major
        major = (
            db.query(Majors)
            .filter(
                Majors.faculty_id == faculty.faculty_id,
                Majors.name == "Công nghệ thông tin",
            )
            .first()
        )
        if not major:
            major = Majors(faculty_id=faculty.faculty_id, name="Công nghệ thông tin")
            db.add(major)
            db.flush()

        # 4. Course
        course = (
            db.query(Courses)
            .filter(Courses.major_id == major.major_id, Courses.name == "Khóa 2023")
            .first()
        )
        if not course:
            course = Courses(major_id=major.major_id, name="Khóa 2023", start_year=2023)
            db.add(course)
            db.flush()

        # 5. Classes (23CT1 + 23CT2 để test phân quyền phạm vi giữa các lớp)
        class_23ct1 = (
            db.query(Classes)
            .filter(Classes.course_id == course.course_id, Classes.name == "23CT1")
            .first()
        )
        if not class_23ct1:
            class_23ct1 = Classes(course_id=course.course_id, name="23CT1")
            db.add(class_23ct1)
            db.flush()

        class_23ct2 = (
            db.query(Classes)
            .filter(Classes.course_id == course.course_id, Classes.name == "23CT2")
            .first()
        )
        if not class_23ct2:
            class_23ct2 = Classes(course_id=course.course_id, name="23CT2")
            db.add(class_23ct2)
            db.flush()

        # 6. 3 Subjects
        subject_names = [
            "Lập trình mạng",
            "Phân tích thiết kế hệ thống",
            "Cơ sở dữ liệu",
        ]
        subjects_map: dict[str, Subjects] = {}
        for sub_name in subject_names:
            sub = (
                db.query(Subjects)
                .filter(
                    Subjects.faculty_id == faculty.faculty_id,
                    Subjects.name == sub_name,
                )
                .first()
            )
            if not sub:
                sub = Subjects(faculty_id=faculty.faculty_id, name=sub_name)
                db.add(sub)
                db.flush()
            subjects_map[sub_name] = sub

        # 7. Admin account
        admin = db.query(Users).filter(Users.email == "admin@dau.edu.vn").first()
        if not admin:
            admin = Users(
                student_code="ADMIN001",
                email="admin@dau.edu.vn",
                password_hash=hash_password("Admin@123"),
                full_name="Quản trị viên DAU",
                role="Admin",
                status="Active",
                class_id=class_23ct1.class_id,
                bio="Quản trị hệ thống mạng xã hội sinh viên StudentLife DAU",
            )
            db.add(admin)
            db.flush()
            db.add(UserFeedPreferences(user_id=admin.user_id))

        # 8. Student 01 (23CT1)
        sv01 = db.query(Users).filter(Users.email == "sv01@dau.edu.vn").first()
        if not sv01:
            sv01 = Users(
                student_code="2351220001",
                email="sv01@dau.edu.vn",
                password_hash=hash_password("123456"),
                full_name="Nguyễn Văn An",
                role="Student",
                status="Active",
                class_id=class_23ct1.class_id,
                phone="0905123456",
                bio="Sinh viên lớp 23CT1 - Khoa CNTT",
            )
            db.add(sv01)
            db.flush()
            db.add(UserFeedPreferences(user_id=sv01.user_id))

        # 9. Student 02 (23CT2 - hỗ trợ test phân quyền giữa 2 lớp)
        sv02 = db.query(Users).filter(Users.email == "sv02@dau.edu.vn").first()
        if not sv02:
            sv02 = Users(
                student_code="2351220002",
                email="sv02@dau.edu.vn",
                password_hash=hash_password("123456"),
                full_name="Trần Thị Bình",
                role="Student",
                status="Active",
                class_id=class_23ct2.class_id,
                phone="0905654321",
                bio="Sinh viên lớp 23CT2 - Khoa CNTT",
            )
            db.add(sv02)
            db.flush()
            db.add(UserFeedPreferences(user_id=sv02.user_id))

        # 10. System Settings
        if not db.query(SystemSettings).filter_by(setting_key="site_name").first():
            db.add(
                SystemSettings(
                    setting_key="site_name",
                    setting_value="StudentLife - Đại học Kiến trúc Đà Nẵng",
                )
            )
        if not db.query(SystemSettings).filter_by(setting_key="max_upload_mb").first():
            db.add(SystemSettings(setting_key="max_upload_mb", setting_value="20"))

        # 11. Initial sample content (chỉ tạo nếu chưa có dữ liệu)
        if db.query(Posts).count() == 0:
            db.add(
                Posts(
                    user_id=sv01.user_id,
                    scope_type="Class",
                    scope_id=class_23ct1.class_id,
                    category="Thảo luận",
                    content="Chào cả lớp 23CT1! Nhóm mình tuần này họp ôn tập môn Lập trình mạng nhé.",
                    status="Visible",
                )
            )
            db.add(
                Posts(
                    user_id=admin.user_id,
                    scope_type="School",
                    scope_id=school.school_id,
                    category="Thông báo",
                    content="Chào mừng sinh viên Đại học Kiến trúc Đà Nẵng đến với nền tảng StudentLife!",
                    status="Visible",
                )
            )

        if db.query(Questions).count() == 0:
            db.add(
                Questions(
                    user_id=sv01.user_id,
                    subject_id=subjects_map["Lập trình mạng"].subject_id,
                    title="Sự khác nhau giữa Socket.IO và REST API trong mô hình Client-Server?",
                    content="Nhờ các bạn giải thích giúp khi nào nên dùng REST API (HTTP) và khi nào nên dùng WebSocket/Socket.IO.",
                    tags="socket.io,fastapi,network",
                )
            )

        if db.query(StudyGroups).count() == 0:
            group = StudyGroups(
                leader_id=sv01.user_id,
                subject_id=subjects_map["Lập trình mạng"].subject_id,
                name="Nhóm ôn thi Lập trình mạng 23CT1",
                goal="Hoàn thành đồ án Client-Server và ôn thi cuối kỳ",
                schedule="Thứ 4 & Thứ 6 - 19:00",
                location="Thư viện DAU tầng 3",
                max_members=8,
                status="Open",
            )
            db.add(group)
            db.flush()
            db.add(
                GroupMembers(
                    group_id=group.group_id, user_id=sv01.user_id, role="Leader"
                )
            )

        if db.query(CampusPosts).count() == 0:
            now = datetime.now(timezone.utc)
            db.add(
                CampusPosts(
                    admin_id=admin.user_id,
                    type="Event",
                    title="Ngày hội Công nghệ Sinh viên DAU TechDay 2026",
                    content="Sự kiện giao lưu chia sẻ kinh nghiệm lập trình mạng, AI và cơ hội thực tập doanh nghiệp.",
                    start_time=now + timedelta(days=7),
                    end_time=now + timedelta(days=7, hours=4),
                    status="Published",
                )
            )
            db.add(
                CampusPosts(
                    admin_id=admin.user_id,
                    type="Scholarship",
                    title="Học bổng Khuyến khích học tập HK1 2026",
                    content="Sinh viên nộp hồ sơ xét duyệt học bổng trước ngày 30 tháng này tại phòng Công tác Sinh viên.",
                    start_time=now,
                    end_time=now + timedelta(days=20),
                    status="Published",
                )
            )

        db.commit()
        print("[Seed] Khởi tạo dữ liệu mẫu thành công!")
        print("  - Admin  : admin@dau.edu.vn / Admin@123")
        print("  - Student: sv01@dau.edu.vn  / 123456 (Lớp 23CT1)")
        print("  - Student: sv02@dau.edu.vn  / 123456 (Lớp 23CT2)")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
