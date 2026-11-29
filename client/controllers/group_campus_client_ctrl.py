"""Client Controller for M6 (Study Groups) & M7 (Campus News)."""

from typing import Any

from controllers.api_client import api_client


def list_groups(
    q: str = "", subject_id: int | None = None, page: int = 1, limit: int = 10
) -> tuple[bool, Any]:
    params: dict[str, Any] = {"page": page, "limit": limit}
    if q.strip():
        params["q"] = q.strip()
    if subject_id is not None:
        params["subject_id"] = subject_id
    return api_client.get("/groups", params=params)


def create_group(
    name: str,
    subject_id: int,
    goal: str,
    schedule: str,
    location: str,
    max_members: int,
) -> tuple[bool, Any]:
    return api_client.post(
        "/groups",
        json_body={
            "name": name,
            "subject_id": subject_id,
            "goal": goal,
            "schedule": schedule,
            "location": location,
            "max_members": max_members,
        },
    )


def join_group(group_id: int, message: str = "") -> tuple[bool, Any]:
    return api_client.post(
        f"/groups/{group_id}/join", json_body={"message": message}
    )


def get_join_requests(group_id: int) -> tuple[bool, Any]:
    return api_client.get(f"/groups/{group_id}/requests")


def process_join_request(request_id: int, decision: str) -> tuple[bool, Any]:
    return api_client.put(
        f"/groups/requests/{request_id}", json_body={"status": decision}
    )


def get_group_members(group_id: int) -> tuple[bool, Any]:
    return api_client.get(f"/groups/{group_id}/members")


def leave_group(group_id: int) -> tuple[bool, Any]:
    return api_client.delete(f"/groups/{group_id}/leave")


def remove_member(group_id: int, user_id: int) -> tuple[bool, Any]:
    return api_client.delete(f"/groups/{group_id}/members/{user_id}")


def list_campus_posts(
    post_type: str | None = None, page: int = 1, limit: int = 10
) -> tuple[bool, Any]:
    params: dict[str, Any] = {"page": page, "limit": limit}
    if post_type and post_type != "All":
        params["type"] = post_type
    return api_client.get("/campus", params=params)


def create_campus_post(
    post_type: str,
    title: str,
    content: str,
    start_time: str | None = None,
    end_time: str | None = None,
) -> tuple[bool, Any]:
    return api_client.post(
        "/admin/campus",
        json_body={
            "type": post_type,
            "title": title,
            "content": content,
            "start_time": start_time,
            "end_time": end_time,
        },
    )


def delete_campus_post(campus_id: int) -> tuple[bool, Any]:
    return api_client.delete(f"/admin/campus/{campus_id}")
