"""RAG Configuration API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from apps.api.app.domain.config import (
    ChunkingConfig,
    ChunkingStrategy,
    EmbeddingConfig,
    EmbeddingProvider,
    LLMConfig,
    RetrievalConfig,
    RetrievalMode,
)
from .base import BaseSchema, EntitySchema


class RAGConfigCreateRequest(BaseSchema):
    """Request schema for creating a RAG configuration."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None

    # Configuration components
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)


class RAGConfigUpdateRequest(BaseSchema):
    """Request schema for updating a RAG configuration."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    chunking: ChunkingConfig | None = None
    embedding: EmbeddingConfig | None = None
    retrieval: RetrievalConfig | None = None
    llm: LLMConfig | None = None


class RAGConfigResponse(EntitySchema):
    """Response schema for a RAG configuration."""

    name: str
    description: str | None = None
    is_mutable: bool = True

    chunking: ChunkingConfig
    embedding: EmbeddingConfig
    retrieval: RetrievalConfig
    llm: LLMConfig


class RAGConfigSummaryResponse(BaseSchema):
    """Summary response for listing configurations."""

    id: UUID
    name: str
    description: str | None = None
    is_mutable: bool
    chunking_strategy: ChunkingStrategy
    embedding_provider: EmbeddingProvider
    retrieval_mode: RetrievalMode
    created_at: datetime


class DefaultConfigResponse(BaseSchema):
    """Response with default configuration values."""

    chunking: ChunkingConfig
    embedding: EmbeddingConfig
    retrieval: RetrievalConfig
    llm: LLMConfig
