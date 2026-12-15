from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Lowercase names to match existing routes_tickets.py & LiveKit SDK calls
    livekit_url: str = "ws://localhost:7880"
    livekit_api_key: str = "devkey"
    livekit_api_secret: str = "secret"

    # MongoDB & JWT Auth
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "meetquick"
    use_mongo: bool = False  # Set USE_MONGO=true in .env when MongoDB is running
    jwt_secret_key: str = "change-this-super-secret-jwt-key-in-prod"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440  # 24 hours

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()