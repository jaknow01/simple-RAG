"""
Base classes and types for vector store abstraction.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from llama_index.core.schema import BaseNode
from llama_index.core.vector_stores.types import VectorStore


class VectorStoreType(str, Enum):
    """Supported vector store types."""

    QDRANT = "qdrant"
    POSTGRES = "postgres"
    CHROMA = "chroma"
    MILVUS = "milvus"
    PINECONE = "pinecone"
    WEAVIATE = "weaviate"
    IN_MEMORY = "in_memory"


@dataclass
class VectorStoreConfig:
    """Configuration for vector store connections."""

    store_type: VectorStoreType = VectorStoreType.QDRANT
    collection_name: str = ""

    # Connection settings (provider-specific)
    host: str = "localhost"
    port: int = 6333
    api_key: str | None = None
    url: str | None = None

    # Vector settings
    vector_size: int = 1536
    distance_metric: str = "cosine"  # cosine, euclidean, dot_product

    # Hybrid search settings
    enable_sparse: bool = True
    sparse_vector_name: str = "text-sparse-new"  # Match LlamaIndex default
    dense_vector_name: str = "text-dense"  # Match LlamaIndex default

    # Additional settings
    extra_params: dict[str, Any] = field(default_factory=dict)


class VectorStoreProvider(ABC):
    """Abstract base class for vector store providers."""

    @abstractmethod
    def get_vector_store(self, config: VectorStoreConfig) -> VectorStore:
        """
        Get a LlamaIndex vector store instance.

        Args:
            config: Vector store configuration

        Returns:
            LlamaIndex VectorStore instance
        """
        pass

    @abstractmethod
    async def create_collection(
        self,
        config: VectorStoreConfig,
        recreate: bool = False,
    ) -> None:
        """
        Create a collection in the vector store.

        Args:
            config: Vector store configuration
            recreate: Whether to drop and recreate if exists
        """
        pass

    @abstractmethod
    async def delete_collection(self, config: VectorStoreConfig) -> None:
        """
        Delete a collection from the vector store.

        Args:
            config: Vector store configuration
        """
        pass

    @abstractmethod
    async def collection_exists(self, config: VectorStoreConfig) -> bool:
        """
        Check if a collection exists.

        Args:
            config: Vector store configuration

        Returns:
            True if collection exists
        """
        pass

    @abstractmethod
    async def get_collection_stats(
        self, config: VectorStoreConfig
    ) -> dict[str, Any]:
        """
        Get statistics about a collection.

        Args:
            config: Vector store configuration

        Returns:
            Dictionary with collection statistics
        """
        pass
