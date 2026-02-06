"""
Embedding model providers for LlamaIndex.

Supports multiple embedding providers with configurable parameters.
"""

import logging
from enum import Enum
from typing import Any

from llama_index.core.embeddings import BaseEmbedding

from apps.api.app.core.config import get_settings
from apps.api.app.domain.config import EmbeddingConfig, EmbeddingProvider

logger = logging.getLogger(__name__)


class EmbeddingModelFactory:
    """Factory for creating embedding models based on configuration."""

    @staticmethod
    def create(config: EmbeddingConfig) -> BaseEmbedding:
        """
        Create an embedding model from configuration.

        Args:
            config: Embedding configuration

        Returns:
            LlamaIndex embedding model

        Raises:
            ValueError: If provider is not supported
        """
        provider = config.provider

        if provider == EmbeddingProvider.OPENAI:
            return EmbeddingModelFactory._create_openai(config)
        elif provider == EmbeddingProvider.GOOGLE:
            return EmbeddingModelFactory._create_google(config)
        elif provider == EmbeddingProvider.HUGGINGFACE:
            return EmbeddingModelFactory._create_huggingface(config)
        elif provider == EmbeddingProvider.LOCAL:
            return EmbeddingModelFactory._create_local(config)
        else:
            raise ValueError(f"Unsupported embedding provider: {provider}")

    @staticmethod
    def _create_openai(config: EmbeddingConfig) -> BaseEmbedding:
        """Create OpenAI embedding model."""
        from llama_index.embeddings.openai import OpenAIEmbedding

        settings = get_settings()

        kwargs: dict[str, Any] = {
            "model": config.model_name,
            "api_key": settings.openai_api_key,
        }

        # Add dimensions if specified (for text-embedding-3-* models)
        if config.dimensions:
            kwargs["dimensions"] = config.dimensions

        logger.info(f"Creating OpenAI embedding model: {config.model_name}")
        return OpenAIEmbedding(**kwargs)

    @staticmethod
    def _create_google(config: EmbeddingConfig) -> BaseEmbedding:
        """Create Google (Gemini) embedding model."""
        from llama_index.embeddings.gemini import GeminiEmbedding

        settings = get_settings()

        if not settings.google_api_key:
            raise ValueError(
                "Google API key not configured. Set GOOGLE_API_KEY environment variable."
            )

        kwargs: dict[str, Any] = {
            "model_name": config.model_name,
            "api_key": settings.google_api_key,
        }

        # Add task type if needed for Google embeddings
        # task_type options: retrieval_query, retrieval_document, semantic_similarity, classification, clustering
        # Default is retrieval_document for indexing

        logger.info(f"Creating Google embedding model: {config.model_name}")
        return GeminiEmbedding(**kwargs)

    @staticmethod
    def _create_huggingface(config: EmbeddingConfig) -> BaseEmbedding:
        """Create HuggingFace embedding model."""
        from llama_index.embeddings.huggingface import HuggingFaceEmbedding

        kwargs: dict[str, Any] = {
            "model_name": config.model_name,
        }

        # Set device if needed
        settings = get_settings()
        if settings.openai_api_key:  # Proxy for checking if we should use GPU
            import torch
            if torch.cuda.is_available():
                kwargs["device"] = "cuda"

        logger.info(f"Creating HuggingFace embedding model: {config.model_name}")
        return HuggingFaceEmbedding(**kwargs)

    @staticmethod
    def _create_local(config: EmbeddingConfig) -> BaseEmbedding:
        """Create local embedding model (using Ollama)."""
        try:
            from llama_index.embeddings.ollama import OllamaEmbedding
        except ImportError:
            raise ImportError(
                "llama-index-embeddings-ollama is required for local models. "
                "Install with: pip install llama-index-embeddings-ollama"
            )

        # Use ollama_url from config, with fallback to environment variable
        import os
        ollama_url = config.ollama_url or os.getenv("OLLAMA_URL", "http://localhost:11434")

        if not ollama_url:
            raise ValueError(
                "Ollama URL not configured. Provide ollama_url in config or set OLLAMA_URL environment variable."
            )

        kwargs: dict[str, Any] = {
            "model_name": config.model_name,
            "base_url": ollama_url,
        }

        logger.info(f"Creating local embedding model via Ollama at {ollama_url}: {config.model_name}")
        return OllamaEmbedding(**kwargs)


def get_embedding_model(config: EmbeddingConfig | None = None) -> BaseEmbedding:
    """
    Get an embedding model based on configuration.

    Args:
        config: Embedding configuration. If None, uses defaults.

    Returns:
        LlamaIndex embedding model
    """
    if config is None:
        config = EmbeddingConfig()

    return EmbeddingModelFactory.create(config)


# Predefined embedding configurations
EMBEDDING_PRESETS: dict[str, EmbeddingConfig] = {
    # OpenAI embeddings
    "openai-small": EmbeddingConfig(
        provider=EmbeddingProvider.OPENAI,
        model_name="text-embedding-3-small",
        dimensions=1536,
    ),
    "openai-large": EmbeddingConfig(
        provider=EmbeddingProvider.OPENAI,
        model_name="text-embedding-3-large",
        dimensions=3072,
    ),
    "openai-ada": EmbeddingConfig(
        provider=EmbeddingProvider.OPENAI,
        model_name="text-embedding-ada-002",
        dimensions=1536,
    ),
    # Google (Gemini) embeddings
    "google-embedding-001": EmbeddingConfig(
        provider=EmbeddingProvider.GOOGLE,
        model_name="models/embedding-001",
        dimensions=768,
    ),
    "google-text-embedding-004": EmbeddingConfig(
        provider=EmbeddingProvider.GOOGLE,
        model_name="models/text-embedding-004",
        dimensions=768,
    ),
    # HuggingFace embeddings
    "bge-small": EmbeddingConfig(
        provider=EmbeddingProvider.HUGGINGFACE,
        model_name="BAAI/bge-small-en-v1.5",
        dimensions=384,
    ),
    "bge-base": EmbeddingConfig(
        provider=EmbeddingProvider.HUGGINGFACE,
        model_name="BAAI/bge-base-en-v1.5",
        dimensions=768,
    ),
    "bge-large": EmbeddingConfig(
        provider=EmbeddingProvider.HUGGINGFACE,
        model_name="BAAI/bge-large-en-v1.5",
        dimensions=1024,
    ),
    "e5-small": EmbeddingConfig(
        provider=EmbeddingProvider.HUGGINGFACE,
        model_name="intfloat/e5-small-v2",
        dimensions=384,
    ),
    "e5-base": EmbeddingConfig(
        provider=EmbeddingProvider.HUGGINGFACE,
        model_name="intfloat/e5-base-v2",
        dimensions=768,
    ),
    "e5-large": EmbeddingConfig(
        provider=EmbeddingProvider.HUGGINGFACE,
        model_name="intfloat/e5-large-v2",
        dimensions=1024,
    ),
}


def get_embedding_preset(name: str) -> EmbeddingConfig:
    """
    Get a predefined embedding configuration by name.

    Args:
        name: Preset name

    Returns:
        EmbeddingConfig for the preset

    Raises:
        ValueError: If preset name is not found
    """
    if name not in EMBEDDING_PRESETS:
        available = ", ".join(EMBEDDING_PRESETS.keys())
        raise ValueError(f"Unknown embedding preset: {name}. Available: {available}")

    return EMBEDDING_PRESETS[name]
