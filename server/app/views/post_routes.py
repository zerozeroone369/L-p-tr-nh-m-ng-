"""M3 Community Posts, Comments, Reactions, and Report API Routes."""

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.controllers import auth_ctrl, post_ctrl
from app.database import get_db
from app.models.user_model import Users

router = APIRouter(prefix="/posts", tags=["M3 - Posts & Interactions"])


class CreatePostRequest(BaseModel):
    scope_type: str
    scope_id: int
    content: str
    category: str | None = "Thảo luận"
    image_url: str | None = None


class UpdatePostRequest(BaseModel):
    content: str | None = None
    category: str | None = None


class CommentRequest(BaseModel):
    content: str


class ReactionRequest(BaseModel):
    type: str = "Like"


class ReportRequest(BaseModel):
    reason: str
    description: str | None = None


@router.post("", status_code=status.HTTP_201_CREATED)
def create_post(
    payload: CreatePostRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return post_ctrl.create_post(
        db=db,
        user=current_user,
        scope_type=payload.scope_type,
        scope_id=payload.scope_id,
        content=payload.content,
        category=payload.category,
        image_url=payload.image_url,
    )


@router.get("")
def list_posts(
    scope_type: str | None = Query(None),
    scope_id: int | None = Query(None),
    category: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return post_ctrl.list_posts(
        db=db,
        user=current_user,
        scope_type=scope_type,
        scope_id=scope_id,
        category=category,
        page=page,
        limit=limit,
    )


@router.put("/{post_id}")
def update_post(
    post_id: int,
    payload: UpdatePostRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return post_ctrl.update_post(
        db=db,
        user=current_user,
        post_id=post_id,
        content=payload.content,
        category=payload.category,
    )


@router.delete("/{post_id}")
def delete_post(
    post_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return post_ctrl.delete_post(db=db, user=current_user, post_id=post_id)


@router.post("/{post_id}/comments", status_code=status.HTTP_201_CREATED)
async def add_comment(
    post_id: int,
    payload: CommentRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return await post_ctrl.add_comment(
        db=db, user=current_user, post_id=post_id, content=payload.content
    )


@router.get("/{post_id}/comments")
def list_comments(
    post_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return post_ctrl.list_comments(db=db, user=current_user, post_id=post_id)


@router.post("/{post_id}/reactions")
async def react_post(
    post_id: int,
    payload: ReactionRequest | None = None,
    toggle: bool = Query(False),
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    reaction_type = payload.type if payload else "Like"
    return await post_ctrl.react_post(
        db=db,
        user=current_user,
        post_id=post_id,
        reaction_type=reaction_type,
        toggle=toggle,
    )


@router.delete("/{post_id}/reactions")
def unreact_post(
    post_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return post_ctrl.unreact_post(db=db, user=current_user, post_id=post_id)


@router.post("/{post_id}/report", status_code=status.HTTP_201_CREATED)
def report_post(
    post_id: int,
    payload: ReportRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return post_ctrl.report_post(
        db=db,
        user=current_user,
        post_id=post_id,
        reason=payload.reason,
        description=payload.description,
    )
