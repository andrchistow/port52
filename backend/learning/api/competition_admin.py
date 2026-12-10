import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth.dependencies import require_role
from db.connection import get_db
from learning.repositories import competition_repo

router = APIRouter(prefix="/api/learning/admin/competitions", tags=["learning-competitions-admin"])


class CompetitionCreate(BaseModel):
    slug: str = Field(min_length=2, max_length=80, pattern="^[a-z0-9-]+$")
    title: str = Field(min_length=3, max_length=160)
    short_description: str = Field(min_length=3, max_length=300)
    description: str = Field(min_length=3, max_length=5000)
    category: str = Field(pattern="^(ctf|cti|algorithms|hackathon|olympiad|other)$")


class TestCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: str = Field(default="exact", pattern="^(exact|contains|regex|stdout)$")
    input: str = ""
    expected: str | None = None
    pattern: str | None = None
    is_hidden: bool = False
    weight: float = Field(default=1.0, gt=0)
    timeout_ms: int = Field(default=3000, ge=100, le=15000)


class TaskCreate(BaseModel):
    slug: str = Field(min_length=2, max_length=80, pattern="^[a-z0-9-]+$")
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=3, max_length=10000)
    kind: str = Field(default="answer", pattern="^(answer|code|file)$")
    points: int = Field(default=100, gt=0, le=10000)
    payload: dict = Field(default_factory=dict)
    tests: list[TestCreate] = Field(default_factory=list)


def _error(code: str, message: str, status_code: int) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


@router.post("", status_code=201)
def create_competition(
    payload: CompetitionCreate,
    connection=Depends(get_db),
    user=Depends(require_role("teacher", "admin")),
) -> dict:
    if connection.execute("SELECT 1 FROM competitions WHERE slug = ?", (payload.slug,)).fetchone():
        raise _error("COMPETITION_EXISTS", "Соревнование с таким slug уже есть", 409)
    cursor = connection.execute(
        """
        INSERT INTO competitions(slug, title, short_description, description, category, status, created_by)
        VALUES(?, ?, ?, ?, ?, 'draft', ?)
        """,
        (payload.slug, payload.title, payload.short_description, payload.description, payload.category, user["user_id"]),
    )
    connection.commit()
    return {"id": cursor.lastrowid, "slug": payload.slug, "status": "draft"}


@router.post("/{slug}/tasks", status_code=201)
def create_task(
    slug: str,
    payload: TaskCreate,
    connection=Depends(get_db),
    user=Depends(require_role("teacher", "admin")),
) -> dict:
    competition = connection.execute("SELECT * FROM competitions WHERE slug = ?", (slug,)).fetchone()
    if competition is None:
        raise _error("COMPETITION_NOT_FOUND", "Соревнование не найдено", 404)
    cursor = connection.execute(
        """
        INSERT INTO competition_tasks(
            competition_id, slug, title, description, kind, points, payload_json, sort_order
        ) VALUES(?, ?, ?, ?, ?, ?, ?, (SELECT COALESCE(MAX(sort_order), 0) + 10 FROM competition_tasks WHERE competition_id = ?))
        """,
        (
            competition["id"],
            payload.slug,
            payload.title,
            payload.description,
            payload.kind,
            payload.points,
            json.dumps(payload.payload, ensure_ascii=False),
            competition["id"],
        ),
    )
    task_id = cursor.lastrowid
    for index, test in enumerate(payload.tests, start=1):
        connection.execute(
            """
            INSERT INTO competition_tests(
                task_id, name, kind, input, expected, pattern, is_hidden, weight, timeout_ms, sort_order
            ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_id,
                test.name,
                test.kind,
                test.input,
                test.expected,
                test.pattern,
                1 if test.is_hidden else 0,
                test.weight,
                test.timeout_ms,
                index,
            ),
        )
    connection.commit()
    return {"id": task_id, "slug": payload.slug, "tests": len(payload.tests)}


@router.post("/{slug}/publish")
def publish_competition(
    slug: str,
    connection=Depends(get_db),
    user=Depends(require_role("teacher", "admin")),
) -> dict:
    competition = connection.execute("SELECT * FROM competitions WHERE slug = ?", (slug,)).fetchone()
    if competition is None:
        raise _error("COMPETITION_NOT_FOUND", "Соревнование не найдено", 404)
    connection.execute("UPDATE competitions SET status = 'published' WHERE id = ?", (competition["id"],))
    connection.commit()
    return {"slug": slug, "status": "published"}
