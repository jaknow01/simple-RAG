"""Index domain model."""

from enum import Enum
from uuid import UUID

from pydantic import Field

from .base import DomainModel, Entity
from .config import RAGConfig


class IndexStatus(str, Enum):
    """Index build status."""

    PENDING = "pending"  # Waiting to be built
    BUILDING = "building"  # Currently being built
    READY = "ready"  # Built and ready for queries
    FAILED = "failed"  # Build failed
    STALE = "stale"  # Source data changed, needs rebuild


class Index(Entity):
    """
    A derived artifact from a Dataset + Config.

    An Index represents a specific vectorized version of a Dataset
    using particular chunking, embedding, and retrieval parameters.
    The configuration is snapshotted at creation time for reproducibility.
    """

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None

    # References
    dataset_id: UUID = Field(..., description="Source dataset ID")
    config_id: UUID = Field(..., description="RAG configuration used")

    # Immutable config snapshot (stored as JSON for reproducibility)
    config_snapshot: dict = Field(
        ..., description="Frozen copy of RAG config at index creation"
    )

    # Build status
    status: IndexStatus = Field(default=IndexStatus.PENDING)
    error_message: str | None = None

    # Statistics
    chunk_count: int = Field(default=0, ge=0)
    vector_dimension: int | None = None

    # Vector store reference
    collection_name: str = Field(..., description="Name in the vector store")


class IndexCreate(DomainModel):
    """Schema for creating a new Index."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    dataset_id: UUID
    config_id: UUID


class IndexSummary(DomainModel):
    """Summary view of an Index for listings."""

    id: UUID
    name: str
    dataset_id: UUID
    status: IndexStatus
    chunk_count: int
    created_at: str
