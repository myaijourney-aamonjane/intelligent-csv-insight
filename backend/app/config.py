from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openrouter_api_key: str = ""
    openrouter_model: str = "google/gemini-2.5-flash"
    sqlite_db: str = "csv_insight.db"
    lang: str = "pt"
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 200
    cors_origins: str = "http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    @property
    def database_url(self) -> str:
        return f"sqlite+aiosqlite:///{self.sqlite_db}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
