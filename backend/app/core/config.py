# backend/app/core/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # LiveKit
    livekit_url: str = "ws://localhost:7880"
    livekit_api_key: str = "devkey"
    livekit_api_secret: str = "secret"

    # PostgreSQL (Single Source of Truth)
    use_postgres: bool = False
    database_url: str = (
        "postgresql+asyncpg://meetquick:meetquick_dev_password@localhost:5432/meetquick"
    )

    # Redis (Fanout ZSET + Pub/Sub + Streams)
    use_redis: bool = False
    redis_url: str = "redis://localhost:6379/0"

    # JWT Auth
    jwt_secret_key: str = "change-this-super-secret-jwt-key-in-prod"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()