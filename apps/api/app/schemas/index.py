"""Index API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from apps.api.app.domain.index import IndexStatus
from .base import BaseSchema, EntitySchema


class IndexCreateRequest(BaseSchema):
    """Request schema for creating an index."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    dataset_id: UUID
    config_id: UUID


class IndexBuildRequest(BaseSchema):
    """Request to trigger index building."""

    async_processing: bool = Field(
        default=True, description="Whether to build asynchronously"
    )


class IndexResponse(EntitySchema):
    """Response schema for an index."""

    name: str
    description: str | None = None
    dataset_id: UUID
    config_id: UUID
    config_snapshot: dict[str, Any]
    status: IndexStatus
    error_message: str | None = None
    chunk_count: int = 0
    vector_dimension: int | None = None
    collection_name: str


class IndexSummaryResponse(BaseSchema):
    """Summary response for listing indexes."""

    id: UUID
    name: str
    dataset_id: UUID
    status: IndexStatus
    chunk_count: int = 0
    created_at: datetime


class IndexBuildResponse(BaseSchema):
    """Response after triggering index build."""

    index_id: UUID
    status: IndexStatus
    job_id: UUID | None = None
    message: str


class IndexStatsResponse(BaseSchema):
    """Statistics for an index."""

    index_id: UUID
    name: str
    status: IndexStatus
    chunk_count: int
    vector_dimension: int | None
    collection_name: str
    dataset_name: str | None = None
    config_name: str | None = None
