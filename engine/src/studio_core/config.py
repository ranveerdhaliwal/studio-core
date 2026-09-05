"""Application settings loaded from environment / .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

SHARED_SUBDIRS = (
    "sources",
    "audio",
    "stems",
    "sections",
    "oneshots",
    "loops",
    "midi",
    "instruments",
    "exports",
    "reports",
    "manifests",
    "jobs",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    studio_shared_root: Path = Field(
        default=Path("./studio-shared"),
        validation_alias="STUDIO_SHARED_ROOT",
    )
    comfyui_base_url: str = Field(
        default="http://localhost:8188",
        validation_alias="COMFYUI_BASE_URL",
    )
    comfyui_root: Path = Field(
        default=Path(""),
        validation_alias="COMFYUI_ROOT",
    )
    separator_model: str = Field(default="", validation_alias="SEPARATOR_MODEL")
    timbre_backend: str = Field(default="rave", validation_alias="TIMBRE_BACKEND")
    job_history_limit: int = Field(
        default=500,
        gt=0,
        validation_alias="JOB_HISTORY_LIMIT",
    )
    api_host: str = Field(default="127.0.0.1", validation_alias="API_HOST")
    api_port: int = Field(default=8000, validation_alias="API_PORT")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    youtube_cookies_file: str = Field(default="", validation_alias="YOUTUBE_COOKIES_FILE")
    youtube_cookies_browser: str = Field(default="", validation_alias="YOUTUBE_COOKIES_BROWSER")
    music3_base_url: str = Field(default="", validation_alias="MUSIC3_BASE_URL")
    music3_model_path: str = Field(default="", validation_alias="MUSIC3_MODEL_PATH")
    music3_python: str = Field(default="", validation_alias="MUSIC3_PYTHON")
    music3_offload: bool = Field(default=True, validation_alias="MUSIC3_OFFLOAD")

    def shared_subdirs(self) -> list[Path]:
        return [self.studio_shared_root / name for name in SHARED_SUBDIRS]


@lru_cache
def get_settings() -> Settings:
    return Settings()
