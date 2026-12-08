from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Business Copilot"
    DEBUG: bool = True
    DATABASE_URL: str = f"sqlite:///{(Path(__file__).resolve().parents[2] / 'business_copilot.db').as_posix()}"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
