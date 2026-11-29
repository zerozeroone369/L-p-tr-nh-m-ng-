"""Export all 24 SQLAlchemy ORM models so Base.metadata discovers every table."""

from app.models.academic_model import (
    Classes,
    Courses,
    Faculties,
    Majors,
    Schools,
    Subjects,
)
from app.models.doc_qa_model import (
    Answers,
    DocumentRatings,
    Documents,
    Questions,
    Votes,
)
from app.models.feed_notif import Notifications, UserFeedPreferences
from app.models.group_campus import (
    CampusPosts,
    GroupMembers,
    JoinRequests,
    StudyGroups,
)
from app.models.post_model import Comments, Posts, Reactions, Reports
from app.models.user_model import AdminLogs, SystemSettings, Users

__all__ = [
    "Schools",
    "Faculties",
    "Majors",
    "Courses",
    "Classes",
    "Subjects",
    "Users",
    "AdminLogs",
    "SystemSettings",
    "Posts",
    "Comments",
    "Reactions",
    "Reports",
    "Documents",
    "DocumentRatings",
    "Questions",
    "Answers",
    "Votes",
    "StudyGroups",
    "GroupMembers",
    "JoinRequests",
    "CampusPosts",
    "Notifications",
    "UserFeedPreferences",
]
