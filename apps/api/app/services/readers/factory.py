"""
Factory for selecting appropriate document readers.
"""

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

    # Mapping of document types to reader classes
    _readers: dict[DocumentType, type[BaseReader]] = {
        DocumentType.PDF: ParserServicePDFReader,
        DocumentType.CSV: CSVReader,
        DocumentType.JSON: JSONReader,
    }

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
    def get_reader(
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
        reader_class = cls._readers.get(doc_type)

        if reader_class is None:
            # Fall back to parser service for unknown types
            logger.warning(
                f"No specific reader for {doc_type}, using ParserServiceReader"
            )
            return ParserServiceReader(**kwargs)

        return reader_class(**kwargs)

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


def get_reader_for_document(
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

    return DocumentReaderFactory.get_reader(doc_type, **kwargs)


# Register LlamaIndex built-in readers for text formats
def _register_builtin_readers() -> None:
    """Register LlamaIndex built-in readers for simple formats."""
    try:
        from llama_index.core import SimpleDirectoryReader
        from llama_index.readers.file import (
            DocxReader,
            HTMLTagReader,
            MarkdownReader,
        )

        # These will use the SimpleDirectoryReader's file handling
        # For now, we route them through ParserServiceReader for consistency

    except ImportError:
        logger.warning("Some LlamaIndex readers not available")


_register_builtin_readers()
