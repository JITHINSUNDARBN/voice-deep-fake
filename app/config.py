from __future__ import annotations

from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    api_keys: str = Field(default="", alias="API_KEYS")
    rate_limit: str = Field(default="30/minute", alias="RATE_LIMIT")

    max_body_bytes: int = Field(default=2_500_000, alias="MAX_BODY_BYTES")
    max_audio_bytes: int = Field(default=1_500_000, alias="MAX_AUDIO_BYTES")
    max_audio_seconds: int = Field(default=20, alias="MAX_AUDIO_SECONDS")

    log_level: str = Field(default="info", alias="LOG_LEVEL")
    allowed_origins: str = Field(default="", alias="ALLOWED_ORIGINS")

    model_id: str = Field(
        default="MattyB95/AST-ASVspoof2019-Synthetic-Voice-Detection",
        alias="MODEL_ID",
    )

    def parsed_api_keys(self) -> List[str]:
        return [k.strip() for k in self.api_keys.split(",") if k.strip()]

    def parsed_allowed_origins(self) -> List[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


settings = Settings()

