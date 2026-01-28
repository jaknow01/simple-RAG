"""Query API schemas for RAG queries."""

from typing import Any
from uuid import UUID

from pydantic import Field

from .base import BaseSchema


class QueryRequest(BaseSchema):
    """Request schema for a RAG query."""

    query: str = Field(..., min_length=1, max_length=10000)
    index_id: UUID
    config_id: UUID | None = Field(
        None, description="Override config (uses index config if not specified)"
    )
    top_k: int | None = Field(None, ge=1, le=100, description="Override top_k")
    generate_answer: bool = Field(
        default=True, description="Whether to generate an answer or just retrieve"
    )


class RetrievedChunk(BaseSchema):
    """A retrieved chunk from the index."""

    text: str
    score: float | None = None
    node_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class QueryResponse(BaseSchema):
    """Response schema for a RAG query."""

    query: str
    answer: str | None = None
    chunks: list[RetrievedChunk]
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalOnlyResponse(BaseSchema):
    """Response for retrieval-only queries."""

    query: str
    chunks: list[RetrievedChunk]
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChatMessage(BaseSchema):
    """A chat message."""

    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str


class ChatRequest(BaseSchema):
    """Request schema for chat interface."""

    messages: list[ChatMessage] = Field(..., min_length=1)
    index_id: UUID
    config_id: UUID | None = None


class ChatResponse(BaseSchema):
    """Response schema for chat interface."""

    message: ChatMessage
    sources: list[RetrievedChunk]
    metadata: dict[str, Any] = Field(default_factory=dict)


class SimilaritySearchRequest(BaseSchema):
    """Request for direct similarity search."""

    query: str = Field(..., min_length=1, max_length=10000)
    index_id: UUID
    top_k: int = Field(default=5, ge=1, le=100)
    score_threshold: float | None = Field(
        None, ge=0.0, le=1.0, description="Minimum similarity score"
    )


class SimilaritySearchResponse(BaseSchema):
    """Response for similarity search."""

    query: str
    results: list[RetrievedChunk]
    total_results: int
