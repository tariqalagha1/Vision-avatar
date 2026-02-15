"""
API v1 router — aggregates all endpoint routers.
"""

from fastapi import APIRouter

from app.api.routes import auth, models, videos, voices, users, ws, workers, worker_jobs

api_router = APIRouter(redirect_slashes=False)

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(models.router, prefix="/models", tags=["Avatar Models"])
api_router.include_router(videos.router, prefix="/videos", tags=["Videos"])
api_router.include_router(voices.router, prefix="/voices", tags=["Voices"])
api_router.include_router(workers.router, prefix="/workers", tags=["GPU Workers"])
api_router.include_router(worker_jobs.router, prefix="/worker-jobs", tags=["Worker Jobs"])
api_router.include_router(ws.router, tags=["WebSocket"])
