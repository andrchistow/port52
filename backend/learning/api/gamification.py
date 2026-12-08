from fastapi import APIRouter, Depends, HTTPException, Query

from auth.dependencies import get_current_user
from db.connection import get_db
from learning.services import gamification_service

router = APIRouter(prefix="/api/learning", tags=["learning-gamification"])


@router.get("/users/me/gamification")
def gamification(connection=Depends(get_db), user=Depends(get_current_user)) -> dict:
    return gamification_service.summary(connection, user["user_id"])


@router.get("/users/me/skills")
def skills(connection=Depends(get_db), user=Depends(get_current_user)) -> dict:
    items = gamification_service.skills(connection, user["user_id"])
    return {"items": items}


@router.get("/leaderboard")
def leaderboard(
    period: str = Query(default="week", pattern="^(week|all)$"),
    limit: int = Query(default=20, ge=3, le=100),
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    return gamification_service.leaderboard(connection, user["user_id"], period, limit)


@router.get("/users/me/xp-history")
def xp_history(
    limit: int = Query(default=30, ge=1, le=100),
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    return {
        "total": gamification_service.total_xp(connection, user["user_id"]),
        "items": gamification_service.xp_history(connection, user["user_id"], limit),
    }


@router.get("/reviews/due")
def reviews_due(
    limit: int = Query(default=20, ge=1, le=100),
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    items = gamification_service.due_reviews(connection, user["user_id"], limit)
    return {"items": items, "total_due": len(items)}


@router.post("/reviews/{review_id}/complete")
def review_complete(
    review_id: str,
    connection=Depends(get_db),
    user=Depends(get_current_user),
) -> dict:
    result = gamification_service.complete_review(connection, user["user_id"], review_id)
    if result is None:
        raise HTTPException(status_code=404, detail={"code": "REVIEW_NOT_FOUND", "message": "Повторение не найдено"})
    return result
