"""Application configuration loaded from environment / .env file."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All tunable settings for NEXUS AI.

    Values are read from environment variables, with an optional `.env` file.
    Sensitive values (SECRET_KEY, OPENAI_API_KEY, DATABASE_URL) MUST come from
    the environment and are never hard-coded in source code.
    """

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    # General
    PROJECT_NAME: str = "NEXUS AI"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_URL: str = "sqlite:///./nexus.db"
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10

    # Vector store
    USE_PGVECTOR: bool = False
    EMBEDDING_DIM: int = 384

    # Auth / security
    SECRET_KEY: str = "change-me-in-production-please-use-a-long-random-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    # AI providers -------------------------------------------------------
    # AI_PROVIDER: mock | openai | anthropic | gemini | ollama
    # EMBEDDING_PROVIDER: mock | openai | gemini | ollama  (Anthropic has no embeddings API)
    AI_PROVIDER: Literal["mock", "openai", "anthropic", "gemini", "ollama"] = "mock"
    EMBEDDING_PROVIDER: Literal["mock", "openai", "gemini", "ollama"] = "mock"
    AI_TIMEOUT_SECONDS: float = 120.0
    AI_MAX_TOKENS: int = 4096
    MOCK_SEED: int = 42

    # OpenAI or any OpenAI-compatible endpoint (Groq, OpenRouter, vLLM, LM Studio...)
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # Anthropic (Claude)
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_BASE_URL: str = "https://api.anthropic.com"
    ANTHROPIC_MODEL: str = "claude-haiku-4-5"
    ANTHROPIC_VERSION: str = "2023-06-01"

    # Google Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta"
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"

    # Ollama (local)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"

    # CORS (comma-separated allowed origins)
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 120

    # Uploads
    MAX_UPLOAD_MB: int = 25

    # Uploaded raw files are not persisted by default (only extracted text).

    @property
    def sqlalchemy_url(self) -> str:
        """Normalize postgres URLs to the psycopg (v3) driver."""
        url = self.DATABASE_URL
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @model_validator(mode="after")
    def _check_production_secrets(self) -> "Settings":
        if self.ENVIRONMENT == "production" and (
            self.SECRET_KEY.startswith("change-me") or len(self.SECRET_KEY) < 32
        ):
            raise ValueError("SECRET_KEY must be set to a strong random value (>=32 chars) in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
