"""M3 Community Posts, Comments, Reactions, and Content Reports Controller."""

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.controllers.academic_helper import (
    get_user_community_scopes,
    resolve_user_hierarchy,
)
from app.controllers.notif_ctrl import send_notification
from app.models.post_model import Comments, Posts, Reactions, Reports
from app.models.user_model import Users

VALID_SCOPES = ("School", "Faculty", "Major", "Course", "Class")

SCOPE_LABELS_VN = {
    "School": "Trường",
    "Faculty": "Khoa",
    "Major": "Ngành",
    "Course": "Khóa",
    "Class": "Lớp",
}


def _scope_name_map(hierarchy: dict[str, Any]) -> dict[tuple[str, int], str]:
    mapping: dict[tuple[str, int], str] = {}
    for key in VALID_SCOPES:
        item = hierarchy.get(key.lower())
        if item:
            id_field = f"{key.lower()}_id"
            mapping[(key, item[id_field])] = f"{SCOPE_LABELS_VN[key]}: {item['name']}"
    return mapping


def _ensure_scope_access(db: Session, user: Users, scope_type: str, scope_id: int) -> dict[str, Any]:
    if scope_type not in VALID_SCOPES:
        raise HTTPException(status_code=400, detail="Phạm vi cộng đồng không hợp lệ")
    hierarchy = resolve_user_hierarchy(db, user)
    scopes = hierarchy["scopes"]
    if scopes.get(scope_type) != scope_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không thuộc cộng đồng này để truy cập hoặc đăng bài",
        )
    return hierarchy


def _serialize_post(
    db: Session,
    post: Posts,
    current_user_id: int,
    scope_names: dict[tuple[str, int], str] | None = None,
) -> dict[str, Any]:
    author_name = post.author.full_name if post.author else "Người dùng"
    author_code = post.author.student_code if post.author else ""

    reaction_count = (
        db.query(func.count(Reactions.reaction_id))
        .filter(Reactions.post_id == post.post_id)
        .scalar()
        or 0
    )
    comment_count = (
        db.query(func.count(Comments.comment_id))
        .filter(Comments.post_id == post.post_id)
        .scalar()
        or 0
    )
    is_liked = (
        db.query(Reactions.reaction_id)
        .filter(
            Reactions.post_id == post.post_id,
            Reactions.user_id == current_user_id,
        )
        .first()
        is not None
    )

    label = (
        scope_names.get((post.scope_type, post.scope_id))
        if scope_names
        else None
    ) or f"{SCOPE_LABELS_VN.get(post.scope_type, post.scope_type)} #{post.scope_id}"

    return {
        "post_id": post.post_id,
        "user_id": post.user_id,
        "author_name": author_name,
        "author_code": author_code,
        "scope_type": post.scope_type,
        "scope_id": post.scope_id,
        "scope_label": label,
        "content": post.content,
        "image_url": post.image_url,
        "category": post.category,
        "status": post.status,
        "reaction_count": reaction_count,
        "comment_count": comment_count,
        "is_liked": is_liked,
        "created_at": post.created_at.isoformat() if post.created_at else None,
        "updated_at": post.updated_at.isoformat() if post.updated_at else None,
    }


