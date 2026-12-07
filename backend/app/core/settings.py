from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_ignore_empty=True, extra="ignore", hide_input_in_errors=True
    )

    app_name: str = "MMCOE Vector"
    app_env: Literal["development", "test", "production"] = "development"
    app_version: str = "0.1.0"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "mmcoe_vector"
    postgres_user: str = "mmcoe_vector"
    postgres_password: SecretStr | None = None
    database_url: SecretStr | None = None
    cors_allowed_origins: str = "http://localhost:3000"
    ai_provider: str = "gemini"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = ""
    embedding_provider: str = ""
    embedding_model: str = ""

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None:
            try:
                url = make_url(value.get_secret_value())
                valid = url.drivername in {"postgresql", "postgresql+psycopg"} and bool(
                    url.host and url.database
                )
            except (ArgumentError, ValueError, TypeError):
                valid = False
            if not valid:
                raise ValueError("Expected a PostgreSQL network connection URL")
        return value

    @field_validator("cors_allowed_origins")
    @classmethod
    def validate_origins(cls, value: str) -> str:
        from urllib.parse import urlsplit

        for origin in map(str.strip, value.split(",")):
            if not origin:
                continue
            parsed = urlsplit(origin)
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or parsed.netloc == "*"
                or parsed.username is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError("CORS requires explicit HTTP(S) origins")
        return value

    @property
    def origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

    def db_url(self) -> URL | None:
        if self.database_url:
            return make_url(self.database_url.get_secret_value()).set(
                drivername="postgresql+psycopg"
            )
        if self.postgres_password is None:
            return None
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )
