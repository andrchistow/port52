from fastapi import APIRouter

from learning.api import catalog, competition_admin, competitions, gamification, lessons

router = APIRouter()
router.include_router(catalog.router)
router.include_router(lessons.router)
router.include_router(gamification.router)
router.include_router(competitions.router)
router.include_router(competition_admin.router)
