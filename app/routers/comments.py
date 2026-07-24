from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import client_ip, get_current_admin, get_optional_admin
from app.models import Admin, Comment, Post
from app.security import hash_ip
from app.schemas import CommentCreate, CommentOut

router = APIRouter(tags=["comments"])


@router.get("/posts/{post_id}/comments", response_model=list[CommentOut])
def list_comments(
    post_id: int,
    db: Session = Depends(get_db),
    admin: Admin | None = Depends(get_optional_admin),
):
    q = db.query(Comment).filter(Comment.post_id == post_id).order_by(Comment.created_at.asc())
    if admin is None:
        q = q.filter(Comment.visible.is_(True))
    return q.all()


@router.post(
    "/posts/{post_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    post_id: int,
    payload: CommentCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    if not post.comments_enabled:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Comments are disabled on this post")

    comment = Comment(
        post_id=post_id,
        username=payload.username,
        content=payload.content,
        ip_hash=hash_ip(client_ip(request)),
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.patch("/comments/{comment_id}/visibility", response_model=CommentOut)
def set_comment_visibility(
    comment_id: int,
    visible: bool,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if comment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Comment not found")
    comment.visible = visible
    db.commit()
    db.refresh(comment)
    return comment


@router.delete("/comments/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if comment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Comment not found")
    db.delete(comment)
    db.commit()


@router.patch("/posts/{post_id}/comments-enabled", status_code=status.HTTP_204_NO_CONTENT)
def toggle_comments_enabled(
    post_id: int,
    enabled: bool,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    post.comments_enabled = enabled
    db.commit()
