"""M8 Smart Feed & User Preferences API Routes."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.controllers import auth_ctrl, feed_ctrl
from app.database import get_db
from app.models.user_model import Users

router = APIRouter(prefix="/feed", tags=["M8 - Smart Feed"])


class FeedPreferencesRequest(BaseModel):
    show_study: bool | None = None
    show_community: bool | None = None
    show_activity: bool | None = None
    show_opportunity: bool | None = None


@router.get("/preferences")
def get_preferences(
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return feed_ctrl.get_preferences(db=db, user=current_user)


@router.put("/preferences")
def update_preferences(
    payload: FeedPreferencesRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return feed_ctrl.update_preferences(
        db=db,
        user=current_user,
        show_study=payload.show_study,
        show_community=payload.show_community,
        show_activity=payload.show_activity,
        show_opportunity=payload.show_opportunity,
    )


@router.get("")
def get_smart_feed(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    show_study: bool | None = Query(None),
    show_community: bool | None = Query(None),
    show_activity: bool | None = Query(None),
    show_opportunity: bool | None = Query(None),
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return feed_ctrl.get_smart_feed(
        db=db,
        user=current_user,
        page=page,
        limit=limit,
        show_study=show_study,
        show_community=show_community,
        show_activity=show_activity,
        show_opportunity=show_opportunity,
    )
