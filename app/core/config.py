"""Settings read from environment variables or a local .env file."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every setting is listed, with a comment, in .env.example."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./acme.db"
    jwt_secret: str = ""
    jwt_expires_minutes: int = 720
    mail_output_dir: str = "mail_out"
    mail_fail_mode: str = ""
    log_level: str = "INFO"
    seed_password: str = ""


@lru_cache
def get_settings() -> Settings:
    """Return the settings, read once per process."""
    return Settings()
