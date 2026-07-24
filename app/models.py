import datetime as dt

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow():
    return dt.datetime.now(dt.timezone.utc)


class Admin(Base):
    """Single-row table. There is exactly one admin (you)."""

    __tablename__ = "admins"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True)
    slug = Column(String(64), unique=True, nullable=False, index=True)
    title = Column(Text, nullable=False)        # Telugu/Unicode safe (TEXT, UTF-8)
    content = Column(Text, nullable=False)       # markdown/plain text, Telugu-safe
    published = Column(Boolean, default=False, nullable=False)
    comments_enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    images = relationship(
        "PostImage", back_populates="post", cascade="all, delete-orphan"
    )
    comments = relationship(
        "Comment", back_populates="post", cascade="all, delete-orphan"
    )


class PostImage(Base):
    __tablename__ = "post_images"

    id = Column(Integer, primary_key=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    filename = Column(String(255), nullable=False)   # stored filename on disk
    url_path = Column(String(255), nullable=False)    # public /media path
    alt_text = Column(Text, nullable=True)             # Telugu-safe caption/alt
    created_at = Column(DateTime(timezone=True), default=utcnow)

    post = relationship("Post", back_populates="images")


class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    username = Column(String(80), nullable=False)   # display name, Telugu-safe
    content = Column(Text, nullable=False)            # Telugu-safe
    visible = Column(Boolean, default=True, nullable=False)
    ip_hash = Column(String(64), nullable=True)        # for basic spam/rate control
    created_at = Column(DateTime(timezone=True), default=utcnow)

    post = relationship("Post", back_populates="comments")


class VisitorLog(Base):
    """
    One row per (day, ip_hash, post_id) so refreshing a page doesn't
    inflate the count. post_id is NULL for a site-wide (homepage) visit.
    """

    __tablename__ = "visitor_logs"
    __table_args__ = (UniqueConstraint("day", "ip_hash", "post_id", name="uq_visit_day_ip_post"),)

    id = Column(Integer, primary_key=True)
    day = Column(String(10), nullable=False)  # 'YYYY-MM-DD', simple + index-friendly
    ip_hash = Column(String(64), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
