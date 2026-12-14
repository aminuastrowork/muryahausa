from fastapi import APIRouter

from app.api.v1 import auth, clips, health, inference, leaderboard, prompts, storage, users

api_v1_router = APIRouter(prefix="/v1")
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(prompts.router)
api_v1_router.include_router(clips.router)
api_v1_router.include_router(storage.router)
api_v1_router.include_router(leaderboard.router)
api_v1_router.include_router(inference.router)
