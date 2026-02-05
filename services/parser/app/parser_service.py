"""
Parser service that wraps DeepDoc parsers.

Provides a unified interface for parsing various document types.
"""

import asyncio
import hashlib
import logging
import os
import sys
import tempfile
from io import BytesIO
from pathlib import Path
from typing import Any

# Add the services/parser directory to the path for common/rag imports
_service_root = Path(__file__).parent.parent
if str(_service_root) not in sys.path:
    sys.path.insert(0, str(_service_root))

# Set environment variables before importing deepdoc
os.environ.setdefault("RAG_PROJECT_BASE", str(_service_root.parent.parent))

from common.token_utils import num_tokens_from_string
from rag.nlp import find_codec, naive_merge

from .config import get_settings
from .schemas import (
    ChunkMetadata,
    DocumentType,
    ParsedChunk,
    ParseRequest,
    ParseResponse,
)

logger = logging.getLogger(__name__)

# Lazy-loaded parsers
_parsers: dict[str, Any] = {}


def _get_parser(parser_type: str) -> Any:
    """
    Get or initialize a parser instance.

    CRITICAL: PDF parsers maintain internal state during parsing (page_cum_height,
    page_images, boxes, etc). Caching and reusing parser instances causes state
    pollution between parse requests, leading to errors like:
    - AttributeError: 'numpy.ndarray' object has no attribute 'append'
    - AssertionError: assert len(self.page_cum_height) == len(self.page_images) + 1

    Therefore, we create FRESH instances for stateful parsers (pdf, pdf_plain)
    while caching simpler stateless parsers for performance.
    """
    global _parsers

    # Stateful parsers that MUST NOT be cached
    stateful_parsers = {"pdf", "pdf_plain"}

    # Check cache only for stateless parsers
    if parser_type not in stateful_parsers and parser_type in _parsers:
        return _parsers[parser_type]

    # Add deepdoc to path
    deepdoc_path = Path(__file__).parent.parent.parent.parent / "deepdoc"
    if str(deepdoc_path.parent) not in sys.path:
        sys.path.insert(0, str(deepdoc_path.parent))

    try:
        parser_instance = None

        if parser_type == "pdf":
            from deepdoc.parser import PdfParser
            parser_instance = PdfParser()
            logger.info(f"Created fresh {parser_type} parser instance (stateful)")
        elif parser_type == "pdf_plain":
            from deepdoc.parser import PlainParser
            parser_instance = PlainParser()
            logger.info(f"Created fresh {parser_type} parser instance (stateful)")
        elif parser_type == "docx":
            from deepdoc.parser import DocxParser
            if parser_type not in _parsers:
                _parsers[parser_type] = DocxParser()
                logger.info(f"Initialized {parser_type} parser (cached)")
            parser_instance = _parsers[parser_type]
        elif parser_type == "txt":
            from deepdoc.parser import TxtParser
            if parser_type not in _parsers:
                _parsers[parser_type] = TxtParser()
                logger.info(f"Initialized {parser_type} parser (cached)")
            parser_instance = _parsers[parser_type]
        elif parser_type == "html":
            from deepdoc.parser import HtmlParser
            if parser_type not in _parsers:
                _parsers[parser_type] = HtmlParser()
                logger.info(f"Initialized {parser_type} parser (cached)")
            parser_instance = _parsers[parser_type]
        elif parser_type == "markdown":
            from deepdoc.parser import MarkdownParser
            if parser_type not in _parsers:
                _parsers[parser_type] = MarkdownParser()
                logger.info(f"Initialized {parser_type} parser (cached)")
            parser_instance = _parsers[parser_type]
        elif parser_type == "json":
            from deepdoc.parser import JsonParser
            if parser_type not in _parsers:
                _parsers[parser_type] = JsonParser()
                logger.info(f"Initialized {parser_type} parser (cached)")
            parser_instance = _parsers[parser_type]
        elif parser_type == "excel":
            from deepdoc.parser import ExcelParser
            if parser_type not in _parsers:
                _parsers[parser_type] = ExcelParser()
                logger.info(f"Initialized {parser_type} parser (cached)")
            parser_instance = _parsers[parser_type]
        elif parser_type == "ppt":
            from deepdoc.parser import PptParser
            if parser_type not in _parsers:
                _parsers[parser_type] = PptParser()
                logger.info(f"Initialized {parser_type} parser (cached)")
            parser_instance = _parsers[parser_type]
        else:
            raise ValueError(f"Unknown parser type: {parser_type}")

        return parser_instance

    except ImportError as e:
        logger.error(f"Failed to import {parser_type} parser: {e}")
        raise


