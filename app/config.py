from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "ProFeed Project Feedback API"
    environment: str = "development"
    debug: bool = False
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_database: str = "avigna_db"
    mysql_user: str = "root"
    mysql_password: str = "admin"
    mysql_root_password: str | None = None
    mysql_forward_port: int = Field(default=3306, ge=1, le=65535)
    jwt_secret_key: str = "replace-this-with-a-long-random-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, ge=1, le=1440)
    refresh_token_expire_days: int = Field(default=7, ge=1, le=90)
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    admin_email: str | None = None
    admin_password: str | None = None
    admin_full_name: str = "System Administrator"

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secret(self) -> "Settings":
        if self.environment.lower() not in {"development", "test"} and (
            self.jwt_secret_key == "replace-this-with-a-long-random-secret"
            or len(self.jwt_secret_key) < 32
        ):
            raise ValueError("Set a unique JWT_SECRET_KEY with at least 32 characters")
        return self

    @property
    def mysql_url(self) -> URL:
        if not self.mysql_user or not self.mysql_password:
            raise ValueError("MYSQL_USER and MYSQL_PASSWORD must be configured")

        return URL.create(
            drivername="mysql+pymysql",
            username=self.mysql_user,
            password=self.mysql_password,
            host=self.mysql_host,
            port=self.mysql_port,
            database=self.mysql_database,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
