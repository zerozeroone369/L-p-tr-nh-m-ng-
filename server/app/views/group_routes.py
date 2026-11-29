"""M6 Study Groups API Routes."""

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.controllers import auth_ctrl, group_ctrl
from app.database import get_db
from app.models.user_model import Users

router = APIRouter(prefix="/groups", tags=["M6 - Study Groups"])


class CreateGroupRequest(BaseModel):
    name: str
    subject_id: int
    goal: str | None = None
    schedule: str | None = None
    location: str | None = None
    max_members: int = 10


class JoinGroupRequest(BaseModel):
    message: str | None = None


class ProcessJoinRequestBody(BaseModel):
    status: str


@router.post("", status_code=status.HTTP_201_CREATED)
def create_group(
    payload: CreateGroupRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return group_ctrl.create_group(
        db=db,
        user=current_user,
        name=payload.name,
        subject_id=payload.subject_id,
        goal=payload.goal,
        schedule=payload.schedule,
        location=payload.location,
        max_members=payload.max_members,
    )


@router.get("")
def list_groups(
    q: str | None = Query(None),
    subject_id: int | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return group_ctrl.list_groups(
        db=db, user=current_user, q=q, subject_id=subject_id, page=page, limit=limit
    )


@router.put("/requests/{request_id}")
async def process_join_request(
    request_id: int,
    payload: ProcessJoinRequestBody,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return await group_ctrl.process_join_request(
        db=db, user=current_user, request_id=request_id, decision=payload.status
    )


@router.post("/{group_id}/join", status_code=status.HTTP_201_CREATED)
async def join_group(
    group_id: int,
    payload: JoinGroupRequest | None = None,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    msg = payload.message if payload else None
    return await group_ctrl.request_join_group(
        db=db, user=current_user, group_id=group_id, message=msg
    )


@router.get("/{group_id}/requests")
def get_join_requests(
    group_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return group_ctrl.list_join_requests(db=db, user=current_user, group_id=group_id)


@router.get("/{group_id}/members")
def get_group_members(
    group_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return group_ctrl.list_members(db=db, group_id=group_id)


@router.delete("/{group_id}/leave")
def leave_group(
    group_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return group_ctrl.leave_group(db=db, user=current_user, group_id=group_id)


@router.delete("/{group_id}/members/{user_id}")
def remove_member(
    group_id: int,
    user_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return group_ctrl.remove_member(
        db=db, leader=current_user, group_id=group_id, target_user_id=user_id
    )
