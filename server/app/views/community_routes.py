"""M2 Community & Subjects API Routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.controllers import auth_ctrl, community_ctrl
from app.database import get_db
from app.models.user_model import Users

router = APIRouter(tags=["M2 - Communities & Subjects"])


@router.get("/communities/me")
def get_my_communities(
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return community_ctrl.get_my_communities(db=db, user=current_user)


@router.get("/subjects")
def get_subjects(
    faculty_id: int | None = Query(None),
    my_faculty_only: bool = Query(False),
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return community_ctrl.list_subjects(
        db=db,
        user=current_user,
        faculty_id=faculty_id,
        my_faculty_only=my_faculty_only,
    )
