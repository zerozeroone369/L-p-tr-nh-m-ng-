"""Study group and campus news models (4 tables)."""

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class StudyGroups(Base):
    __tablename__ = "study_groups"

    group_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    leader_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("subjects.subject_id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    schedule: Mapped[str | None] = mapped_column(String(255), nullable=True)
    location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    max_members: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Open")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    leader = relationship("Users", foreign_keys=[leader_id])
    subject = relationship("Subjects", foreign_keys=[subject_id])
    members: Mapped[list["GroupMembers"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )
    join_requests: Mapped[list["JoinRequests"]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )


class GroupMembers(Base):
    __tablename__ = "group_members"
    __table_args__ = (
        CheckConstraint("role IN ('Leader', 'Member')", name="ck_group_members_role"),
    )

    group_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("study_groups.group_id", ondelete="CASCADE"),
        primary_key=True,
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="Member")
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    group: Mapped["StudyGroups"] = relationship(back_populates="members")
    user = relationship("Users", foreign_keys=[user_id])


class JoinRequests(Base):
    __tablename__ = "join_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Pending', 'Accepted', 'Rejected')",
            name="ck_join_requests_status",
        ),
    )

    request_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    group_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("study_groups.group_id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    group: Mapped["StudyGroups"] = relationship(back_populates="join_requests")
    user = relationship("Users", foreign_keys=[user_id])


class CampusPosts(Base):
    __tablename__ = "campus_posts"
    __table_args__ = (
        CheckConstraint(
            "type IN ('Event', 'Scholarship', 'Job', 'Club')",
            name="ck_campus_posts_type",
        ),
    )

    campus_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    admin_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    start_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    end_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Published")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    admin = relationship("Users", foreign_keys=[admin_id])