def detect_document_type(filename: str, content: bytes | None = None) -> DocumentType:
    """
    Detect document type from filename and/or content.

    Args:
        filename: Original filename
        content: Optional file content for magic number detection

    Returns:
        Detected DocumentType
    """
    ext = Path(filename).suffix.lower()

    ext_mapping = {
        ".pdf": DocumentType.PDF,
        ".docx": DocumentType.DOCX,
        ".doc": DocumentType.DOCX,
        ".txt": DocumentType.TXT,
        ".html": DocumentType.HTML,
        ".htm": DocumentType.HTML,
        ".md": DocumentType.MARKDOWN,
        ".markdown": DocumentType.MARKDOWN,
        ".json": DocumentType.JSON,
        ".jsonl": DocumentType.JSON,
        ".xlsx": DocumentType.EXCEL,
        ".xls": DocumentType.EXCEL,
        ".csv": DocumentType.CSV,
        ".pptx": DocumentType.PPT,
        ".ppt": DocumentType.PPT,
    }

    if ext in ext_mapping:
        return ext_mapping[ext]

    # Try content-based detection for PDF
    if content and content[:4] == b"%PDF":
        return DocumentType.PDF

    return DocumentType.UNKNOWN


def _map_doc_type_to_parser(doc_type: DocumentType) -> str:
    """Map DocumentType to parser type string."""
    mapping = {
        DocumentType.PDF: "pdf",
        DocumentType.DOCX: "docx",
        DocumentType.TXT: "txt",
        DocumentType.HTML: "html",
        DocumentType.MARKDOWN: "markdown",
        DocumentType.JSON: "json",
        DocumentType.EXCEL: "excel",
        DocumentType.CSV: "excel",  # Excel parser handles CSV
        DocumentType.PPT: "ppt",
    }
    return mapping.get(doc_type, "txt")


