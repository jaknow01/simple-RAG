"""Application configuration using Pydantic settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn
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
    app_name: str = "RAG Experimentation Platform"
    app_version: str = "0.1.0"
    debug: bool = False
    environment: Literal["development", "staging", "production"] = "development"

    # PostgreSQL Database
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "raguser"
    postgres_password: str = "ragpassword"
    postgres_db: str = "ragdb"

    @property
    def postgres_dsn(self) -> str:
        """Build PostgreSQL connection string."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def postgres_dsn_sync(self) -> str:
        """Build synchronous PostgreSQL connection string."""
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # Qdrant Vector Store
    qdrant_host: str = "localhost"
    qdrant_http_port: int = 6333
    qdrant_grpc_port: int = 6334
    qdrant_api_key: str | None = None
    qdrant_prefer_grpc: bool = True

    @property
    def qdrant_url(self) -> str:
        """Build Qdrant connection URL."""
        return f"http://{self.qdrant_host}:{self.qdrant_http_port}"

    # Parser Service (DeepDoc)
    parser_host: str = "localhost"
    parser_port: int = 8000
    parser_service_timeout: int = 1800  # seconds (30 minutes for OCR-heavy docs)
    use_parser_service: bool = Field(
        default=False,
        description="Use parser microservice for advanced OCR/table extraction. "
        "When False, uses LlamaIndex built-in readers (lightweight, no OCR)."
    )

    @property
    def parser_service_url(self) -> str:
        """Build Parser service URL."""
        return f"http://{self.parser_host}:{self.parser_port}"

    # LLM Settings
    openai_api_key: str | None = None
    google_api_key: str | None = None

    # Embedding Provider Configuration
    default_embedding_provider: Literal["openai", "google", "huggingface", "local"] = Field(
        default="openai",
        description="Default embedding provider (openai, google, huggingface, local)"
    )
    default_embedding_model: str = "text-embedding-3-small"

    # LLM Provider Configuration
    default_llm_provider: Literal["openai", "google", "anthropic", "local"] = Field(
        default="openai",
        description="Default LLM provider (openai, google, anthropic, local)"
    )
    default_llm_model: str = "gpt-4o-mini"

    # RAG Defaults
    default_chunk_size: int = 1000
    default_chunk_overlap: int = 100
    default_top_k: int = 5

    # Storage paths
    data_dir: str = "data"
    uploads_dir: str = "data/uploads"
    parsed_dir: str = "data/parsed"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
