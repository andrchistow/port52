from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth.dependencies import get_current_user
from db.connection import get_db
from learning.services import lesson_service
from learning.services.lesson_service import LessonError

router = APIRouter(prefix="/api/learning", tags=["learning-lessons"])


class SessionIn(BaseModel):
    session_id: str = Field(min_length=3, max_length=80)


class AttemptIn(BaseModel):
    session_id: str = Field(min_length=3, max_length=80)
    answer: dict
    client: dict | None = None


class HintIn(BaseModel):
    level: int = Field(default=1, ge=1, le=4)


def _error(exc: LessonError) -> HTTPException:
    return HTTPException(
        status_code=exc.status_code,
        detail={"code": exc.code, "message": exc.message, "details": exc.details},
    )


@router.get("/lessons/{key}")
def get_lesson(
    key: str,
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    try:
        return lesson_service.get_lesson(connection, user["user_id"], key)
    except LessonError as exc:
        raise _error(exc) from exc


@router.post("/lessons/{key}/start")
def start_lesson(
    key: str,
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    try:
        return lesson_service.start_lesson(connection, user["user_id"], key)
    except LessonError as exc:
        raise _error(exc) from exc


@router.post("/lessons/{key}/complete")
def complete_lesson(
    key: str,
    payload: SessionIn,
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    try:
        return lesson_service.complete(connection, user["user_id"], key, payload.session_id)
    except LessonError as exc:
        raise _error(exc) from exc


@router.post("/exercises/{key}/attempt")
def attempt_exercise(
    key: str,
    payload: AttemptIn,
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    try:
        return lesson_service.attempt(
            connection,
            user_id=user["user_id"],
            exercise_key=key,
            session_id=payload.session_id,
            answer=payload.answer,
            client=payload.client,
        )
    except LessonError as exc:
        raise _error(exc) from exc


@router.post("/exercises/{key}/hint")
def exercise_hint(
    key: str,
    payload: HintIn,
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    try:
        return lesson_service.hint(connection, user["user_id"], key, payload.level)
    except LessonError as exc:
        raise _error(exc) from exc
