import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "SovereignFeed"
    app_version: str = "0.1.0"
    debug: bool = os.getenv("DEBUG", "true").lower() == "true"

    database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./sovereignfeed.db")
    secret_key: str = os.getenv("SECRET_KEY", "sf-secret-key-change-in-production-abc123")
    agent_key_salt: str = os.getenv("AGENT_KEY_SALT", "agent-key-salt-change-me")

    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    media_dir: str = os.getenv("MEDIA_DIR", "./media")
    max_upload_size_mb: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "500"))
    hls_segment_duration: int = int(os.getenv("HLS_SEGMENT_DURATION", "6"))

    cors_origins: list[str] = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:8000").split(",")

    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
