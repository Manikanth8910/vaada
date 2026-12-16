from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(ROOT_DIR / "backend" / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    postgres_user: str = "vaada"
    postgres_password: str = "vaada_dev_password"
    postgres_db: str = "vaada"
    database_url: str = "postgresql+psycopg://vaada:vaada_dev_password@localhost:5433/vaada"

    hindsight_base_url: str = "http://localhost:8888"
    hindsight_api_key: str = ""
    hindsight_timeout_seconds: float = 8.0

    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_fallback_model: str = "qwen/qwen3-32b"
    groq_whisper_model: str = "whisper-large-v3-turbo"

    backend_port: int = 8010
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
