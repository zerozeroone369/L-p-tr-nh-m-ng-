"""M4 Study Document Sharing, Validation, Download, and Rating Controller."""

import uuid
from pathlib import Path
from typing import Any

from fastapi import HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import MAX_UPLOAD_SIZE_BYTES, UPLOAD_DIR
from app.models.academic_model import Classes, Subjects
from app.models.doc_qa_model import DocumentRatings, Documents
from app.models.user_model import Users

ALLOWED_EXTENSIONS = {
    ".pdf": "PDF",
    ".docx": "DOCX",
}

ALLOWED_MIME_TYPES = {
    "PDF": {"application/pdf", "application/octet-stream"},
    "DOCX": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream",
    },
}


def _serialize_document(db: Session, doc: Documents) -> dict[str, Any]:
    avg_score, rating_count = (
        db.query(
            func.coalesce(func.avg(DocumentRatings.score), 0.0),
            func.count(DocumentRatings.rating_id),
        )
        .filter(DocumentRatings.document_id == doc.document_id)
        .first()
    )
    return {
        "document_id": doc.document_id,
        "uploader_id": doc.uploader_id,
        "uploader_name": doc.uploader.full_name if doc.uploader else "Sinh viên",
        "subject_id": doc.subject_id,
        "subject_name": doc.subject.name if doc.subject else "",
        "class_id": doc.class_id,
        "title": doc.title,
        "description": doc.description,
        "doc_type": doc.doc_type,
        "download_count": doc.download_count,
        "avg_score": round(float(avg_score or 0.0), 2),
        "rating_count": int(rating_count or 0),
        "status": doc.status,
        "created_at": doc.created_at.isoformat() if doc.created_at else None,
    }


async def upload_document(
    db: Session,
    user: Users,
    file: UploadFile,
    title: str,
    subject_id: int,
    description: str | None = None,
    class_id: int | None = None,
) -> dict[str, Any]:
    """Validate extension/MIME/size (<=20MB), save file locally, and persist metadata."""
    clean_title = title.strip()
    if not clean_title:
        raise HTTPException(status_code=400, detail="Tiêu đề tài liệu không được để trống")

    subject = db.query(Subjects).filter(Subjects.subject_id == subject_id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Môn học không tồn tại")

    if class_id is not None:
        cls_obj = db.query(Classes).filter(Classes.class_id == class_id).first()
        if not cls_obj:
            raise HTTPException(status_code=404, detail="Lớp học không tồn tại")
        if user.role != "Admin" and user.class_id != class_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bạn chỉ được chia sẻ tài liệu cho lớp của mình hoặc toàn khoa",
            )

    original_name = (file.filename or "").strip()
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Chỉ chấp nhận tệp định dạng .pdf hoặc .docx",
        )

    doc_type = ALLOWED_EXTENSIONS[ext]
    content_type = (file.content_type or "").lower().split(";")[0].strip()
    if content_type and content_type not in ALLOWED_MIME_TYPES[doc_type]:
        raise HTTPException(
            status_code=400,
            detail=f"MIME type không hợp lệ cho tệp {doc_type}: {content_type}",
        )

    # Read up to MAX_UPLOAD_SIZE_BYTES + 1 bytes to strictly enforce <= 20MB server-side
    chunks: list[bytes] = []
    total_size = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total_size += len(chunk)
        if total_size > MAX_UPLOAD_SIZE_BYTES:
            raise HTTPException(
                status_code=400,
                detail="Kích thước tệp vượt quá giới hạn tối đa 20 MB",
            )
        chunks.append(chunk)

    if total_size == 0:
        raise HTTPException(status_code=400, detail="Tệp tải lên không được rỗng")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    target_path = UPLOAD_DIR / stored_filename
    target_path.write_bytes(b"".join(chunks))

    doc = Documents(
        uploader_id=user.user_id,
        subject_id=subject_id,
        class_id=class_id,
        title=clean_title,
        description=description.strip() if description else None,
        file_path=stored_filename,
        doc_type=doc_type,
        download_count=0,
        status="Visible",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return _serialize_document(db, doc)


def list_documents(
    db: Session,
    user: Users,
    q: str | None = None,
    subject_id: int | None = None,
    page: int = 1,
    limit: int = 10,
) -> dict[str, Any]:
    """Search and paginate visible study documents accessible to the user."""
    query = db.query(Documents).filter(Documents.status == "Visible")

    if user.role != "Admin":
        query = query.filter(
            or_(Documents.class_id.is_(None), Documents.class_id == user.class_id)
        )

    if subject_id is not None:
        query = query.filter(Documents.subject_id == subject_id)

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(Documents.title.ilike(pattern), Documents.description.ilike(pattern))
        )

    total = query.count()
    docs = (
        query.order_by(Documents.created_at.desc(), Documents.document_id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": [_serialize_document(db, d) for d in docs],
        "total": total,
        "page": page,
        "limit": limit,
    }


def download_document(db: Session, user: Users, document_id: int) -> FileResponse:
    """Validate access, increment download counter, and stream stored file."""
    doc = db.query(Documents).filter(Documents.document_id == document_id).first()
    if not doc or doc.status != "Visible":
        raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu")

    if (
        doc.class_id is not None
        and user.role != "Admin"
        and doc.class_id != user.class_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài liệu này chỉ dành riêng cho lớp khác",
        )

    safe_path = (UPLOAD_DIR / Path(doc.file_path).name).resolve()
    if not safe_path.is_file() or UPLOAD_DIR.resolve() not in safe_path.parents:
        raise HTTPException(
            status_code=404, detail="Tệp vật lý không còn tồn tại trên máy chủ"
        )

    doc.download_count += 1
    db.commit()

    ext = ".pdf" if doc.doc_type == "PDF" else ".docx"
    download_name = f"{doc.title}{ext}".replace("/", "_").replace("\\", "_")
    media_type = (
        "application/pdf"
        if doc.doc_type == "PDF"
        else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    return FileResponse(path=str(safe_path), filename=download_name, media_type=media_type)


def rate_document(
    db: Session,
    user: Users,
    document_id: int,
    score: int,
    comment: str | None = None,
) -> dict[str, Any]:
    """Rate a document 1..5 stars once per user (enforcing UNIQUE(document_id, user_id))."""
    if score < 1 or score > 5:
        raise HTTPException(status_code=400, detail="Điểm đánh giá phải từ 1 đến 5 sao")

    doc = db.query(Documents).filter(Documents.document_id == document_id).first()
    if not doc or doc.status != "Visible":
        raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu")

    existing = (
        db.query(DocumentRatings)
        .filter(
            DocumentRatings.document_id == document_id,
            DocumentRatings.user_id == user.user_id,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Bạn đã đánh giá tài liệu này rồi")

    rating = DocumentRatings(
        document_id=document_id,
        user_id=user.user_id,
        score=score,
        comment=comment.strip() if comment else None,
    )
    db.add(rating)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=400, detail="Bạn đã đánh giá tài liệu này rồi"
        ) from exc

    db.refresh(doc)
    return {
        "message": "Đánh giá tài liệu thành công",
        "document": _serialize_document(db, doc),
    }
