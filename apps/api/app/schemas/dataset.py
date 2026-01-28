"""Dataset API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from .base import BaseSchema, EntitySchema


class DatasetCreateRequest(BaseSchema):
    """Request schema for creating a dataset."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DatasetUpdateRequest(BaseSchema):
    """Request schema for updating a dataset."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] | None = None
    metadata: dict[str, Any] | None = None


class DatasetResponse(EntitySchema):
    """Response schema for a dataset."""

    name: str
    description: str | None = None
    document_count: int = 0
    total_size_bytes: int = 0
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DatasetSummaryResponse(BaseSchema):
    """Summary response for listing datasets."""

    id: UUID
    name: str
    description: str | None = None
    document_count: int = 0
    total_size_bytes: int = 0
    created_at: datetime
