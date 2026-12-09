from fastapi import APIRouter

from learning.api import catalog, gamification, lessons

router = APIRouter()
router.include_router(catalog.router)
router.include_router(lessons.router)
router.include_router(gamification.router)
