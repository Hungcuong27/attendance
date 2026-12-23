"""Application settings. The only module that reads environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["local", "test", "staging", "production"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    database_url: SecretStr
    admin_api_key: SecretStr = Field(min_length=16)

    workplace_latitude: float = Field(ge=-90, le=90)
    workplace_longitude: float = Field(ge=-180, le=180)
    workplace_radius_m: float = Field(default=150, gt=0)
    max_gps_error_m: float = Field(default=100, gt=0)
    duplicate_minutes: float = Field(default=5, ge=0)

    models_dir: Path = Path("models")
    recognizer_file: str = "adaface_kprpe_b.onnx"
    match_threshold: float = Field(default=0.35, gt=0, lt=1)
    match_threshold_masked: float = Field(default=0.4, gt=0, lt=1)
    liveness_threshold: float = Field(default=0.5, ge=0, le=1)

    learning_mode: Literal["off", "observe"] = "observe"
    learning_min_score: float = Field(default=0.5, gt=0, lt=1)
    learning_min_liveness: float = Field(default=0.9, ge=0, le=1)
    learning_max_similarity: float = Field(default=0.8, gt=0, le=1)
    learning_max_templates: int = Field(default=10, ge=1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
