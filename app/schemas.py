import datetime as dt
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------- Auth ----------

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)


class ChangeUsernameRequest(BaseModel):
    current_password: str
    new_username: str = Field(min_length=3, max_length=64)


class AdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    created_at: dt.datetime


# ---------- Images ----------

class PostImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    url_path: str
    alt_text: Optional[str] = None
    created_at: dt.datetime


# ---------- Posts ----------

class PostCreate(BaseModel):
    title: str = Field(min_length=1)
    content: str = Field(min_length=1)
    published: bool = False


class PostUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    published: Optional[bool] = None
    comments_enabled: Optional[bool] = None


class PostListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    slug: str
    title: str
    published: bool
    comments_enabled: bool
    created_at: dt.datetime
    updated_at: dt.datetime


class PostDetail(PostListItem):
    content: str
    images: list[PostImageOut] = []


# ---------- Comments ----------

class CommentCreate(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    content: str = Field(min_length=1, max_length=3000)


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    post_id: int
    username: str
    content: str
    visible: bool
    created_at: dt.datetime


# ---------- Visitors ----------

class VisitorCountOut(BaseModel):
    total: int
