"""M5 Academic Q&A, Answers, Voting, and Accepted Solution Controller."""

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.controllers.notif_ctrl import send_notification
from app.models.academic_model import Subjects
from app.models.doc_qa_model import Answers, Questions, Votes
from app.models.user_model import Users


def _serialize_question(db: Session, q_obj: Questions) -> dict[str, Any]:
    answer_count = (
        db.query(func.count(Answers.answer_id))
        .filter(Answers.question_id == q_obj.question_id)
        .scalar()
        or 0
    )
    return {
        "question_id": q_obj.question_id,
        "user_id": q_obj.user_id,
        "author_name": q_obj.author.full_name if q_obj.author else "Sinh viên",
        "subject_id": q_obj.subject_id,
        "subject_name": q_obj.subject.name if q_obj.subject else "",
        "title": q_obj.title,
        "content": q_obj.content,
        "tags": q_obj.tags,
        "accepted_answer_id": q_obj.accepted_answer_id,
        "answer_count": int(answer_count),
        "created_at": q_obj.created_at.isoformat() if q_obj.created_at else None,
    }


def _serialize_answer(
    db: Session, ans: Answers, current_user_id: int
) -> dict[str, Any]:
    vote_count = (
        db.query(func.count(Votes.vote_id))
        .filter(Votes.answer_id == ans.answer_id)
        .scalar()
        or 0
    )
    has_voted = (
        db.query(Votes.vote_id)
        .filter(Votes.answer_id == ans.answer_id, Votes.user_id == current_user_id)
        .first()
        is not None
    )
    return {
        "answer_id": ans.answer_id,
        "question_id": ans.question_id,
        "user_id": ans.user_id,
        "author_name": ans.author.full_name if ans.author else "Sinh viên",
        "content": ans.content,
        "is_accepted": ans.is_accepted,
        "vote_count": int(vote_count),
        "has_voted": has_voted,
        "created_at": ans.created_at.isoformat() if ans.created_at else None,
    }


def create_question(
    db: Session,
    user: Users,
    subject_id: int,
    title: str,
    content: str,
    tags: str | None = None,
) -> dict[str, Any]:
    clean_title = title.strip()
    clean_content = content.strip()
    if not clean_title or not clean_content:
        raise HTTPException(
            status_code=400, detail="Tiêu đề và nội dung câu hỏi không được để trống"
        )

    subject = db.query(Subjects).filter(Subjects.subject_id == subject_id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Môn học không tồn tại")

    question = Questions(
        user_id=user.user_id,
        subject_id=subject_id,
        title=clean_title,
        content=clean_content,
        tags=tags.strip() if tags else None,
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return _serialize_question(db, question)


def list_questions(
    db: Session,
    q: str | None = None,
    subject_id: int | None = None,
    page: int = 1,
    limit: int = 10,
) -> dict[str, Any]:
    query = db.query(Questions)
    if subject_id is not None:
        query = query.filter(Questions.subject_id == subject_id)
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Questions.title.ilike(pattern),
                Questions.content.ilike(pattern),
                Questions.tags.ilike(pattern),
            )
        )

    total = query.count()
    items = (
        query.order_by(Questions.created_at.desc(), Questions.question_id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "items": [_serialize_question(db, item) for item in items],
        "total": total,
        "page": page,
        "limit": limit,
    }


def get_question_detail(
    db: Session, user: Users, question_id: int
) -> dict[str, Any]:
    """Return question details with answers sorted by accepted first, then vote count."""
    question = db.query(Questions).filter(Questions.question_id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi")

    answers = (
        db.query(Answers)
        .filter(Answers.question_id == question_id)
        .all()
    )
    serialized_answers = [_serialize_answer(db, a, user.user_id) for a in answers]
    serialized_answers.sort(
        key=lambda a: (
            1 if a["is_accepted"] else 0,
            a["vote_count"],
            a["created_at"] or "",
        ),
        reverse=True,
    )

    result = _serialize_question(db, question)
    result["answers"] = serialized_answers
    return result


async def add_answer(
    db: Session, user: Users, question_id: int, content: str
) -> dict[str, Any]:
    clean_content = content.strip()
    if not clean_content:
        raise HTTPException(
            status_code=400, detail="Nội dung câu trả lời không được để trống"
        )

    question = db.query(Questions).filter(Questions.question_id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi")

    answer = Answers(
        question_id=question_id,
        user_id=user.user_id,
        content=clean_content,
        is_accepted=False,
    )
    db.add(answer)
    db.commit()
    db.refresh(answer)

    if question.user_id != user.user_id:
        await send_notification(
            db=db,
            user_id=question.user_id,
            notif_type="ANSWER",
            ref_id=question_id,
            content=f"{user.full_name} đã trả lời câu hỏi của bạn",
        )

    return _serialize_answer(db, answer, user.user_id)


def vote_answer(db: Session, user: Users, answer_id: int) -> dict[str, Any]:
    """Upvote an answer once per user (enforcing UNIQUE(answer_id, user_id))."""
    answer = db.query(Answers).filter(Answers.answer_id == answer_id).first()
    if not answer:
        raise HTTPException(status_code=404, detail="Không tìm thấy câu trả lời")

    existing = (
        db.query(Votes)
        .filter(Votes.answer_id == answer_id, Votes.user_id == user.user_id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=400, detail="Bạn đã bình chọn câu trả lời này rồi"
        )

    vote = Votes(answer_id=answer_id, user_id=user.user_id)
    db.add(vote)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=400, detail="Bạn đã bình chọn câu trả lời này rồi"
        ) from exc

    vote_count = (
        db.query(func.count(Votes.vote_id))
        .filter(Votes.answer_id == answer_id)
        .scalar()
        or 0
    )
    return {"answer_id": answer_id, "vote_count": int(vote_count), "has_voted": True}


async def accept_answer(
    db: Session, user: Users, question_id: int, answer_id: int
) -> dict[str, Any]:
    """Mark an answer as accepted; only the question owner or Admin is permitted."""
    question = db.query(Questions).filter(Questions.question_id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi")

    if question.user_id != user.user_id and user.role != "Admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ người đặt câu hỏi hoặc Quản trị viên mới được chốt đáp án đúng",
        )

    answer = db.query(Answers).filter(Answers.answer_id == answer_id).first()
    if not answer or answer.question_id != question_id:
        raise HTTPException(
            status_code=404, detail="Câu trả lời không tồn tại trong câu hỏi này"
        )

    db.query(Answers).filter(Answers.question_id == question_id).update(
        {"is_accepted": False}, synchronize_session=False
    )
    answer.is_accepted = True
    question.accepted_answer_id = answer_id
    db.commit()
    db.refresh(answer)

    if answer.user_id != user.user_id:
        await send_notification(
            db=db,
            user_id=answer.user_id,
            notif_type="ACCEPT_ANSWER",
            ref_id=question_id,
            content=f"Câu trả lời của bạn trong '{question.title}' đã được chốt là đáp án đúng!",
        )

    return _serialize_answer(db, answer, user.user_id)
