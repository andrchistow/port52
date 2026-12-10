from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from auth.dependencies import get_current_user, get_optional_user
from db.connection import get_db
from learning.services import competition_service
from learning.services.competition_service import CompetitionError

router = APIRouter(prefix="/api/learning/competitions", tags=["learning-competitions"])


class SubmissionIn(BaseModel):
    kind: str = Field(pattern="^(answer|code)$")
    answer: str | None = None
    code: str | None = None


def _error(exc: CompetitionError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail={"code": exc.code, "message": exc.message})


@router.get("")
def list_competitions(connection=Depends(get_db), user=Depends(get_optional_user)) -> dict:
    return {
        "items": competition_service.list_competitions(connection, user["user_id"] if user else None),
        "categories": competition_service.CATEGORY_LABELS,
    }


@router.get("/{slug}")
def get_competition(slug: str, connection=Depends(get_db), user=Depends(get_optional_user)) -> dict:
    try:
        return competition_service.competition_detail(connection, slug, user["user_id"] if user else None)
    except CompetitionError as exc:
        raise _error(exc) from exc


@router.get("/{slug}/scoreboard")
def get_scoreboard(slug: str, connection=Depends(get_db)) -> dict:
    try:
        competition = competition_service._competition_or_404(connection, slug)
        rows = competition_service.competition_repo.scoreboard(connection, competition["id"], 50)
    except CompetitionError as exc:
        raise _error(exc) from exc
    return {
        "items": [
            {"rank": index, "name": row["name"], "points": row["points"], "solved": row["solved"]}
            for index, row in enumerate(rows, start=1)
        ]
    }


@router.get("/tasks/{slug}")
def get_task(slug: str, connection=Depends(get_db), user=Depends(get_optional_user)) -> dict:
    try:
        return competition_service.task_detail(connection, slug, user["user_id"] if user else None)
    except CompetitionError as exc:
        raise _error(exc) from exc


@router.post("/tasks/{slug}/submit")
def submit_task(
    slug: str,
    payload: SubmissionIn,
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    try:
        if payload.kind == "answer":
            if not payload.answer:
                raise CompetitionError("EMPTY_ANSWER", "Введи ответ", 422)
            return competition_service.submit_answer(
                connection, user_id=user["user_id"], task_slug=slug, answer=payload.answer
            )
        if not payload.code:
            raise CompetitionError("EMPTY_CODE", "Введи код", 422)
        return competition_service.submit_code(
            connection, user_id=user["user_id"], task_slug=slug, code=payload.code
        )
    except CompetitionError as exc:
        raise _error(exc) from exc


@router.post("/tasks/{slug}/submit-file")
async def submit_file(
    slug: str,
    file: UploadFile = File(...),
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    try:
        content = await file.read()
        return competition_service.save_file_submission(
            connection,
            user_id=user["user_id"],
            task_slug=slug,
            filename=file.filename or "solution.bin",
            content=content,
        )
    except CompetitionError as exc:
        raise _error(exc) from exc