def create_post(
    db: Session,
    user: Users,
    scope_type: str,
    scope_id: int,
    content: str,
    category: str | None = None,
    image_url: str | None = None,
) -> dict[str, Any]:
    """Create a post only inside one of the user's 5 valid academic scopes."""
    clean_content = content.strip()
    if not clean_content:
        raise HTTPException(status_code=400, detail="Nội dung bài viết không được để trống")

    hierarchy = _ensure_scope_access(db, user, scope_type, scope_id)

    post = Posts(
        user_id=user.user_id,
        scope_type=scope_type,
        scope_id=scope_id,
        content=clean_content,
        category=category.strip() if category else "Thảo luận",
        image_url=image_url.strip() if image_url else None,
        status="Visible",
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return _serialize_post(db, post, user.user_id, _scope_name_map(hierarchy))


def list_posts(
    db: Session,
    user: Users,
    scope_type: str | None = None,
    scope_id: int | None = None,
    category: str | None = None,
    page: int = 1,
    limit: int = 10,
) -> dict[str, Any]:
    """List visible posts scoped strictly to the user's academic communities."""
    hierarchy = resolve_user_hierarchy(db, user)
    scopes = hierarchy["scopes"]
    if not scopes:
        return {"items": [], "total": 0, "page": page, "limit": limit}

    query = db.query(Posts).filter(Posts.status == "Visible")

    if scope_type is not None:
        if scope_type not in VALID_SCOPES:
            raise HTTPException(status_code=400, detail="scope_type không hợp lệ")
        target_id = scope_id if scope_id is not None else scopes.get(scope_type)
        if target_id is None or scopes.get(scope_type) != target_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bạn không có quyền xem bài viết của cộng đồng khác",
            )
        query = query.filter(Posts.scope_type == scope_type, Posts.scope_id == target_id)
    elif scope_id is not None:
        raise HTTPException(
            status_code=400, detail="Vui lòng truyền kèm scope_type khi lọc theo scope_id"
        )
    else:
        scope_filters = [
            and_(Posts.scope_type == stype, Posts.scope_id == sid)
            for stype, sid in scopes.items()
        ]
        query = query.filter(or_(*scope_filters))

    if category and category.strip() and category.strip() != "Tất cả":
        query = query.filter(Posts.category == category.strip())

    total = query.count()
    posts = (
        query.order_by(Posts.created_at.desc(), Posts.post_id.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    names_map = _scope_name_map(hierarchy)
    return {
        "items": [_serialize_post(db, p, user.user_id, names_map) for p in posts],
        "total": total,
        "page": page,
        "limit": limit,
    }


def _get_visible_post_with_scope_check(db: Session, user: Users, post_id: int) -> Posts:
    post = db.query(Posts).filter(Posts.post_id == post_id).first()
    if not post or post.status != "Visible":
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết")
    scopes = get_user_community_scopes(db, user)
    if user.role != "Admin" and scopes.get(post.scope_type) != post.scope_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền truy cập bài viết ngoài cộng đồng của mình",
        )
    return post


def update_post(
    db: Session,
    user: Users,
    post_id: int,
    content: str | None = None,
    category: str | None = None,
) -> dict[str, Any]:
    """Allow only the original author to update a post."""
    post = db.query(Posts).filter(Posts.post_id == post_id).first()
    if not post or post.status != "Visible":
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết")
    if post.user_id != user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền sửa bài viết của người khác",
        )

    if content is not None:
        clean_content = content.strip()
        if not clean_content:
            raise HTTPException(
                status_code=400, detail="Nội dung bài viết không được để trống"
            )
        post.content = clean_content
    if category is not None:
        post.category = category.strip() or post.category

    db.commit()
    db.refresh(post)
    hierarchy = resolve_user_hierarchy(db, user)
    return _serialize_post(db, post, user.user_id, _scope_name_map(hierarchy))


def delete_post(db: Session, user: Users, post_id: int) -> dict[str, str]:
    """Allow only the original author to delete a post."""
    post = db.query(Posts).filter(Posts.post_id == post_id).first()
    if not post or post.status == "Deleted":
        raise HTTPException(status_code=404, detail="Không tìm thấy bài viết")
    if post.user_id != user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền xóa bài viết của người khác",
        )

    db.delete(post)
    db.commit()
    return {"message": "Đã xóa bài viết"}


