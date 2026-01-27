# External service adapters (vector stores, parsers, etc.)
"""Adapters for external services like vector stores and parsers."""

from .vector_store import (
    QdrantAdapter,
    SearchResult,
    VectorDocument,
    VectorStoreAdapter,
    get_vector_store,
)

__all__ = [
    "QdrantAdapter",
    "SearchResult",
    "VectorDocument",
    "VectorStoreAdapter",
    "get_vector_store",
]
