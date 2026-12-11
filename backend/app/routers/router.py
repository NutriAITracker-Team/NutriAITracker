from fastapi import APIRouter

from app.routers import auth, daily, goals, meals, profile, recommendations, snack, stats, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(goals.router)
api_router.include_router(profile.router)
api_router.include_router(daily.router)
api_router.include_router(meals.router)
api_router.include_router(recommendations.router)
api_router.include_router(snack.router)
api_router.include_router(stats.router)
