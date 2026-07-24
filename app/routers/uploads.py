import io
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from PIL import Image
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_admin
from app.models import Admin, Post, PostImage
from app.schemas import PostImageOut

router = APIRouter(tags=["images"])

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@router.post(
    "/posts/{post_id}/images",
    response_model=PostImageOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_image(
    post_id: int,
    file: UploadFile = File(...),
    alt_text: str | None = Form(None),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Post not found")

    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Unsupported image type")

    raw = await file.read()
    if len(raw) > MAX_BYTES:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            f"Image exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit",
        )

    # Verify it's actually a valid image, not just a renamed file with a
    # spoofed content-type (basic protection against malicious uploads).
    try:
        img = Image.open(io.BytesIO(raw))
        img.verify()
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File is not a valid image")

    ext = Path(file.filename or "").suffix.lower() or ".jpg"
    if ext not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        ext = ".jpg"

    post_dir = Path(settings.UPLOAD_DIR) / str(post_id)
    post_dir.mkdir(parents=True, exist_ok=True)

    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = post_dir / stored_name
    dest.write_bytes(raw)

    url_path = f"/media/{post_id}/{stored_name}"
    image = PostImage(
        post_id=post_id, filename=stored_name, url_path=url_path, alt_text=alt_text
    )
    db.add(image)
    db.commit()
    db.refresh(image)
    return image


@router.delete("/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_image(
    image_id: int,
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    image = db.query(PostImage).filter(PostImage.id == image_id).first()
    if image is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Image not found")

    file_path = Path(settings.UPLOAD_DIR) / str(image.post_id) / image.filename
    db.delete(image)
    db.commit()

    file_path.unlink(missing_ok=True)
