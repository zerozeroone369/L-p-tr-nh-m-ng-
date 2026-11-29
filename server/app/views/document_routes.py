"""M4 Study Documents API Routes."""

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.controllers import auth_ctrl, document_ctrl
from app.database import get_db
from app.models.user_model import Users

router = APIRouter(prefix="/documents", tags=["M4 - Study Documents"])


class RateDocumentRequest(BaseModel):
    score: int
    comment: str | None = None


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    subject_id: int = Form(...),
    description: str | None = Form(None),
    class_id: int | None = Form(None),
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return await document_ctrl.upload_document(
        db=db,
        user=current_user,
        file=file,
        title=title,
        subject_id=subject_id,
        description=description,
        class_id=class_id,
    )


@router.get("")
def list_documents(
    q: str | None = Query(None),
    subject_id: int | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return document_ctrl.list_documents(
        db=db,
        user=current_user,
        q=q,
        subject_id=subject_id,
        page=page,
        limit=limit,
    )


@router.get("/{document_id}/download")
def download_document(
    document_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return document_ctrl.download_document(
        db=db, user=current_user, document_id=document_id
    )


@router.post("/{document_id}/rate")
def rate_document(
    document_id: int,
    payload: RateDocumentRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return document_ctrl.rate_document(
        db=db,
        user=current_user,
        document_id=document_id,
        score=payload.score,
        comment=payload.comment,
    )
