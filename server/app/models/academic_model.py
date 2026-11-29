"""Academic hierarchy and subject models (6 tables)."""

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Schools(Base):
    __tablename__ = "schools"

    school_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)

    faculties: Mapped[list["Faculties"]] = relationship(
        back_populates="school", cascade="all, delete-orphan"
    )


class Faculties(Base):
    __tablename__ = "faculties"

    faculty_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    school_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("schools.school_id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    school: Mapped["Schools"] = relationship(back_populates="faculties")
    majors: Mapped[list["Majors"]] = relationship(
        back_populates="faculty", cascade="all, delete-orphan"
    )
    subjects: Mapped[list["Subjects"]] = relationship(
        back_populates="faculty", cascade="all, delete-orphan"
    )


class Majors(Base):
    __tablename__ = "majors"

    major_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    faculty_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("faculties.faculty_id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    faculty: Mapped["Faculties"] = relationship(back_populates="majors")
    courses: Mapped[list["Courses"]] = relationship(
        back_populates="major", cascade="all, delete-orphan"
    )


class Courses(Base):
    __tablename__ = "courses"

    course_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    major_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("majors.major_id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    start_year: Mapped[int | None] = mapped_column(Integer, nullable=True)

    major: Mapped["Majors"] = relationship(back_populates="courses")
    classes: Mapped[list["Classes"]] = relationship(
        back_populates="course", cascade="all, delete-orphan"
    )


class Classes(Base):
    __tablename__ = "classes"

    class_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.course_id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    course: Mapped["Courses"] = relationship(back_populates="classes")


class Subjects(Base):
    __tablename__ = "subjects"

    subject_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    faculty_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("faculties.faculty_id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    faculty: Mapped["Faculties"] = relationship(back_populates="subjects")
