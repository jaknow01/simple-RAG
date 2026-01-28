"""
Vector store factory for creating vector store instances.
"""

import logging
from typing import Any

from llama_index.core.vector_stores.types import VectorStore

from .base import VectorStoreConfig, VectorStoreProvider, VectorStoreType
from .qdrant import QdrantVectorStore

logger = logging.getLogger(__name__)


class VectorStoreFactory:
    """Factory for creating vector store providers and instances."""

    _providers: dict[VectorStoreType, type[VectorStoreProvider]] = {
        VectorStoreType.QDRANT: QdrantVectorStore,
    }

    @classmethod
    def register_provider(
        cls,
        store_type: VectorStoreType,
        provider_class: type[VectorStoreProvider],
    ) -> None:
        """
        Register a new vector store provider.

        Args:
            store_type: Type identifier for the store
            provider_class: Provider class to register
        """
        cls._providers[store_type] = provider_class
        logger.info(f"Registered vector store provider: {store_type}")

    @classmethod
    def get_provider(cls, store_type: VectorStoreType) -> VectorStoreProvider:
        """
        Get a vector store provider instance.

        Args:
            store_type: Type of vector store

        Returns:
            VectorStoreProvider instance

        Raises:
            ValueError: If store type is not supported
        """
        provider_class = cls._providers.get(store_type)

        if provider_class is None:
            available = ", ".join(t.value for t in cls._providers.keys())
            raise ValueError(
                f"Unsupported vector store type: {store_type}. "
                f"Available: {available}"
            )

        return provider_class()

    @classmethod
    def get_vector_store(cls, config: VectorStoreConfig) -> VectorStore:
        """
        Get a LlamaIndex vector store instance.

        Args:
            config: Vector store configuration

        Returns:
            LlamaIndex VectorStore instance
        """
        provider = cls.get_provider(config.store_type)
        return provider.get_vector_store(config)

    @classmethod
    async def create_collection(
        cls,
        config: VectorStoreConfig,
        recreate: bool = False,
    ) -> None:
        """
        Create a collection in the vector store.

        Args:
            config: Vector store configuration
            recreate: Whether to drop and recreate if exists
        """
        provider = cls.get_provider(config.store_type)
        await provider.create_collection(config, recreate)

    @classmethod
    async def delete_collection(cls, config: VectorStoreConfig) -> None:
        """
        Delete a collection from the vector store.

        Args:
            config: Vector store configuration
        """
        provider = cls.get_provider(config.store_type)
        await provider.delete_collection(config)

    @classmethod
    async def collection_exists(cls, config: VectorStoreConfig) -> bool:
        """
        Check if a collection exists.

        Args:
            config: Vector store configuration

        Returns:
            True if collection exists
        """
        provider = cls.get_provider(config.store_type)
        return await provider.collection_exists(config)

    @classmethod
    async def get_collection_stats(
        cls, config: VectorStoreConfig
    ) -> dict[str, Any]:
        """
        Get statistics about a collection.

        Args:
            config: Vector store configuration

        Returns:
            Dictionary with collection statistics
        """
        provider = cls.get_provider(config.store_type)
        return await provider.get_collection_stats(config)


def get_vector_store(config: VectorStoreConfig) -> VectorStore:
    """
    Convenience function to get a vector store.

    Args:
        config: Vector store configuration

    Returns:
        LlamaIndex VectorStore instance
    """
    return VectorStoreFactory.get_vector_store(config)


def create_vector_store_config(
    collection_name: str,
    store_type: VectorStoreType = VectorStoreType.QDRANT,
    vector_size: int = 1536,
    enable_hybrid: bool = True,
    **kwargs: Any,
) -> VectorStoreConfig:
    """
    Create a vector store configuration with sensible defaults.

    Args:
        collection_name: Name of the collection
        store_type: Type of vector store
        vector_size: Dimension of vectors
        enable_hybrid: Whether to enable hybrid search
        **kwargs: Additional configuration options

    Returns:
        VectorStoreConfig instance
    """
    from apps.api.app.core.config import get_settings

    settings = get_settings()

    return VectorStoreConfig(
        store_type=store_type,
        collection_name=collection_name,
        host=settings.qdrant_host,
        port=settings.qdrant_http_port,
        api_key=settings.qdrant_api_key,
        vector_size=vector_size,
        enable_sparse=enable_hybrid,
        **kwargs,
    )
