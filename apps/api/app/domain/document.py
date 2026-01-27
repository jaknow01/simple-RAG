"""Document domain model."""

from enum import Enum
from uuid import UUID

from pydantic import Field

from .base import Entity


class DocumentType(str, Enum):
    """Supported document types."""

    PDF = "pdf"
    TXT = "txt"
    MD = "md"
    CSV = "csv"
    JSON = "json"
    HTML = "html"
    DOCX = "docx"
    UNKNOWN = "unknown"


class DocumentStatus(str, Enum):
    """Document processing status."""

    PENDING = "pending"  # Uploaded but not processed
    PROCESSING = "processing"  # Currently being parsed
    READY = "ready"  # Parsed and ready for indexing
    FAILED = "failed"  # Parsing failed


class Document(Entity):
    """
    A document belonging to a Dataset.

    Documents are the raw source files that get parsed and chunked
    during the indexing process.
    """

    dataset_id: UUID = Field(..., description="Parent dataset ID")

    # File information
    filename: str = Field(..., min_length=1, max_length=512)
    document_type: DocumentType = Field(default=DocumentType.UNKNOWN)
    mime_type: str | None = None

    # Content hash for deduplication and change detection
    content_hash: str = Field(..., min_length=32, max_length=128)
    size_bytes: int = Field(..., ge=0)

    # Page count (for PDFs and multi-page documents)
    page_count: int | None = Field(default=None, ge=0)

    # Storage path (relative to uploads directory)
    storage_path: str = Field(..., min_length=1)

    # Processing status
    status: DocumentStatus = Field(default=DocumentStatus.PENDING)
    error_message: str | None = None

    # Parsed content reference (path to parsed output)
    parsed_content_path: str | None = None

    # Flexible metadata for future filtering
    metadata: dict[str, str | int | float | bool | list | dict] = Field(
        default_factory=dict
    )


class DocumentCreate(Entity):
    """Schema for creating a new Document record."""

    dataset_id: UUID
    filename: str = Field(..., min_length=1, max_length=512)
    document_type: DocumentType = Field(default=DocumentType.UNKNOWN)
    mime_type: str | None = None
    content_hash: str = Field(..., min_length=32, max_length=128)
    size_bytes: int = Field(..., ge=0)
    page_count: int | None = Field(default=None, ge=0)
    storage_path: str = Field(..., min_length=1)
    metadata: dict[str, str | int | float | bool | list | dict] = Field(
        default_factory=dict
    )
