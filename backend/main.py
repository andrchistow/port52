import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from auth.router import router as auth_router
from config import ALLOWED_ORIGINS
from db.migrate import init_db
from learning.router import router as learning_router
from learning.seed import ensure_demo_peers, ensure_demo_user, seed_if_needed, seed_lesson_content


DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", str(Path(__file__).resolve().parent / "posts.sqlite3"))
)
ALLOWED_TAGS = Literal["Python", "Алгоритмы", "Основы", "Веб-разработка", "Учёба ВГУВТ"]

app = FastAPI(
    title="Порт 52 API",
    description="Демо-API форума и учебного раздела Learning.",
    version="0.2.0",
)

ALLOWED_ORIGINS = os.getenv(
    "P52_ALLOWED_ORIGINS",
    "https://andrchistow.github.io,https://port52.freesrv.com",
)
app.add_middleware(
    CORSMiddleware,
allow_origins=[origin.strip() for origin in ALLOWED_ORIGINS.split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-CSRF-Token"],
)


class PostCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    body: str = Field(min_length=1, max_length=5000)
    tag: ALLOWED_TAGS
    code: str | None = Field(default=None, max_length=20000)


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def serialize_post(row: sqlite3.Row) -> dict:
    created_at = datetime.fromisoformat(row["created_at"])
    display_date = created_at.astimezone().strftime("%d.%m.%Y, %H:%M")

    return {
        "id": row["id"],
        "name": "Участник",
        "avatar": "У",
        "tone": "mint",
        "course": "Студент · ВГУВТ",
        "date": display_date,
        "title": row["title"],
        "body": row["body"],
        "tags": [row["tag"]],
        "votes": 0,
        "answers": 0,
        "solved": False,
        "teacher": False,
        "code": row["code"],
    }


init_db()
seed_if_needed()
seed_lesson_content()
ensure_demo_user()
ensure_demo_peers()

app.include_router(auth_router)
app.include_router(learning_router)


@app.get("/")
def index() -> dict[str, str]:
    return {"message": "Порт 52 API работает", "docs": "/docs"}


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/posts")
def list_posts() -> list[dict]:
    with closing(get_connection()) as connection:
        rows = connection.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()
    return [serialize_post(row) for row in rows]


@app.post("/posts", status_code=201)
def create_post(post: PostCreate) -> dict:
    title = post.title.strip()
    body = post.body.strip()
    code = post.code.strip() if post.code else None

    if not title or not body:
        raise HTTPException(status_code=422, detail="Заголовок и описание не должны быть пустыми.")

    created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with closing(get_connection()) as connection:
        cursor = connection.execute(
            "INSERT INTO posts (title, body, tag, code, created_at) VALUES (?, ?, ?, ?, ?)",
            (title, body, post.tag, code or None, created_at),
        )
        connection.commit()
        row = connection.execute("SELECT * FROM posts WHERE id = ?", (cursor.lastrowid,)).fetchone()

    return serialize_post(row)


if __name__ == "__main__":
    port = int(os.getenv("PORT", os.getenv("SERVER_PORT", "8001")))
    uvicorn.run(app, host="0.0.0.0", port=port)