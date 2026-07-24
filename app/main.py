from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, engine
from app.routers import auth, comments, posts, uploads, visitors

# Create tables if they don't exist yet. For a project this size, plain
# create_all is fine; move to Alembic migrations if the schema grows.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Digital Diary API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serves uploaded images at /media/<post_id>/<filename>
app.mount("/media", StaticFiles(directory=settings.UPLOAD_DIR), name="media")

app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(uploads.router)
app.include_router(comments.router)
app.include_router(visitors.router)


@app.get("/health")
def health():
    return {"status": "ok"}
