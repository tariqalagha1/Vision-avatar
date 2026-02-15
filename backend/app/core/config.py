"""
Application configuration loaded from environment variables.
"""

from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import field_validator
import json


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Vision Avatar"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me"
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://visionavatar:visionavatar_password@localhost:5432/visionavatar_db"
    DATABASE_URL_SYNC: str = "postgresql+psycopg2://visionavatar:visionavatar_password@localhost:5432/visionavatar_db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # JWT
    JWT_SECRET_KEY: str = "change-me-jwt"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # GPU Services
    F2F_SERVICE_URL: str = "http://localhost:8383/easy"
    TTS_SERVICE_URL: str = "http://localhost:18180"
    MOCK_GPU_SERVICES: bool = True  # Set to True on non-GPU machines

    # Storage
    STORAGE_MODE: str = "local"  # "local" or "s3"
    STORAGE_TYPE: str = "local"  # Alias for compatibility
    STORAGE_LOCAL_PATH: str = "./storage"
    S3_ENDPOINT_URL: str = "http://localhost:9000"
    S3_ACCESS_KEY: str = "minioadmin"
    S3_SECRET_KEY: str = "minioadmin"
    S3_BUCKET_NAME: str = "vision-avatar-storage"
    S3_REGION: str = "us-east-1"

    # Worker Auth
    WORKER_SHARED_SECRET: str = "change-me-worker"
    IDLE_SHUTDOWN_THRESHOLD_SECONDS: int = 900  # 15 minutes
    WORKER_HEARTBEAT_TIMEOUT_SECONDS: int = 60
    MAX_JOB_RETRIES: int = 3
    FF_REMOTE_FIRST: bool = True
    REMOTE_CLAIM_TIMEOUT_SECONDS: int = 30
    REMOTE_POLL_INTERVAL_SECONDS: int = 2

    # ElevenLabs
    ELEVENLABS_API_KEY: Optional[str] = None

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


settings = Settings()
