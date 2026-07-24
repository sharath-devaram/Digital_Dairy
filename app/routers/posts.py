import datetime as dt
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_admin, get_optional_admin
from app.models import Admin, Post
from app.schemas import PostCreate, PostDetail, PostListItem, PostUpdate

router = APIRouter(prefix="/posts", tags=["posts"])


def _generate_slug() -> str:
    # Telugu titles don't transliterate cleanly into URL slugs, so we use a
    # short date-prefixed random slug instead of slugifying the title.
    today = dt.date.today().isoformat()
    return f"{today}-{secrets.token_urlsafe(5).lower().replace('_', '').replace('-', '')[:8]}"


@router.get("", response_model=list[PostListItem])
def list_posts(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    admin: Admin | None = Depends(get_optional_admin),
):
    q = db.query(Post).order_by(Post.created_at.desc())
    if admin is None:
        q = q.filter(Post.published.is_(True))
    return q.offset(skip).limit(min(limit, 100)).all()


@router.get("/{slug}", response_model=PostDetail)
def get_post(
    slug: str,
    db: Session = Depends(get_db),
    admin: Admin | None = Depends(get_optional_admin),
):
    post = db.query(Post).filter(Post.slug == slug).first()
    if post is None or (not post.published and admin is None):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    return post


@router.post("", response_model=PostDetail, status_code=status.HTTP_201_CREATED)
def create_post(
    payload: PostCreate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    slug = _generate_slug()
    while db.query(Post).filter(Post.slug == slug).first():
        slug = _generate_slug()

    post = Post(
        slug=slug,
        title=payload.title,
        content=payload.content,
        published=payload.published,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


@router.put("/{post_id}", response_model=PostDetail)
def update_post(
    post_id: int,
    payload: PostUpdate,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(post, field, value)

    db.commit()
    db.refresh(post)
    return post


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")
    db.delete(post)  # cascades to images + comments
    db.commit()