async def add_comment(
    db: Session, user: Users, post_id: int, content: str
) -> dict[str, Any]:
    """Add a comment after validating scope access and notify post owner realtime."""
    clean_content = content.strip()
    if not clean_content:
        raise HTTPException(status_code=400, detail="Nội dung bình luận không được để trống")

    post = _get_visible_post_with_scope_check(db, user, post_id)
    comment = Comments(post_id=post_id, user_id=user.user_id, content=clean_content)
    db.add(comment)
    db.commit()
    db.refresh(comment)

    if post.user_id != user.user_id:
        await send_notification(
            db=db,
            user_id=post.user_id,
            notif_type="COMMENT",
            ref_id=post_id,
            content=f"{user.full_name} đã bình luận bài viết của bạn",
        )

    return {
        "comment_id": comment.comment_id,
        "post_id": comment.post_id,
        "user_id": comment.user_id,
        "author_name": user.full_name,
        "content": comment.content,
        "created_at": comment.created_at.isoformat() if comment.created_at else None,
    }


def list_comments(db: Session, user: Users, post_id: int) -> list[dict[str, Any]]:
    """List comments of a visible scoped post."""
    _get_visible_post_with_scope_check(db, user, post_id)
    rows = (
        db.query(Comments)
        .filter(Comments.post_id == post_id)
        .order_by(Comments.created_at.asc(), Comments.comment_id.asc())
        .all()
    )
    return [
        {
            "comment_id": c.comment_id,
            "post_id": c.post_id,
            "user_id": c.user_id,
            "author_name": c.author.full_name if c.author else "Người dùng",
            "content": c.content,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in rows
    ]


async def react_post(
    db: Session,
    user: Users,
    post_id: int,
    reaction_type: str = "Like",
    toggle: bool = False,
) -> dict[str, Any]:
    """Create a post reaction enforcing UNIQUE(post_id, user_id), with optional toggle."""
    post = _get_visible_post_with_scope_check(db, user, post_id)

    existing = (
        db.query(Reactions)
        .filter(Reactions.post_id == post_id, Reactions.user_id == user.user_id)
        .first()
    )
    if existing:
        if toggle:
            db.delete(existing)
            db.commit()
            count = (
                db.query(func.count(Reactions.reaction_id))
                .filter(Reactions.post_id == post_id)
                .scalar()
                or 0
            )
            return {"liked": False, "reaction_count": count}
        raise HTTPException(status_code=400, detail="Bạn đã thích bài viết này rồi")

    reaction = Reactions(
        post_id=post_id,
        user_id=user.user_id,
        type=reaction_type or "Like",
    )
    db.add(reaction)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=400, detail="Bạn đã thích bài viết này rồi"
        ) from exc

    if post.user_id != user.user_id:
        await send_notification(
            db=db,
            user_id=post.user_id,
            notif_type="REACTION",
            ref_id=post_id,
            content=f"{user.full_name} đã thích bài viết của bạn",
        )

    count = (
        db.query(func.count(Reactions.reaction_id))
        .filter(Reactions.post_id == post_id)
        .scalar()
        or 0
    )
    return {"liked": True, "reaction_count": count}


def unreact_post(db: Session, user: Users, post_id: int) -> dict[str, Any]:
    """Remove the user's reaction from a post."""
    _get_visible_post_with_scope_check(db, user, post_id)
    existing = (
        db.query(Reactions)
        .filter(Reactions.post_id == post_id, Reactions.user_id == user.user_id)
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
    count = (
        db.query(func.count(Reactions.reaction_id))
        .filter(Reactions.post_id == post_id)
        .scalar()
        or 0
    )
    return {"liked": False, "reaction_count": count}


def report_post(
    db: Session,
    user: Users,
    post_id: int,
    reason: str,
    description: str | None = None,
) -> dict[str, Any]:
    """Create a pending violation report against a post."""
    clean_reason = reason.strip()
    if not clean_reason:
        raise HTTPException(status_code=400, detail="Vui lòng nhập lý do báo cáo")

    _get_visible_post_with_scope_check(db, user, post_id)
    report = Reports(
        reporter_id=user.user_id,
        target_type="Post",
        target_id=post_id,
        reason=clean_reason,
        description=description.strip() if description else None,
        status="Pending",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return {
        "report_id": report.report_id,
        "target_type": report.target_type,
        "target_id": report.target_id,
        "status": report.status,
        "message": "Đã gửi báo cáo vi phạm tới Quản trị viên",
    }
