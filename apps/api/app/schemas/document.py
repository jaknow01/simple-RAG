"""Document API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from apps.api.app.domain.document import DocumentStatus, DocumentType
from .base import BaseSchema, EntitySchema


class DocumentResponse(EntitySchema):
    """Response schema for a document."""

    dataset_id: UUID
    filename: str
    document_type: DocumentType
    mime_type: str | None = None
    content_hash: str
    size_bytes: int
    page_count: int | None = None
    status: DocumentStatus
    error_message: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentSummaryResponse(BaseSchema):
    """Summary response for listing documents."""

    id: UUID
    filename: str
    document_type: DocumentType
    size_bytes: int
    status: DocumentStatus
    created_at: datetime


class DocumentUploadResponse(BaseSchema):
    """Response after uploading a document."""

    id: UUID
    filename: str
    document_type: DocumentType
    size_bytes: int
    status: DocumentStatus
    job_id: UUID | None = None  # Parsing job if async


class DocumentParseRequest(BaseSchema):
    """Request to parse a document."""

    async_processing: bool = Field(
        default=True, description="Whether to parse asynchronously"
    )


class DocumentParseResponse(BaseSchema):
    """Response after triggering document parsing."""

    document_id: UUID
    status: DocumentStatus
    job_id: UUID | None = None
    message: str
