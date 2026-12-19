from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "BIZWISE"
    APP_VERSION: str = "0.1"

    CUSTOMER_FILE_TYPES: list[str] = [
        "text/csv",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ]
    CUSTOMER_FILE_MAX_MB: int = 10  # MB
    UPLOAD_CHUNK_BYTES: int = 512000  # 512 KB
    FILES_DIR: str = "assets/files"
    DATABASE_URL: str = "postgresql+psycopg://bizwise:bizwise@localhost:5432/bizwise"

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    GOOGLE_CLIENT_ID: str = ""

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        if not value or value == "dev-only-change-me-in-env":
            raise ValueError("JWT_SECRET_KEY must be set to a long random secret in .env")
        return value

    model_config = SettingsConfigDict(env_file=".env")


@lru_cache
def get_settings() -> Settings:
    return Settings()
