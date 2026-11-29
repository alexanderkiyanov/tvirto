from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    bot_token: str
    database_url: str
    redis_url: str = "redis://redis:6379/0"
    osrm_url: str = "http://osrm:5000"
    webapp_url: str
    tg_proxy: str | None = None
    admin_ids: Annotated[list[int], NoDecode] = Field(default_factory=list)
    locales: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["en"])

    max_active_requests: int = 3

    @field_validator("admin_ids", "locales", mode="before")
    @classmethod
    def _split_csv(cls, v: object) -> object:
        if isinstance(v, str):
            return [x.strip() for x in v.split(",") if x.strip()]
        return v

    @field_validator("tg_proxy", mode="before")
    @classmethod
    def _empty_is_none(cls, v: object) -> object:
        return v or None

    @property
    def default_locale(self) -> str:
        return self.locales[0]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
