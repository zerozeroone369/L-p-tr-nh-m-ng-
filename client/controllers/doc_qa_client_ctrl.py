"""Client Controller for M4 (Study Documents) & M5 (Academic Q&A)."""

from typing import Any

from controllers.api_client import api_client


def list_documents(
    q: str = "", subject_id: int | None = None, page: int = 1, limit: int = 10
) -> tuple[bool, Any]:
    params: dict[str, Any] = {"page": page, "limit": limit}
    if q.strip():
        params["q"] = q.strip()
    if subject_id is not None:
        params["subject_id"] = subject_id
    return api_client.get("/documents", params=params)


def upload_document(
    file_path: str,
    title: str,
    subject_id: int,
    description: str = "",
    class_id: int | None = None,
) -> tuple[bool, Any]:
    form_data: dict[str, Any] = {
        "title": title,
        "subject_id": str(subject_id),
        "description": description,
    }
    if class_id is not None:
        form_data["class_id"] = str(class_id)
    return api_client.upload_file("/documents/upload", file_path, form_data)


def download_document(document_id: int, save_to: str) -> tuple[bool, Any]:
    return api_client.download_file(f"/documents/{document_id}/download", save_to)


def rate_document(
    document_id: int, score: int, comment: str | None = None
) -> tuple[bool, Any]:
    return api_client.post(
        f"/documents/{document_id}/rate",
        json_body={"score": score, "comment": comment},
    )


def list_questions(
    q: str = "", subject_id: int | None = None, page: int = 1, limit: int = 10
) -> tuple[bool, Any]:
    params: dict[str, Any] = {"page": page, "limit": limit}
    if q.strip():
        params["q"] = q.strip()
    if subject_id is not None:
        params["subject_id"] = subject_id
    return api_client.get("/questions", params=params)


def create_question(
    subject_id: int, title: str, content: str, tags: str | None = None
) -> tuple[bool, Any]:
    return api_client.post(
        "/questions",
        json_body={
            "subject_id": subject_id,
            "title": title,
            "content": content,
            "tags": tags,
        },
    )


def get_question_detail(question_id: int) -> tuple[bool, Any]:
    return api_client.get(f"/questions/{question_id}")


def add_answer(question_id: int, content: str) -> tuple[bool, Any]:
    return api_client.post(
        f"/questions/{question_id}/answers", json_body={"content": content}
    )


def vote_answer(answer_id: int) -> tuple[bool, Any]:
    return api_client.post(f"/answers/{answer_id}/vote")


def accept_answer(question_id: int, answer_id: int) -> tuple[bool, Any]:
    return api_client.put(f"/questions/{question_id}/accept/{answer_id}")
