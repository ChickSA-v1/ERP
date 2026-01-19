"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_env: Literal["development", "staging", "production"] = "development"
    app_debug: bool = True
    app_name: str = "DataWeave ERP"

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@db:5432/dataweave"
    )
    database_pool_size: int = 5
    database_max_overflow: int = 10

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # Storage (S3/MinIO)
    s3_endpoint: str = "http://minio:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "documents"
    s3_region: str = "us-east-1"

    # Security
    secret_key: str = Field(default="change-this-in-production")
    jwt_algorithm: str = "HS256"
    jwt_access_expire_minutes: int = 60
    jwt_refresh_expire_days: int = 7

    # Password requirements
    password_min_length: int = 8

    # LLM Provider
    llm_provider: Literal["ollama", "openai", "anthropic"] = "ollama"
    ollama_host: str = "http://ollama:11434"
    ollama_model: str = "llama3"
    openai_api_key: str | None = None
    openai_model: str = "gpt-3.5-turbo"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-3-haiku-20240307"

    # Extraction
    extraction_confidence_threshold: float = 0.7
    extraction_max_retries: int = 3

    # Email ingestion
    enable_email_ingestion: bool = False
    email_imap_host: str = "imap.gmail.com"
    email_imap_port: int = 993
    email_imap_user: str = ""
    email_imap_password: str = ""
    email_poll_interval_seconds: int = 300
    email_folder: str = "INBOX"

    # Feature flags
    enable_forecasting: bool = True
    enable_alerts: bool = True
    enable_hr_module: bool = False

    # Celery
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/0"

    # Logging
    log_level: str = "INFO"
    log_format: Literal["json", "text"] = "json"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    # Rate limiting
    rate_limit_per_minute: int = 60
    rate_limit_burst: int = 10

    # Currency
    primary_currency: str = "SAR"
    supported_currencies: list[str] = ["SAR", "USD", "EUR"]

    @field_validator("supported_currencies", mode="before")
    @classmethod
    def parse_currencies(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [c.strip() for c in v.split(",")]
        return v

    # Data retention
    audit_log_retention_days: int = 1095  # 3 years
    temp_file_retention_hours: int = 24

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
