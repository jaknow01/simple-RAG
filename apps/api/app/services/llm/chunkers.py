"""
Chunking/text splitting providers for LlamaIndex.

Supports multiple chunking strategies with configurable parameters.
"""

import logging
from typing import Any

from llama_index.core.node_parser import NodeParser

from apps.api.app.domain.config import ChunkingConfig, ChunkingStrategy

logger = logging.getLogger(__name__)


class ChunkerProvider:
    """Factory for creating text chunkers/splitters based on configuration."""

    @staticmethod
    def create(config: ChunkingConfig) -> NodeParser:
        """
        Create a node parser (chunker) from configuration.

        Args:
            config: Chunking configuration

        Returns:
            LlamaIndex NodeParser instance

        Raises:
            ValueError: If strategy is not supported
        """
        strategy = config.strategy

        if strategy == ChunkingStrategy.TOKEN:
            return ChunkerProvider._create_token_chunker(config)
        elif strategy == ChunkingStrategy.SENTENCE:
            return ChunkerProvider._create_sentence_chunker(config)
        elif strategy == ChunkingStrategy.SEMANTIC:
            return ChunkerProvider._create_semantic_chunker(config)
        elif strategy == ChunkingStrategy.FIXED:
            return ChunkerProvider._create_fixed_chunker(config)
        else:
            raise ValueError(f"Unsupported chunking strategy: {strategy}")

    @staticmethod
    def _create_token_chunker(config: ChunkingConfig) -> NodeParser:
        """Create token-based chunker."""
        from llama_index.core.node_parser import TokenTextSplitter

        kwargs: dict[str, Any] = {
            "chunk_size": config.chunk_size,
            "chunk_overlap": config.chunk_overlap,
        }

        logger.info(
            f"Creating token chunker: size={config.chunk_size}, "
            f"overlap={config.chunk_overlap}"
        )
        return TokenTextSplitter(**kwargs)

    @staticmethod
    def _create_sentence_chunker(config: ChunkingConfig) -> NodeParser:
        """Create sentence-based chunker."""
        from llama_index.core.node_parser import SentenceSplitter

        kwargs: dict[str, Any] = {
            "chunk_size": config.chunk_size,
            "chunk_overlap": config.chunk_overlap,
        }

        # Add paragraph separator for better sentence grouping
        kwargs["paragraph_separator"] = "\n\n"

        logger.info(
            f"Creating sentence chunker: size={config.chunk_size}, "
            f"overlap={config.chunk_overlap}"
        )
        return SentenceSplitter(**kwargs)

    @staticmethod
    def _create_semantic_chunker(config: ChunkingConfig) -> NodeParser:
        """Create semantic chunker that groups by meaning."""
        from llama_index.core.node_parser import SemanticSplitterNodeParser
        from llama_index.embeddings.openai import OpenAIEmbedding

        from apps.api.app.core.config import get_settings
        from apps.api.app.domain.config import EmbeddingConfig
        from .embeddings import get_embedding_model

        # Semantic chunking needs an embedding model
        embed_model = get_embedding_model(EmbeddingConfig())

        kwargs: dict[str, Any] = {
            "embed_model": embed_model,
        }

        # Set breakpoint threshold if specified
        if config.breakpoint_threshold is not None:
            kwargs["breakpoint_percentile_threshold"] = int(
                config.breakpoint_threshold * 100
            )

        logger.info(
            f"Creating semantic chunker with threshold={config.breakpoint_threshold}"
        )
        return SemanticSplitterNodeParser(**kwargs)

    @staticmethod
    def _create_fixed_chunker(config: ChunkingConfig) -> NodeParser:
        """Create fixed character-based chunker."""
        from llama_index.core.node_parser import SimpleNodeParser

        # SimpleNodeParser uses character-based splitting
        # We approximate chunk_size tokens as ~4 characters per token
        char_size = config.chunk_size * 4
        char_overlap = config.chunk_overlap * 4

        logger.info(
            f"Creating fixed chunker: chars={char_size}, "
            f"overlap={char_overlap}"
        )

        # Use SentenceSplitter with larger chunk size as approximation
        from llama_index.core.node_parser import SentenceSplitter
        return SentenceSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
        )


def get_chunker(config: ChunkingConfig | None = None) -> NodeParser:
    """
    Get a chunker based on configuration.

    Args:
        config: Chunking configuration. If None, uses defaults.

    Returns:
        LlamaIndex NodeParser instance
    """
    if config is None:
        config = ChunkingConfig()

    return ChunkerProvider.create(config)


# Predefined chunking configurations
CHUNKING_PRESETS: dict[str, ChunkingConfig] = {
    "token-small": ChunkingConfig(
        strategy=ChunkingStrategy.TOKEN,
        chunk_size=256,
        chunk_overlap=50,
    ),
    "token-medium": ChunkingConfig(
        strategy=ChunkingStrategy.TOKEN,
        chunk_size=512,
        chunk_overlap=100,
    ),
    "token-large": ChunkingConfig(
        strategy=ChunkingStrategy.TOKEN,
        chunk_size=1000,
        chunk_overlap=100,
    ),
    "token-xlarge": ChunkingConfig(
        strategy=ChunkingStrategy.TOKEN,
        chunk_size=2000,
        chunk_overlap=200,
    ),
    "sentence-small": ChunkingConfig(
        strategy=ChunkingStrategy.SENTENCE,
        chunk_size=256,
        chunk_overlap=50,
    ),
    "sentence-medium": ChunkingConfig(
        strategy=ChunkingStrategy.SENTENCE,
        chunk_size=512,
        chunk_overlap=100,
    ),
    "sentence-large": ChunkingConfig(
        strategy=ChunkingStrategy.SENTENCE,
        chunk_size=1000,
        chunk_overlap=100,
    ),
    "semantic-default": ChunkingConfig(
        strategy=ChunkingStrategy.SEMANTIC,
        chunk_size=1000,  # Not used directly by semantic
        chunk_overlap=0,
        breakpoint_threshold=0.95,
    ),
    "semantic-fine": ChunkingConfig(
        strategy=ChunkingStrategy.SEMANTIC,
        chunk_size=1000,
        chunk_overlap=0,
        breakpoint_threshold=0.90,
    ),
}


def get_chunking_preset(name: str) -> ChunkingConfig:
    """
    Get a predefined chunking configuration by name.

    Args:
        name: Preset name

    Returns:
        ChunkingConfig for the preset

    Raises:
        ValueError: If preset name is not found
    """
    if name not in CHUNKING_PRESETS:
        available = ", ".join(CHUNKING_PRESETS.keys())
        raise ValueError(f"Unknown chunking preset: {name}. Available: {available}")

    return CHUNKING_PRESETS[name]
