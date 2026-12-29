import os
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Settings(BaseModel):
    """Application settings loaded from environment variables."""

    model_config = ConfigDict(validate_default=True)

    app_name: str = Field(
        default_factory=lambda: os.getenv(
            "APP_NAME", "Insure Digitizer - Policy JSON Validator API"
        )
    )
    app_version: str = Field(default_factory=lambda: os.getenv("APP_VERSION", "0.1.0"))
    app_env: Literal["dev", "prod"] = Field(
        default_factory=lambda: os.getenv("APP_ENV", "dev").strip().lower()
    )
    expiry_warning_days: int = Field(
        default_factory=lambda: os.getenv("EXPIRY_WARNING_DAYS", "30"),
        ge=0,
    )


settings = Settings()
