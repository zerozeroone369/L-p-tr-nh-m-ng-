"""M5 Academic Q&A API Routes."""

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.controllers import auth_ctrl, qa_ctrl
from app.database import get_db
from app.models.user_model import Users

router = APIRouter(tags=["M5 - Academic Q&A"])


class CreateQuestionRequest(BaseModel):
    subject_id: int
    title: str
    content: str
    tags: str | None = None


class CreateAnswerRequest(BaseModel):
    content: str


@router.post("/questions", status_code=status.HTTP_201_CREATED)
def create_question(
    payload: CreateQuestionRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return qa_ctrl.create_question(
        db=db,
        user=current_user,
        subject_id=payload.subject_id,
        title=payload.title,
        content=payload.content,
        tags=payload.tags,
    )


@router.get("/questions")
def list_questions(
    q: str | None = Query(None),
    subject_id: int | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return qa_ctrl.list_questions(
        db=db, q=q, subject_id=subject_id, page=page, limit=limit
    )


@router.get("/questions/{question_id}")
def get_question_detail(
    question_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return qa_ctrl.get_question_detail(db=db, user=current_user, question_id=question_id)


@router.post("/questions/{question_id}/answers", status_code=status.HTTP_201_CREATED)
async def add_answer(
    question_id: int,
    payload: CreateAnswerRequest,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return await qa_ctrl.add_answer(
        db=db, user=current_user, question_id=question_id, content=payload.content
    )


@router.post("/answers/{answer_id}/vote")
def vote_answer(
    answer_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return qa_ctrl.vote_answer(db=db, user=current_user, answer_id=answer_id)


@router.put("/questions/{question_id}/accept/{answer_id}")
async def accept_answer(
    question_id: int,
    answer_id: int,
    current_user: Users = Depends(auth_ctrl.get_current_user),
    db: Session = Depends(get_db),
):
    return await qa_ctrl.accept_answer(
        db=db, user=current_user, question_id=question_id, answer_id=answer_id
    )
