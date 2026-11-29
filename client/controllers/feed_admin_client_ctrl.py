"""Client Controller for M1 (Auth/Profile), M8 (Feed), M9 (Notifications), and M10 (Admin)."""

from typing import Any

from controllers.api_client import api_client


# --- M1 Auth & Profile & Academic ---
def login(email: str, password: str) -> tuple[bool, Any]:
    return api_client.post(
        "/auth/login",
        json_body={"email": email, "password": password},
        trigger_auth_redirect=False,
    )


def register(payload: dict[str, Any]) -> tuple[bool, Any]:
    return api_client.post(
        "/auth/register", json_body=payload, trigger_auth_redirect=False
    )


def get_me() -> tuple[bool, Any]:
    return api_client.get("/auth/me")


def update_profile(full_name: str, phone: str, bio: str) -> tuple[bool, Any]:
    return api_client.put(
        "/auth/profile",
        json_body={"full_name": full_name, "phone": phone, "bio": bio},
    )


def change_password(old_password: str, new_password: str) -> tuple[bool, Any]:
    return api_client.put(
        "/auth/change-password",
        json_body={"old_password": old_password, "new_password": new_password},
    )


def get_schools() -> tuple[bool, Any]:
    return api_client.get("/academic/schools")


def get_faculties(school_id: int) -> tuple[bool, Any]:
    return api_client.get(f"/academic/faculties/{school_id}")


def get_majors(faculty_id: int) -> tuple[bool, Any]:
    return api_client.get(f"/academic/majors/{faculty_id}")


def get_courses(major_id: int) -> tuple[bool, Any]:
    return api_client.get(f"/academic/courses/{major_id}")


def get_classes(course_id: int) -> tuple[bool, Any]:
    return api_client.get(f"/academic/classes/{course_id}")


# --- M8 Smart Feed ---
def get_feed_preferences() -> tuple[bool, Any]:
    return api_client.get("/feed/preferences")


def update_feed_preferences(prefs: dict[str, bool]) -> tuple[bool, Any]:
    return api_client.put("/feed/preferences", json_body=prefs)


def get_feed(page: int = 1, limit: int = 10, **filters: bool) -> tuple[bool, Any]:
    params: dict[str, Any] = {"page": page, "limit": limit}
    for key, val in filters.items():
        if val is not None:
            params[key] = str(val).lower()
    return api_client.get("/feed", params=params)


# --- M9 Notifications ---
def get_notifications(page: int = 1, limit: int = 25) -> tuple[bool, Any]:
    return api_client.get("/notifications", params={"page": page, "limit": limit})


def mark_notification_read(notification_id: int) -> tuple[bool, Any]:
    return api_client.put(f"/notifications/{notification_id}/read")


def mark_all_notifications_read() -> tuple[bool, Any]:
    return api_client.put("/notifications/read-all")


# --- M10 Admin ---
def get_admin_dashboard() -> tuple[bool, Any]:
    return api_client.get("/admin/dashboard")


def list_admin_users(q: str = "", status: str = "All", page: int = 1) -> tuple[bool, Any]:
    params: dict[str, Any] = {"page": page, "limit": 30}
    if q.strip():
        params["q"] = q.strip()
    if status and status != "All":
        params["status"] = status
    return api_client.get("/admin/users", params=params)


def set_user_status(user_id: int, status: str) -> tuple[bool, Any]:
    return api_client.put(f"/admin/users/{user_id}/status", json_body={"status": status})


def list_admin_reports(status: str = "All", page: int = 1) -> tuple[bool, Any]:
    params: dict[str, Any] = {"page": page, "limit": 30}
    if status and status != "All":
        params["status"] = status
    return api_client.get("/admin/reports", params=params)


def handle_report(report_id: int, action: str) -> tuple[bool, Any]:
    return api_client.put(f"/admin/reports/{report_id}", json_body={"action": action})


def list_admin_logs(page: int = 1) -> tuple[bool, Any]:
    return api_client.get("/admin/logs", params={"page": page, "limit": 40})


def get_academic_overview() -> tuple[bool, Any]:
    return api_client.get("/admin/academic/overview")


def create_academic_item(
    entity: str, name: str, parent_id: int | None = None, address: str | None = None
) -> tuple[bool, Any]:
    body: dict[str, Any] = {"name": name}
    if parent_id is not None:
        body["parent_id"] = parent_id
    if address is not None:
        body["address"] = address
    return api_client.post(f"/admin/academic/{entity}", json_body=body)


def delete_academic_item(entity: str, item_id: int) -> tuple[bool, Any]:
    return api_client.delete(f"/admin/academic/{entity}/{item_id}")
