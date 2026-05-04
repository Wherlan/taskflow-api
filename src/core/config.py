from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "sqlite+aiosqlite:///./taskflow.db"
    secret_key: str = "insecure-dev-key-replace-in-production"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    debug: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
