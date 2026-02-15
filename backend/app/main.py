"""
Duix Avatar SaaS — FastAPI Application Entry Point
"""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from loguru import logger

from app.core.config import settings
from app.db.session import engine
from app.db.base import Base

# Import all models so they register with Base.metadata (required for create_all and Alembic)
import app.db.models.user  # noqa: F401
import app.db.models.avatar_model  # noqa: F401
import app.db.models.video  # noqa: F401
import app.db.models.voice  # noqa: F401
import app.db.models.worker  # noqa: F401
import app.db.models.compatibility  # noqa: F401

from app.api.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    logger.info("Starting Vision Avatar SaaS backend...")

    # Create tables if they don't exist (dev only; use Alembic in production)
    if settings.DEBUG:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created (DEBUG mode)")

    # ────────────────────────────────────────────────────────
    # Background Task: Worker Recovery
    # ────────────────────────────────────────────────────────
    async def run_recovery_loop():
        """Periodic task to recover stale jobs."""
        from app.db.session import AsyncSessionLocal
        from app.services.job_recovery import JobRecoveryService
        import asyncio

        logger.info("Recovery: Background task started")
        while True:
            try:
                # Use a specific session for background work
                async with AsyncSessionLocal() as db:
                    await JobRecoveryService.recover_stale_jobs(db)
            except Exception as e:
                logger.error(f"Recovery: Loop error: {e}")
            
            # Sleep for 10s (adjust as needed)
            await asyncio.sleep(10)

    import asyncio
    recovery_task = asyncio.create_task(run_recovery_loop())

    yield

    logger.info("Recovery: Stopping background task...")
    recovery_task.cancel()
    try:
        await recovery_task
    except asyncio.CancelledError:
        pass

    logger.info("Shutting down Vision Avatar SaaS backend...")
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Vision Avatar — AI Avatar cloning and video synthesis SaaS platform",
    lifespan=lifespan,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for local storage (only if using local storage)
if settings.STORAGE_TYPE == "local":
    storage_path = Path(settings.STORAGE_LOCAL_PATH)
    storage_path.mkdir(parents=True, exist_ok=True)
    app.mount("/storage", StaticFiles(directory=str(storage_path)), name="storage")
    logger.info(f"Mounted static storage at /storage -> {storage_path}")

# Include API routes
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": settings.APP_VERSION}
