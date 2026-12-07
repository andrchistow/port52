import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", str(Path(__file__).resolve().parent / "posts.sqlite3"))
)
ALLOWED_TAGS = Literal["Python", "Алгоритмы", "Основы", "Веб-разработка", "Учёба ВГУВТ"]

app = FastAPI(
    title="Порт 52 API",
    description="Демо-API форума: получение и создание вопросов.",
    version="0.1.0",
    docs_url="/api/docs",
)

# API роуты — они проверяются первыми
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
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


def initialize_database() -> None:
    with closing(get_connection()) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                tag TEXT NOT NULL,
                code TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.commit()


def serialize_post(row: sqlite3.Row) -> dict:
    created_at = datetime.fromisoformat(row["created_at"])
    display_date = created_at.astimezone().strftime("%d.%m.%Y, %H:%M")

    # Формат совпадает с объектами постов, которые сейчас отображает app.js.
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


initialize_database()


@app.get("/api/health")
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
    # Wispbyte может передать порт через PORT или SERVER_PORT.
    port = int(os.getenv("PORT", os.getenv("SERVER_PORT", "8001")))
    uvicorn.run(app, host="0.0.0.0", port=port)


# Фронтенд отдаётся последним — API роуты выше имеют приоритет.
FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"
if FRONTEND_DIR.is_dir():
    print(f"[Порт 52] Фронтенд найден: {FRONTEND_DIR}")
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
else:
    print(f"[Порт 52] Папка фронтенда не найдена: {FRONTEND_DIR}")
