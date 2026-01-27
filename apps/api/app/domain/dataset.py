"""Dataset domain model."""

from datetime import datetime
from uuid import UUID

from pydantic import Field

from .base import Entity


class Dataset(Entity):
    """
    Collection of raw documents and metadata.

    A Dataset represents a logical grouping of documents that can be
    processed together to create one or more Indexes.
    """

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None

    # Statistics (computed)
    document_count: int = Field(default=0, ge=0)
    total_size_bytes: int = Field(default=0, ge=0)

    # Metadata for filtering and organization
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, str | int | float | bool] = Field(default_factory=dict)


class DatasetCreate(Entity):
    """Schema for creating a new Dataset."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, str | int | float | bool] = Field(default_factory=dict)


class DatasetUpdate(Entity):
    """Schema for updating a Dataset."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] | None = None
    metadata: dict[str, str | int | float | bool] | None = None
