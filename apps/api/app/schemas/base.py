"""Base API schemas."""

from datetime import datetime
from typing import Any, Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class APIResponse(BaseModel):
    """Standard API response wrapper."""

    success: bool = True
    message: str | None = None


class ErrorResponse(BaseModel):
    """Standard error response."""

    success: bool = False
    error: str
    detail: str | None = None
    code: str | None = None


T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated response wrapper."""

    items: list[T]
    total: int
    skip: int
    limit: int

    @property
    def has_more(self) -> bool:
        return self.skip + len(self.items) < self.total


class BaseSchema(BaseModel):
    """Base schema with common configuration."""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class EntitySchema(BaseSchema):
    """Base schema for entities with ID and timestamps."""

    id: UUID
    created_at: datetime
    updated_at: datetime | None


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    version: str
    services: dict[str, str] = Field(default_factory=dict)
