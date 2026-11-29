"""M10 Admin Dashboard, User Status, Reports, Logs, and Academic CRUD Routes."""

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.controllers import admin_ctrl, auth_ctrl
from app.database import get_db
from app.models.user_model import Users

router = APIRouter(
    prefix="/admin",
    tags=["M10 - Admin Administration"],
    dependencies=[Depends(auth_ctrl.require_admin)],
)


class UserStatusRequest(BaseModel):
    status: str


class HandleReportRequest(BaseModel):
    action: str


class AcademicItemCreateRequest(BaseModel):
    name: str
    parent_id: int | None = None
    address: str | None = None
    start_year: int | None = None


class AcademicItemUpdateRequest(BaseModel):
    name: str | None = None
    address: str | None = None
    start_year: int | None = None


@router.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    return admin_ctrl.get_dashboard_stats(db=db)


@router.get("/users")
def list_users(
    q: str | None = Query(None),
    status_filter: str | None = Query(None, alias="status"),
    role_filter: str | None = Query(None, alias="role"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return admin_ctrl.list_users(
        db=db,
        q=q,
        status_filter=status_filter,
        role_filter=role_filter,
        page=page,
        limit=limit,
    )


@router.put("/users/{user_id}/status")
def set_user_status(
    user_id: int,
    payload: UserStatusRequest,
    admin: Users = Depends(auth_ctrl.require_admin),
    db: Session = Depends(get_db),
):
    return admin_ctrl.set_user_status(
        db=db, admin=admin, target_user_id=user_id, new_status=payload.status
    )


@router.get("/reports")
def list_reports(
    status_filter: str | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return admin_ctrl.list_reports(
        db=db, status_filter=status_filter, page=page, limit=limit
    )


@router.put("/reports/{report_id}")
def handle_report(
    report_id: int,
    payload: HandleReportRequest,
    admin: Users = Depends(auth_ctrl.require_admin),
    db: Session = Depends(get_db),
):
    return admin_ctrl.handle_report(
        db=db, admin=admin, report_id=report_id, action=payload.action
    )


@router.get("/logs")
def list_logs(
    page: int = Query(1, ge=1),
    limit: int = Query(30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return admin_ctrl.list_admin_logs(db=db, page=page, limit=limit)


@router.get("/academic/overview")
def get_academic_overview(db: Session = Depends(get_db)):
    return admin_ctrl.get_academic_overview(db=db)


@router.post("/academic/{entity}", status_code=status.HTTP_201_CREATED)
def create_academic_item(
    entity: str,
    payload: AcademicItemCreateRequest,
    admin: Users = Depends(auth_ctrl.require_admin),
    db: Session = Depends(get_db),
):
    return admin_ctrl.create_academic_item(
        db=db,
        admin=admin,
        entity=entity,
        name=payload.name,
        parent_id=payload.parent_id,
        address=payload.address,
        start_year=payload.start_year,
    )


@router.put("/academic/{entity}/{item_id}")
def update_academic_item(
    entity: str,
    item_id: int,
    payload: AcademicItemUpdateRequest,
    admin: Users = Depends(auth_ctrl.require_admin),
    db: Session = Depends(get_db),
):
    return admin_ctrl.update_academic_item(
        db=db,
        admin=admin,
        entity=entity,
        item_id=item_id,
        name=payload.name,
        address=payload.address,
        start_year=payload.start_year,
    )


@router.delete("/academic/{entity}/{item_id}")
def delete_academic_item(
    entity: str,
    item_id: int,
    admin: Users = Depends(auth_ctrl.require_admin),
    db: Session = Depends(get_db),
):
    return admin_ctrl.delete_academic_item(
        db=db, admin=admin, entity=entity, item_id=item_id
    )
