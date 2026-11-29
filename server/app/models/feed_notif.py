"""Notifications and user feed preference models (2 tables)."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Notifications(Base):
    __tablename__ = "notifications"

    notification_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    ref_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    user = relationship("Users", foreign_keys=[user_id])


class UserFeedPreferences(Base):
    __tablename__ = "user_feed_preferences"

    pref_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    show_study: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_community: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_activity: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_opportunity: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )

    user = relationship("Users", foreign_keys=[user_id])
