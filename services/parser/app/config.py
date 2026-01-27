"""Parser service configuration."""

import os
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Parser service settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Service
    service_name: str = "parser-service"
    service_host: str = "0.0.0.0"
    service_port: int = 8000
    debug: bool = False

    # Processing
    max_file_size: int = Field(
        default=128 * 1024 * 1024,  # 128MB
        description="Maximum file size in bytes"
    )
    default_chunk_size: int = Field(
        default=1000,
        description="Default chunk size in tokens"
    )
    default_chunk_overlap: int = Field(
        default=100,
        description="Default chunk overlap in tokens"
    )

    # Device settings
    device: str = Field(default="cpu", description="Device: cpu or cuda")
    parallel_devices: int = Field(default=0, description="Number of parallel GPU devices")

    # Storage paths
    temp_dir: str = Field(default="/tmp/parser", description="Temporary file storage")
    model_cache_dir: str = Field(
        default="/tmp/parser/models",
        description="Model cache directory"
    )

    # HuggingFace settings
    hf_endpoint: str = Field(
        default="https://huggingface.co",
        description="HuggingFace endpoint URL"
    )


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
