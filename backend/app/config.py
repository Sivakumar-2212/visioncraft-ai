from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "VisionCraft AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-insecure-secret-change-in-production-32chars"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'visioncraft.db').as_posix()}"

    DEFAULT_AI_PROVIDER: str = "gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_VISION_MODEL: str = "gemini-4-hydrogen"
    GEMINI_CODE_MODEL: str = "gemini-4-hydrogen"
    OPENAI_API_KEY: str = ""
    OPENAI_VISION_MODEL: str = "gpt-4o"
    OPENAI_CODE_MODEL: str = "gpt-4o"

    STORAGE_BACKEND: str = "local"
    LOCAL_STORAGE_DIR: str = str(BASE_DIR / "storage")
    GENERATED_PROJECTS_DIR: str = str(PROJECT_ROOT / "generated_projects")
    MAX_UPLOAD_SIZE_MB: int = 10
    MAX_REFINEMENT_ITERATIONS: int = 3

    PLAYWRIGHT_TIMEOUT_MS: int = 20000
    ALLOW_URL_CAPTURE: bool = True

    @property
    def storage_root(self) -> Path:
        p = Path(self.LOCAL_STORAGE_DIR)
        if not p.is_absolute():
            p = (BASE_DIR / p).resolve()
        return p

    @property
    def generated_root(self) -> Path:
        p = Path(self.GENERATED_PROJECTS_DIR)
        if not p.is_absolute():
            p = (BASE_DIR / p).resolve()
        return p

    def ensure_directories(self) -> None:
        for sub in ("uploads", "captures", "diffs", "preprocessed"):
            (self.storage_root / sub).mkdir(parents=True, exist_ok=True)
        self.generated_root.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