class ParserService:
    """
    Service for parsing documents using DeepDoc.

    Provides methods for both synchronous and file-based parsing.
    """

    def __init__(self):
        self.settings = get_settings()
        os.makedirs(self.settings.temp_dir, exist_ok=True)

    def parse_file(
        self,
        file_path: str,
        request: ParseRequest,
    ) -> ParseResponse:
        """
        Parse a document file.

        Args:
            file_path: Path to the file
            request: Parse request with configuration

        Returns:
            ParseResponse with chunks and metadata
        """
        try:
            with open(file_path, "rb") as f:
                content = f.read()
            return self.parse_bytes(content, request)
        except Exception as e:
            logger.exception(f"Failed to parse file {file_path}")
            return ParseResponse(
                document_id=request.document_id,
                success=False,
                error_message=str(e),
            )

    def parse_bytes(
        self,
        content: bytes,
        request: ParseRequest,
    ) -> ParseResponse:
        """
        Parse document from bytes.

        Args:
            content: Document content as bytes
            request: Parse request with configuration

        Returns:
            ParseResponse with chunks and metadata
        """
        import time
        start_time = time.time()

        try:
            logger.info(f"parse_bytes started for {request.document_id}")

            # Detect document type if unknown
            doc_type = request.document_type
            if doc_type == DocumentType.UNKNOWN:
                doc_type = detect_document_type(request.filename, content)

            # Get appropriate parser
            parser_type = _map_doc_type_to_parser(doc_type)

            # For PDF, check if we should use OCR
            if doc_type == DocumentType.PDF and not request.ocr_enabled:
                parser_type = "pdf_plain"

            logger.info(f"Using parser type '{parser_type}' for {request.document_id}")
            parser = _get_parser(parser_type)

            # Parse the document
            logger.info(f"Starting _parse_with_parser for {request.document_id}")
            chunks, page_count, metadata = self._parse_with_parser(
                parser=parser,
                parser_type=parser_type,
                content=content,
                filename=request.filename,
                chunk_size=request.chunk_size,
            )
            logger.info(
                f"_parse_with_parser completed for {request.document_id}: "
                f"{len(chunks)} chunks in {time.time() - start_time:.2f}s"
            )

            # Build response
            parsed_chunks = []
            for i, chunk in enumerate(chunks):
                text = chunk[0] if isinstance(chunk, (list, tuple)) else chunk
                chunk_meta = chunk[1] if isinstance(chunk, (list, tuple)) and len(chunk) > 1 else {}

                # Count tokens
                token_count = num_tokens_from_string(text)

                # Extract page number from metadata or position
                page_num = None
                position = None
                chunk_type = "text"

                if isinstance(chunk_meta, dict):
                    page_num = chunk_meta.get("page_number")
                    position = chunk_meta.get("position")
                    chunk_type = chunk_meta.get("type", "text")
                elif isinstance(chunk_meta, str) and chunk_meta:
                    # Some parsers return position string
                    chunk_type = chunk_meta

                parsed_chunks.append(ParsedChunk(
                    text=text,
                    metadata=ChunkMetadata(
                        page_number=page_num,
                        chunk_index=i,
                        chunk_type=chunk_type,
                        position=position,
                        token_count=token_count,
                    ),
                ))

            response = ParseResponse(
                document_id=request.document_id,
                success=True,
                chunks=parsed_chunks,
                page_count=page_count,
                total_chunks=len(parsed_chunks),
                metadata=metadata,
            )

            elapsed = time.time() - start_time
            logger.info(
                f"parse_bytes completed for {request.document_id}: "
                f"{len(parsed_chunks)} chunks, {elapsed:.2f}s total"
            )
            return response

        except Exception as e:
            elapsed = time.time() - start_time
            logger.exception(
                f"Failed to parse document {request.document_id} after {elapsed:.2f}s"
            )
            return ParseResponse(
                document_id=request.document_id,
                success=False,
                error_message=str(e),
            )

    def _parse_with_parser(
        self,
        parser: Any,
        parser_type: str,
        content: bytes,
        filename: str,
        chunk_size: int,
    ) -> tuple[list, int, dict]:
        """
        Parse content using the specified parser.

        Returns:
            Tuple of (chunks, page_count, metadata)
        """
        page_count = 0
        metadata: dict[str, Any] = {}

        # Create temp file for parsers that need file path
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=Path(filename).suffix,
                dir=self.settings.temp_dir,
            ) as tmp:
                tmp.write(content)
                temp_path = tmp.name

            # Call parser based on type
            if parser_type in ("pdf", "pdf_plain"):
                result = parser(temp_path)
                if isinstance(result, tuple) and len(result) == 2:
                    chunks, tables = result
                    # Convert boxes to simple chunks
                    parsed_chunks = []
                    for box in chunks:
                        if isinstance(box, dict):
                            text = box.get("text", "")
                            if text:
                                parsed_chunks.append([text, {
                                    "page_number": box.get("page_number"),
                                    "position": [
                                        box.get("page_number", 0),
                                        box.get("x0", 0),
                                        box.get("x1", 0),
                                        box.get("top", 0),
                                        box.get("bottom", 0),
                                    ],
                                    "type": box.get("layout_type", "text"),
                                }])
                        else:
                            parsed_chunks.append([str(box), {}])
                    # Use RAGFlow's native naive_merge to group boxes into proper chunks
                    # This handles the case where DeepDoc returns character-level or word-level boxes
                    logger.info(f"PDF parser returned {len(parsed_chunks)} boxes, merging with chunk_size={chunk_size}")

                    # DEBUG: Check what raw boxes look like
                    if parsed_chunks:
                        logger.info(f"DEBUG: First 5 box texts: {[chunk[0][:50] for chunk in parsed_chunks[:5]]}")
                        logger.info(f"DEBUG: First box full text: {repr(parsed_chunks[0][0][:200])}")

                    # CRITICAL FIX: DeepDoc returns character-level boxes. Join them into words first.
                    # naive_merge is designed for sentences/paragraphs, not individual characters.
                    # Join all box texts WITHOUT spaces to form proper words.
                    logger.info(f"Joining {len(parsed_chunks)} character-level boxes into full text")
                    full_text = "".join(chunk[0] for chunk in parsed_chunks if chunk[0])

                    # Now merge the full text into chunks
                    sections_for_merge = [(full_text, "")]

                    # Use RAGFlow's native merging function
                    merged_texts = naive_merge(sections_for_merge, chunk_token_num=chunk_size, delimiter="\n。；！？")

                    # DEBUG: Check what naive_merge returns
                    if merged_texts:
                        logger.info(f"DEBUG: After naive_merge, got {len(merged_texts)} texts")
                        logger.info(f"DEBUG: First merged text preview: {repr(merged_texts[0][:200])}")

                    # Post-process: clean up the text
                    import re
                    cleaned_texts = []
                    for text in merged_texts:
                        if text:
                            # Normalize whitespace: replace multiple spaces/newlines with single space
                            text = re.sub(r'\s+', ' ', text)
                            # Clean up and strip
                            text = text.strip()
                            if text:
                                cleaned_texts.append(text)

                    # Convert back to [text, metadata] format
                    chunks = [[text, {"type": "text"}] for text in cleaned_texts if text and text.strip()]
                    logger.info(f"After merging and cleaning: {len(chunks)} chunks")

                    # DEBUG: Log first 3 chunks to verify text content
                    if chunks:
                        logger.info(f"DEBUG: First chunk text length: {len(chunks[0][0])}")
                        logger.info(f"DEBUG: First chunk preview: {chunks[0][0][:200]}")
                        if len(chunks) > 1:
                            logger.info(f"DEBUG: Second chunk text length: {len(chunks[1][0])}")
                            logger.info(f"DEBUG: Second chunk preview: {chunks[1][0][:200]}")

                    # DEBUG: Check for any empty chunks that slipped through
                    empty_chunks = [i for i, chunk in enumerate(chunks) if not chunk[0] or not chunk[0].strip()]
                    if empty_chunks:
                        logger.error(f"DEBUG: Found {len(empty_chunks)} empty chunks at indices: {empty_chunks[:10]}")

                    # Add tables as separate chunks
                    for table in tables:
                        if isinstance(table, tuple):
                            _, positions = table
                            chunks.append(["[TABLE]", {"type": "table"}])

                # Try to get page count
                try:
                    from pypdf import PdfReader
                    reader = PdfReader(temp_path)
                    page_count = len(reader.pages)
                except Exception:
                    pass

            elif parser_type == "docx":
                sections, tables = parser(temp_path)
                chunks = [[s[0], {"type": "text"}] for s in sections if s[0]]
                for table in tables:
                    chunks.append([table, {"type": "table"}])

            elif parser_type == "txt":
                chunks = parser(temp_path, chunk_token_num=chunk_size)

            elif parser_type == "html":
                chunks = parser(temp_path, chunk_token_num=chunk_size)

            elif parser_type == "markdown":
                chunks = parser(temp_path, chunk_token_num=chunk_size)

            elif parser_type == "json":
                chunks = parser(content)

            elif parser_type == "excel":
                chunks = parser(temp_path)
                chunks = [[c, {"type": "table"}] for c in chunks]

            elif parser_type == "ppt":
                chunks = parser(temp_path, 0, 10000)
                page_count = len(chunks)

            else:
                # Fallback: treat as text
                encoding = find_codec(content)
                text = content.decode(encoding, errors="ignore")
                chunks = [[text, {}]]

            return chunks, page_count, metadata

        finally:
            # Clean up temp file
            if temp_path and os.path.exists(temp_path):
                try:
                    os.unlink(temp_path)
                except Exception:
                    pass


def clear_parser_cache() -> None:
    """
    Clear the cached parser instances.

    This can be called to free up memory after parsing operations.
    Note: This will cause parsers to be reloaded on next use.
    """
    global _parsers
    _parsers.clear()
    logger.info("Cleared parser cache")


# Singleton instance
_service: ParserService | None = None


def get_parser_service() -> ParserService:
    """Get the parser service singleton."""
    global _service
    if _service is None:
        _service = ParserService()
    return _service
