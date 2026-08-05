from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "DevForge AI"
    ENV: str = "development"

    DATABASE_URL: str = "postgresql://devforge:devforge@postgres:5432/devforge"
    REDIS_URL: str = "redis://redis:6379/0"

    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    LLM_PROVIDER: str = "anthropic"
    LLM_API_KEY: str = ""
    MODEL_NAME: str = "claude-sonnet-4-5"

    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    SANDBOX_TIMEOUT_SECONDS: int = 60
    SANDBOX_MEMORY_LIMIT: str = "256m"
    SANDBOX_CPU_LIMIT: float = 1.0

    class Config:
        env_file = ".env"

    @property
    def db_url_sync(self) -> str:
        return self.DATABASE_URL


@lru_cache
def get_settings() -> Settings:
    return Settings()
