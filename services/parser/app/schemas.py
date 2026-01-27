"""API schemas for the parser service."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    """Supported document types."""

    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    HTML = "html"
    MARKDOWN = "md"
    JSON = "json"
    EXCEL = "excel"
    CSV = "csv"
    PPT = "ppt"
    UNKNOWN = "unknown"


class ParseRequest(BaseModel):
    """Request model for document parsing."""

    document_id: str = Field(..., description="Unique document identifier")
    filename: str = Field(..., description="Original filename")
    document_type: DocumentType = Field(
        default=DocumentType.UNKNOWN,
        description="Document type (auto-detected if unknown)"
    )
    chunk_size: int = Field(
        default=1000,
        ge=100,
        le=8000,
        description="Target chunk size in tokens"
    )
    chunk_overlap: int = Field(
        default=100,
        ge=0,
        le=500,
        description="Overlap between chunks in tokens"
    )
    extract_tables: bool = Field(
        default=True,
        description="Whether to extract tables separately"
    )
    extract_images: bool = Field(
        default=False,
        description="Whether to extract and describe images"
    )
    ocr_enabled: bool = Field(
        default=True,
        description="Whether to use OCR for scanned documents"
    )


class ChunkMetadata(BaseModel):
    """Metadata for a parsed chunk."""

    page_number: int | None = Field(None, description="Page number (1-indexed)")
    chunk_index: int = Field(..., description="Chunk index within document")
    chunk_type: str = Field(default="text", description="Type: text, table, image")
    position: list[float] | None = Field(
        None,
        description="Position [page, x0, x1, top, bottom]"
    )
    token_count: int = Field(default=0, description="Number of tokens in chunk")


class ParsedChunk(BaseModel):
    """A single parsed chunk from a document."""

    text: str = Field(..., description="Chunk text content")
    metadata: ChunkMetadata = Field(..., description="Chunk metadata")


class ParseResponse(BaseModel):
    """Response model for document parsing."""

    document_id: str = Field(..., description="Document identifier from request")
    success: bool = Field(..., description="Whether parsing succeeded")
    chunks: list[ParsedChunk] = Field(
        default_factory=list,
        description="Parsed chunks"
    )
    page_count: int = Field(default=0, description="Total number of pages")
    total_chunks: int = Field(default=0, description="Total number of chunks")
    error_message: str | None = Field(None, description="Error message if failed")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Additional document metadata"
    )


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Service status")
    version: str = Field(..., description="Service version")
    models_loaded: bool = Field(..., description="Whether ML models are loaded")


class ParseTaskStatus(str, Enum):
    """Status of a parsing task."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ParseTaskResponse(BaseModel):
    """Response for async parsing task creation."""

    task_id: str = Field(..., description="Task identifier")
    document_id: str = Field(..., description="Document identifier")
    status: ParseTaskStatus = Field(..., description="Task status")
    progress: int = Field(default=0, ge=0, le=100, description="Progress percentage")
    result: ParseResponse | None = Field(None, description="Result when completed")
