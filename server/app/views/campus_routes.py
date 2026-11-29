"""M7 Campus News API Routes (Student Read & Admin CRUD)."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.controllers import auth_ctrl, campus_ctrl
from app.database import get_db
from app.models.user_model import Users

router = APIRouter(tags=["M7 - Campus News"])


class CampusPostRequest(BaseModel):
    type: str
    title: str
    content: str
    start_time: datetime | None = None
    end_time: datetime | None = None


class CampusPostUpdateRequest(BaseModel):
    type: str | None = None
    title: str | None = None
    content: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    status: str | None = None


@router.get("/campus")
def list_campus_posts(
    type: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return campus_ctrl.list_campus_posts(
        db=db, post_type=type, page=page, limit=limit
    )


@router.post("/admin/campus", status_code=status.HTTP_201_CREATED)
async def create_campus_post(
    payload: CampusPostRequest,
    admin: Users = Depends(auth_ctrl.require_admin),
    db: Session = Depends(get_db),
):
    return await campus_ctrl.create_campus_post(
        db=db,
        admin=admin,
        post_type=payload.type,
        title=payload.title,
        content=payload.content,
        start_time=payload.start_time,
        end_time=payload.end_time,
    )


@router.put("/admin/campus/{campus_id}")
def update_campus_post(
    campus_id: int,
    payload: CampusPostUpdateRequest,
    admin: Users = Depends(auth_ctrl.require_admin),
    db: Session = Depends(get_db),
):
    return campus_ctrl.update_campus_post(
        db=db,
        admin=admin,
        campus_id=campus_id,
        post_type=payload.type,
        title=payload.title,
        content=payload.content,
        start_time=payload.start_time,
        end_time=payload.end_time,
        status_val=payload.status,
    )


@router.delete("/admin/campus/{campus_id}")
def delete_campus_post(
    campus_id: int,
    admin: Users = Depends(auth_ctrl.require_admin),
    db: Session = Depends(get_db),
):
    return campus_ctrl.delete_campus_post(db=db, admin=admin, campus_id=campus_id)
