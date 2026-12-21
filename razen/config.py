"""Validated application settings."""

import os
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str = Field(min_length=1)
    mongodb_uri: str = Field(default="mongodb://localhost:27017", min_length=1)
    mongodb_database: str = "razen"
    log_level: str = "INFO"
    default_locale: str = "fa"
    admin_ids: str = ""
    log_channel_id: str = ""
    owner_id: int = 8766176697
    app_version: str = Field(default_factory=lambda: os.getenv("RAILWAY_GIT_COMMIT_SHA", "1.0.0"))

    @property
    def log_channel_id_value(self) -> int | None:
        try:
            return int(self.log_channel_id.strip()) if self.log_channel_id.strip() else None
        except ValueError:
            return None

    @property
    def admin_id_set(self) -> set[int]:
        result: set[int] = set()
        for value in self.admin_ids.split(","):
            try:
                if value.strip():
                    result.add(int(value.strip()))
            except ValueError:
                continue
        result.add(self.owner_id)
        return result


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
