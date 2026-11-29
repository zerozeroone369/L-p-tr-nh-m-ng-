"""Client Controller for M2 (Communities/Subjects) & M3 (Posts, Comments, Reactions, Reports)."""

from typing import Any

from controllers.api_client import api_client


def get_my_communities() -> tuple[bool, Any]:
    return api_client.get("/communities/me")


def get_subjects(faculty_id: int | None = None) -> tuple[bool, Any]:
    params = {"faculty_id": faculty_id} if faculty_id is not None else None
    return api_client.get("/subjects", params=params)


def list_posts(
    scope_type: str | None = None,
    scope_id: int | None = None,
    category: str | None = None,
    page: int = 1,
    limit: int = 10,
) -> tuple[bool, Any]:
    params: dict[str, Any] = {"page": page, "limit": limit}
    if scope_type:
        params["scope_type"] = scope_type
    if scope_id is not None:
        params["scope_id"] = scope_id
    if category and category != "Tất cả":
        params["category"] = category
    return api_client.get("/posts", params=params)


def create_post(
    scope_type: str, scope_id: int, content: str, category: str = "Thảo luận"
) -> tuple[bool, Any]:
    return api_client.post(
        "/posts",
        json_body={
            "scope_type": scope_type,
            "scope_id": scope_id,
            "content": content,
            "category": category,
        },
    )


def update_post(post_id: int, content: str, category: str | None = None) -> tuple[bool, Any]:
    body: dict[str, Any] = {"content": content}
    if category is not None:
        body["category"] = category
    return api_client.put(f"/posts/{post_id}", json_body=body)


def delete_post(post_id: int) -> tuple[bool, Any]:
    return api_client.delete(f"/posts/{post_id}")


def list_comments(post_id: int) -> tuple[bool, Any]:
    return api_client.get(f"/posts/{post_id}/comments")


def add_comment(post_id: int, content: str) -> tuple[bool, Any]:
    return api_client.post(
        f"/posts/{post_id}/comments", json_body={"content": content}
    )


def toggle_like_post(post_id: int) -> tuple[bool, Any]:
    return api_client.post(
        f"/posts/{post_id}/reactions",
        json_body={"type": "Like"},
        params={"toggle": "true"},
    )


def report_post(
    post_id: int, reason: str, description: str | None = None
) -> tuple[bool, Any]:
    return api_client.post(
        f"/posts/{post_id}/report",
        json_body={"reason": reason, "description": description},
    )
