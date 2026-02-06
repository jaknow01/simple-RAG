"""
Custom LlamaIndex reader that communicates with the parser-service.

Used for parsing PDFs and other complex documents via DeepDoc.
"""

import asyncio
import logging
from pathlib import Path
from typing import Any, List

from llama_index.core import Document
from llama_index.core.readers.base import BaseReader

from apps.api.app.adapters.parser import ParserAdapter, DocumentType

logger = logging.getLogger(__name__)


class ParserServiceReader(BaseReader):
    """
    LlamaIndex reader that uses the parser-service for document parsing.

    This reader sends documents to the parser-service (DeepDoc) for
    high-quality text extraction, especially for PDFs with complex
    layouts, tables, and images.
    """

    def __init__(
        self,
        parser_url: str | None = None,
        timeout: int = 300,
        chunk_size: int = 1000,
        chunk_overlap: int = 100,
        ocr_enabled: bool = True,
        extract_tables: bool = True,
    ):
        """
        Initialize the parser service reader.

        Args:
            parser_url: URL of the parser service (defaults to settings)
            timeout: Request timeout in seconds
            chunk_size: Target chunk size in tokens
            chunk_overlap: Overlap between chunks
            ocr_enabled: Whether to use OCR for scanned documents
            extract_tables: Whether to extract tables separately
        """
        self.adapter = ParserAdapter(base_url=parser_url, timeout=timeout)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.ocr_enabled = ocr_enabled
        self.extract_tables = extract_tables

    def load_data(
        self,
        file_path: str | Path,
        extra_info: dict[str, Any] | None = None,
    ) -> List[Document]:
        """
        Load data from a file using the parser service.

        Args:
            file_path: Path to the file to parse
            extra_info: Additional metadata to include in documents

        Returns:
            List of LlamaIndex Document objects
        """
        # Run async method synchronously
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(
                self.aload_data(file_path, extra_info)
            )
        finally:
            loop.close()

    async def aload_data(
        self,
        file_path: str | Path,
        extra_info: dict[str, Any] | None = None,
    ) -> List[Document]:
        """
        Asynchronously load data from a file using the parser service.

        Args:
            file_path: Path to the file to parse
            extra_info: Additional metadata to include in documents

        Returns:
            List of LlamaIndex Document objects
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Read file content
        with open(file_path, "rb") as f:
            content = f.read()

        return await self.aload_data_from_bytes(
            content=content,
            filename=file_path.name,
            extra_info=extra_info,
        )

    async def aload_data_from_bytes(
        self,
        content: bytes,
        filename: str,
        document_id: str | None = None,
        extra_info: dict[str, Any] | None = None,
    ) -> List[Document]:
        """
        Load data from bytes using the parser service.

        Args:
            content: Raw file content
            filename: Original filename
            document_id: Optional document identifier
            extra_info: Additional metadata to include in documents

        Returns:
            List of LlamaIndex Document objects
        """
        import hashlib

        # Generate document ID if not provided
        if document_id is None:
            document_id = hashlib.sha256(content).hexdigest()[:16]

        # Detect document type
        doc_type = await self.adapter.detect_document_type(filename)

        logger.info(f"Parsing document: {filename} (type: {doc_type.value})")

        # Call parser service
        result = await self.adapter.parse_file(
            file_content=content,
            filename=filename,
            document_id=document_id,
            document_type=doc_type,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            extract_tables=self.extract_tables,
            ocr_enabled=self.ocr_enabled,
        )

        if not result.success:
            logger.error(f"Parser service error: {result.error_message}")
            raise RuntimeError(f"Failed to parse document: {result.error_message}")

        # Convert chunks to LlamaIndex Documents
        documents = []
        base_metadata = extra_info or {}
        # Only set source if not already provided in extra_info
        # extra_info["source"] contains the original filename without UUID prefix
        if "source" not in base_metadata:
            base_metadata["source"] = filename
        base_metadata["document_id"] = document_id
        base_metadata["page_count"] = result.page_count

        # DEBUG: Log first few chunks to verify text content
        if result.chunks:
            logger.info(f"DEBUG: Received {len(result.chunks)} chunks from parser")
            logger.info(f"DEBUG: First chunk text length: {len(result.chunks[0].text)}")
            logger.info(f"DEBUG: First chunk text preview: {result.chunks[0].text[:200]}")

        for chunk in result.chunks:
            # DEBUG: Check for empty chunks
            if not chunk.text or not chunk.text.strip():
                logger.error(f"DEBUG: Empty chunk at index {chunk.metadata.chunk_index}!")
                continue  # Skip empty chunks

            metadata = {
                **base_metadata,
                "chunk_index": chunk.metadata.chunk_index,
                "chunk_type": chunk.metadata.chunk_type,
                "token_count": chunk.metadata.token_count,
            }

            if chunk.metadata.page_number is not None:
                metadata["page_number"] = chunk.metadata.page_number

            if chunk.metadata.position is not None:
                metadata["position"] = chunk.metadata.position

            doc = Document(
                text=chunk.text,
                metadata=metadata,
                id_=f"{document_id}_chunk_{chunk.metadata.chunk_index}",
            )
            documents.append(doc)

        logger.info(
            f"Parsed {filename}: {len(documents)} documents, "
            f"{result.page_count} pages"
        )

        return documents


class ParserServicePDFReader(ParserServiceReader):
    """
    Specialized PDF reader using the parser service.

    Optimized for PDF documents with OCR and table extraction enabled.
    """

    def __init__(
        self,
        parser_url: str | None = None,
        timeout: int = 300,
        chunk_size: int = 1000,
        chunk_overlap: int = 100,
    ):
        super().__init__(
            parser_url=parser_url,
            timeout=timeout,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            ocr_enabled=True,
            extract_tables=True,
        )
