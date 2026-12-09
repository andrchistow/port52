import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query

from auth.dependencies import get_current_user, get_optional_user
from db.connection import get_db
from learning.repositories import content_repo
from learning.services import course_service, map_service, progress_service

router = APIRouter(prefix="/api/learning", tags=["learning"])


def _error(code: str, message: str, status_code: int) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message})


def _course_or_404(connection: sqlite3.Connection, slug: str):
    course = content_repo.get_course(connection, slug)
    if course is None:
        raise _error("COURSE_NOT_FOUND", "Курс не найден", 404)
    return course


def _progress_percent(connection, user, course) -> float:
    if user is None:
        return 0.0
    enrollment = content_repo.get_enrollment(connection, user["user_id"], course["id"])
    if enrollment is None:
        return 0.0
    return progress_service.course_progress(connection, user["user_id"], course)["percent"]


@router.get("/capabilities")
def capabilities(connection=Depends(get_db)) -> dict:
    import config

    connection.execute("SELECT 1").fetchone()
    return {
        "learning": True,
        "auth_mode": config.AUTH_MODE,
        "pyodide_version": "0.27.7",
        "runner_enabled": False,
        "project_autotests": "client",
    }


@router.get("/health")
def health(connection=Depends(get_db)) -> dict:
    connection.execute("SELECT 1").fetchone()
    return {"status": "ok", "database": "ok"}


@router.get("/tracks")
def list_tracks(connection=Depends(get_db)) -> dict:
    rows = content_repo.list_tracks(connection)
    return {"items": [course_service.track_out(row) for row in rows]}


@router.get("/tracks/{slug}")
def get_track(slug: str, connection=Depends(get_db)) -> dict:
    track = content_repo.get_track(connection, slug)
    if track is None:
        raise _error("TRACK_NOT_FOUND", "Направление не найдено", 404)
    courses, _ = content_repo.list_courses(connection, track=slug, limit=100)
    return {
        "track": course_service.track_out(
            {**dict(track), "courses_count": len(courses)}
        ),
        "courses": [
            {
                "slug": course["slug"],
                "title": course["title"],
                "short_description": course["short_description"],
                "level": course["level"],
            }
            for course in courses
        ],
    }


@router.get("/courses")
def list_courses(
    track: str | None = None,
    level: str | None = None,
    q: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = None,
    connection=Depends(get_db),
    user=Depends(get_optional_user),
) -> dict:
    try:
        offset = max(0, int(cursor or 0))
    except ValueError as exc:
        raise _error("INVALID_CURSOR", "Некорректный cursor", 422) from exc

    rows, has_more = content_repo.list_courses(
        connection, track=track, level=level, query=q, limit=limit, offset=offset
    )
    enrollments = (
        content_repo.list_enrollments(connection, user["user_id"]) if user is not None else {}
    )
    items = []
    for row in rows:
        enrollment = enrollments.get(row["id"])
        percent = (
            progress_service.course_progress(connection, user["user_id"], row)["percent"]
            if enrollment is not None
            else 0.0
        )
        items.append(course_service.course_card(connection, row, enrollment, percent))
    return {
        "items": items,
        "next_cursor": str(offset + limit) if has_more else None,
    }


@router.get("/courses/{slug}")
def get_course(
    slug: str,
    connection=Depends(get_db),
    user=Depends(get_optional_user),
) -> dict:
    course = _course_or_404(connection, slug)
    enrollment = (
        content_repo.get_enrollment(connection, user["user_id"], course["id"])
        if user is not None
        else None
    )
    percent = _progress_percent(connection, user, course)
    return course_service.course_detail(connection, course, enrollment, percent)


@router.get("/courses/{slug}/map")
def get_map(
    slug: str,
    connection=Depends(get_db),
    user=Depends(get_optional_user),
) -> dict:
    course = _course_or_404(connection, slug)
    enrollment = (
        content_repo.get_enrollment(connection, user["user_id"], course["id"])
        if user is not None
        else None
    )
    return map_service.build_map(connection, course, user, enrollment is not None)


@router.post("/courses/{slug}/enroll", status_code=200)
def enroll(
    slug: str,
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    course = _course_or_404(connection, slug)
    if course["current_version_id"] is None:
        raise _error("COURSE_NOT_PUBLISHED", "У курса нет опубликованной версии", 409)

    existing = content_repo.get_enrollment(connection, user["user_id"], course["id"])
    if existing is None:
        try:
            existing = content_repo.enroll(
                connection,
                user_id=user["user_id"],
                course_id=course["id"],
                version_id=course["current_version_id"],
            )
        except sqlite3.IntegrityError:
            connection.rollback()
            existing = content_repo.get_enrollment(connection, user["user_id"], course["id"])
            if existing is None:
                raise

    version = connection.execute(
        "SELECT version_no FROM course_versions WHERE id = ?",
        (existing["course_version_id"],),
    ).fetchone()
    first = course_service.first_lesson(connection, course["current_version_id"])
    if first is None:
        raise _error("COURSE_EMPTY", "В курсе пока нет уроков", 409)
    progress = progress_service.course_progress(connection, user["user_id"], course)
    return {
        "course_slug": course["slug"],
        "status": existing["status"],
        "course_version": version["version_no"] if version else 1,
        "enrolled_at": existing["started_at"],
        "first_lesson": first,
        "progress": {
            "completed": progress["completed"],
            "total": progress["total"],
            "percent": progress["percent"],
        },
    }


@router.get("/courses/{slug}/progress")
def get_progress(
    slug: str,
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    course = _course_or_404(connection, slug)
    enrollment = content_repo.get_enrollment(connection, user["user_id"], course["id"])
    if enrollment is None:
        raise _error("NOT_ENROLLED", "Сначала запишитесь на курс", 403)
    return progress_service.course_progress(connection, user["user_id"], course)
