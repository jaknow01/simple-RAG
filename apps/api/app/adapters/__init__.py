# External service adapters (vector stores, parsers, etc.)
"""Adapters for external services like vector stores and parsers."""

from .parser import (
    ChunkMetadata,
    DocumentType,
    ParsedChunk,
    ParseResult,
    ParserAdapter,
    get_parser_adapter,
)
from .vector_store import (
    QdrantAdapter,
    SearchResult,
    VectorDocument,
    VectorStoreAdapter,
    get_vector_store,
)

__all__ = [
    # Parser
    "ChunkMetadata",
    "DocumentType",
    "ParsedChunk",
    "ParseResult",
    "ParserAdapter",
    "get_parser_adapter",
    # Vector Store
    "QdrantAdapter",
    "SearchResult",
    "VectorDocument",
    "VectorStoreAdapter",
    "get_vector_store",
]
