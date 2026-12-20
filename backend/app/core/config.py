"""Application settings, read from environment variables or the repo-root .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    PROJECT_NAME: str = "Traffic Analytics"
    API_V1_PREFIX: str = "/api/v1"

    # Database
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "traffic"
    POSTGRES_PASSWORD: str = "traffic"
    POSTGRES_DB: str = "traffic"

    # Auth
    SECRET_KEY: str = "dev-only-secret-change-me-in-your-env-file"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 8
    LOGIN_MAX_FAILURES: int = 5
    LOGIN_LOCK_MINUTES: int = 15

    # First admin (used by app.scripts.create_admin)
    FIRST_ADMIN_EMAIL: str = "admin@example.com"
    FIRST_ADMIN_PASSWORD: str = "changeme123"

    # Frontend dev server allowed to call the API
    FRONTEND_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Files
    VIDEO_DIR: Path = REPO_ROOT / "data" / "videos"
    ALLOWED_VIDEO_EXTENSIONS: tuple[str, ...] = (".mp4", ".avi", ".mkv")
    VIDEO_RETENTION_DAYS: int = 7

    # Time zone used for dashboard grouping (weekday / hour)
    LOCAL_TIMEZONE: str = "Asia/Amman"

    # Computer vision (used by the worker only)
    CV_MODEL: str = "yolo26s.pt"
    CV_DEVICE: str = "0"  # "0" = first GPU, "cpu" = CPU

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
