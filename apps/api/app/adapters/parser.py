"""
Parser service adapter for communicating with the parser-service.

Provides an interface for the backend to request document parsing.
"""

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any

import httpx

from apps.api.app.core.config import get_settings

logger = logging.getLogger(__name__)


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


@dataclass
class ChunkMetadata:
    """Metadata for a parsed chunk."""

    page_number: int | None
    chunk_index: int
    chunk_type: str
    position: list[float] | None
    token_count: int


@dataclass
class ParsedChunk:
    """A single parsed chunk from a document."""

    text: str
    metadata: ChunkMetadata


@dataclass
class ParseResult:
    """Result of document parsing."""

    document_id: str
    success: bool
    chunks: list[ParsedChunk]
    page_count: int
    total_chunks: int
    error_message: str | None
    metadata: dict[str, Any]


class ParserAdapter:
    """
    Adapter for communicating with the parser-service.

    Handles HTTP communication and response parsing.
    """

    def __init__(self, base_url: str | None = None, timeout: int | None = None):
        """
        Initialize the parser adapter.

        Args:
            base_url: Parser service base URL (defaults to settings)
            timeout: Request timeout in seconds (defaults to settings)
        """
        settings = get_settings()
        self.base_url = base_url or settings.parser_service_url
        self.timeout = timeout or settings.parser_service_timeout

    async def parse_file(
        self,
        file_content: bytes,
        filename: str,
        document_id: str,
        document_type: DocumentType = DocumentType.UNKNOWN,
        chunk_size: int = 1000,
        chunk_overlap: int = 100,
        extract_tables: bool = True,
        ocr_enabled: bool = True,
    ) -> ParseResult:
        """
        Parse a document file via the parser service.

        Args:
            file_content: Raw file bytes
            filename: Original filename
            document_id: Unique document identifier
            document_type: Document type (auto-detected if unknown)
            chunk_size: Target chunk size in tokens
            chunk_overlap: Overlap between chunks
            extract_tables: Whether to extract tables separately
            ocr_enabled: Whether to use OCR for scanned documents

        Returns:
            ParseResult with chunks and metadata
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Prepare multipart form data
                files = {
                    "file": (filename, file_content, "application/octet-stream"),
                }
                data = {
                    "document_id": document_id,
                    "document_type": document_type.value,
                    "chunk_size": str(chunk_size),
                    "chunk_overlap": str(chunk_overlap),
                    "extract_tables": str(extract_tables).lower(),
                    "ocr_enabled": str(ocr_enabled).lower(),
                }

                response = await client.post(
                    f"{self.base_url}/parse",
                    files=files,
                    data=data,
                )

                if response.status_code != 200:
                    return ParseResult(
                        document_id=document_id,
                        success=False,
                        chunks=[],
                        page_count=0,
                        total_chunks=0,
                        error_message=f"Parser service returned {response.status_code}: {response.text}",
                        metadata={},
                    )

                result = response.json()
                return self._parse_response(result)

        except httpx.TimeoutException:
            logger.error(f"Parser service timeout for document {document_id}")
            return ParseResult(
                document_id=document_id,
                success=False,
                chunks=[],
                page_count=0,
                total_chunks=0,
                error_message="Parser service timeout",
                metadata={},
            )
        except httpx.RequestError as e:
            logger.error(f"Parser service request error: {e}")
            return ParseResult(
                document_id=document_id,
                success=False,
                chunks=[],
                page_count=0,
                total_chunks=0,
                error_message=f"Parser service unavailable: {e}",
                metadata={},
            )
        except Exception as e:
            logger.exception(f"Error parsing document {document_id}")
            return ParseResult(
                document_id=document_id,
                success=False,
                chunks=[],
                page_count=0,
                total_chunks=0,
                error_message=str(e),
                metadata={},
            )

    async def health_check(self) -> bool:
        """
        Check if the parser service is healthy.

        Returns:
            True if service is healthy, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.base_url}/health")
                return response.status_code == 200
        except Exception:
            return False

    async def detect_document_type(self, filename: str) -> DocumentType:
        """
        Detect document type using the parser service.

        Args:
            filename: Filename to analyze

        Returns:
            Detected DocumentType
        """
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(
                    f"{self.base_url}/detect-type",
                    params={"filename": filename},
                )
                if response.status_code == 200:
                    result = response.json()
                    return DocumentType(result.get("document_type", "unknown"))
        except Exception:
            pass

        return DocumentType.UNKNOWN

    def _parse_response(self, data: dict) -> ParseResult:
        """Parse the JSON response from the parser service."""
        chunks = []
        for chunk_data in data.get("chunks", []):
            meta_data = chunk_data.get("metadata", {})
            metadata = ChunkMetadata(
                page_number=meta_data.get("page_number"),
                chunk_index=meta_data.get("chunk_index", 0),
                chunk_type=meta_data.get("chunk_type", "text"),
                position=meta_data.get("position"),
                token_count=meta_data.get("token_count", 0),
            )
            chunks.append(ParsedChunk(
                text=chunk_data.get("text", ""),
                metadata=metadata,
            ))

        return ParseResult(
            document_id=data.get("document_id", ""),
            success=data.get("success", False),
            chunks=chunks,
            page_count=data.get("page_count", 0),
            total_chunks=data.get("total_chunks", 0),
            error_message=data.get("error_message"),
            metadata=data.get("metadata", {}),
        )


def get_parser_adapter() -> ParserAdapter:
    """Get the default parser adapter."""
    return ParserAdapter()
