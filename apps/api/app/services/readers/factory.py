"""
Factory for selecting appropriate document readers.
"""

import asyncio
import logging
from pathlib import Path
from typing import Any

from llama_index.core.readers.base import BaseReader

from apps.api.app.domain.document import DocumentType
from .parsed_content import ParsedContentReader, save_parsed_content
from .parser_service import ParserServiceReader, ParserServicePDFReader
from .structured import CSVReader, JSONReader, StructuredDataReader

logger = logging.getLogger(__name__)


class DocumentReaderFactory:
    """Factory for creating document readers based on document type."""

    # Mapping of document types to reader classes (populated dynamically)
    _readers: dict[DocumentType, type[BaseReader]] = {}
    _initialized: bool = False
    _lock = asyncio.Lock()  # Thread-safe initialization

    # File extensions to document types
    _extension_map: dict[str, DocumentType] = {
        ".pdf": DocumentType.PDF,
        ".csv": DocumentType.CSV,
        ".json": DocumentType.JSON,
        ".jsonl": DocumentType.JSON,
        ".txt": DocumentType.TXT,
        ".md": DocumentType.MD,
        ".html": DocumentType.HTML,
        ".htm": DocumentType.HTML,
        ".docx": DocumentType.DOCX,
    }

    @classmethod
    async def _ensure_initialized(cls) -> None:
        """Initialize reader registry based on configuration."""
        if cls._initialized:
            return

        async with cls._lock:
            if cls._initialized:  # Double-check after acquiring lock
                return

            from apps.api.app.core.config import get_settings
            settings = get_settings()

            logger.info(f"Initializing document readers (use_parser_service={settings.use_parser_service})")

            if settings.use_parser_service:
                cls._register_parser_service_readers()
            else:
                cls._register_llamaindex_readers()

            cls._initialized = True

    @classmethod
    def _register_parser_service_readers(cls) -> None:
        """Register parser service readers for all document types."""
        from .parser_service import ParserServiceReader, ParserServicePDFReader

        cls._readers = {
            DocumentType.PDF: ParserServicePDFReader,
            DocumentType.DOCX: ParserServiceReader,
            DocumentType.TXT: ParserServiceReader,
            DocumentType.HTML: ParserServiceReader,
            DocumentType.MD: ParserServiceReader,
            DocumentType.CSV: CSVReader,
            DocumentType.JSON: JSONReader,
        }
        logger.info("Registered parser service readers")

    @classmethod
    def _register_llamaindex_readers(cls) -> None:
        """Register LlamaIndex built-in readers."""
        try:
            from llama_index.readers.file import (
                DocxReader,
                HTMLTagReader,
                MarkdownReader,
                PDFReader,
            )
            from llama_index.core import SimpleDirectoryReader

            # Create wrapper instances for consistent interface
            cls._readers = {
                DocumentType.PDF: lambda **kwargs: PDFReader(),
                DocumentType.DOCX: lambda **kwargs: DocxReader(),
                DocumentType.HTML: lambda **kwargs: HTMLTagReader(),
                DocumentType.MD: lambda **kwargs: MarkdownReader(),
                DocumentType.TXT: lambda **kwargs: SimpleDirectoryReader(input_files=[], file_metadata=lambda _: {}),
                DocumentType.CSV: CSVReader,
                DocumentType.JSON: JSONReader,
            }
            logger.info("Registered LlamaIndex built-in readers")

        except ImportError as e:
            logger.error(f"Failed to import LlamaIndex readers: {e}")
            # Fallback to minimal set
            cls._readers = {
                DocumentType.CSV: CSVReader,
                DocumentType.JSON: JSONReader,
            }
            logger.warning("Using minimal reader set (CSV, JSON only)")

    @classmethod
    def register_reader(
        cls,
        doc_type: DocumentType,
        reader_class: type[BaseReader],
    ) -> None:
        """
        Register a reader class for a document type.

        Args:
            doc_type: Document type
            reader_class: Reader class to use
        """
        cls._readers[doc_type] = reader_class
        logger.info(f"Registered reader for {doc_type}: {reader_class.__name__}")

    @classmethod
    async def get_reader(
        cls,
        doc_type: DocumentType,
        **kwargs: Any,
    ) -> BaseReader:
        """
        Get a reader instance for a document type.

        Args:
            doc_type: Document type
            **kwargs: Reader-specific configuration

        Returns:
            BaseReader instance
        """
        await cls._ensure_initialized()

        reader_factory = cls._readers.get(doc_type)

        if reader_factory is None:
            from apps.api.app.core.config import get_settings
            settings = get_settings()

            if settings.use_parser_service:
                # Fall back to parser service for unknown types
                logger.warning(f"No specific reader for {doc_type}, using ParserServiceReader")
                from .parser_service import ParserServiceReader
                return ParserServiceReader(**kwargs)
            else:
                # For LlamaIndex mode, reject unknown types
                raise ValueError(
                    f"Document type {doc_type} not supported. "
                    f"Enable USE_PARSER_SERVICE=true for advanced document support."
                )

        # Handle callable factories
        if callable(reader_factory):
            return reader_factory(**kwargs)

        return reader_factory(**kwargs)

    @classmethod
    def detect_document_type(cls, file_path: str | Path) -> DocumentType:
        """
        Detect document type from file path.

        Args:
            file_path: Path to the file

        Returns:
            Detected DocumentType
        """
        suffix = Path(file_path).suffix.lower()
        return cls._extension_map.get(suffix, DocumentType.UNKNOWN)

    @classmethod
    def get_reader_for_file(
        cls,
        file_path: str | Path,
        **kwargs: Any,
    ) -> BaseReader:
        """
        Get appropriate reader for a file.

        Args:
            file_path: Path to the file
            **kwargs: Reader-specific configuration

        Returns:
            BaseReader instance
        """
        doc_type = cls.detect_document_type(file_path)
        return cls.get_reader(doc_type, **kwargs)


async def get_reader_for_document(
    doc_type: DocumentType | str,
    **kwargs: Any,
) -> BaseReader:
    """
    Convenience function to get a reader for a document type.

    Args:
        doc_type: Document type (enum or string)
        **kwargs: Reader-specific configuration

    Returns:
        BaseReader instance
    """
    if isinstance(doc_type, str):
        try:
            doc_type = DocumentType(doc_type.lower())
        except ValueError:
            doc_type = DocumentType.UNKNOWN

    return await DocumentReaderFactory.get_reader(doc_type, **kwargs)
