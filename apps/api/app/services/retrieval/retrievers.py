"""
Retriever providers for RAG.

Supports dense (vector), sparse (BM25), and hybrid retrieval.
"""

import logging
from typing import Any, List

from llama_index.core import VectorStoreIndex
from llama_index.core.retrievers import BaseRetriever, VectorIndexRetriever
from llama_index.core.schema import NodeWithScore, QueryBundle

from apps.api.app.domain.config import RetrievalConfig, RetrievalMode

logger = logging.getLogger(__name__)


class RetrieverFactory:
    """Factory for creating retrievers based on configuration."""

    @staticmethod
    def create_from_index(
        index: VectorStoreIndex,
        config: RetrievalConfig,
    ) -> BaseRetriever:
        """
        Create a retriever from an existing index.

        Args:
            index: LlamaIndex VectorStoreIndex
            config: Retrieval configuration

        Returns:
            BaseRetriever instance
        """
        mode = config.mode

        if mode == RetrievalMode.DENSE:
            return RetrieverFactory._create_dense_retriever(index, config)
        elif mode == RetrievalMode.SPARSE:
            return RetrieverFactory._create_sparse_retriever(index, config)
        elif mode == RetrievalMode.HYBRID:
            return RetrieverFactory._create_hybrid_retriever(index, config)
        else:
            raise ValueError(f"Unsupported retrieval mode: {mode}")

    @staticmethod
    def _create_dense_retriever(
        index: VectorStoreIndex,
        config: RetrievalConfig,
    ) -> BaseRetriever:
        """Create a dense (vector) retriever."""
        logger.info(f"Creating dense retriever with top_k={config.top_k}")

        return index.as_retriever(
            similarity_top_k=config.top_k,
        )

    @staticmethod
    def _create_sparse_retriever(
        index: VectorStoreIndex,
        config: RetrievalConfig,
    ) -> BaseRetriever:
        """Create a sparse (BM25) retriever."""
        try:
            from llama_index.retrievers.bm25 import BM25Retriever
        except ImportError:
            raise ImportError(
                "llama-index-retrievers-bm25 is required for BM25 retrieval. "
                "Install with: pip install llama-index-retrievers-bm25"
            )

        logger.info(f"Creating BM25 retriever with top_k={config.top_k}")

        # Get nodes from the index's docstore
        nodes = list(index.docstore.docs.values())

        return BM25Retriever.from_defaults(
            nodes=nodes,
            similarity_top_k=config.top_k,
        )

    @staticmethod
    def _create_hybrid_retriever(
        index: VectorStoreIndex,
        config: RetrievalConfig,
    ) -> BaseRetriever:
        """Create a hybrid retriever combining dense and sparse."""
        from .fusion import RRFRetriever

        # Create both retrievers
        dense_retriever = RetrieverFactory._create_dense_retriever(index, config)

        try:
            sparse_retriever = RetrieverFactory._create_sparse_retriever(index, config)
        except ImportError:
            logger.warning("BM25 not available, using dense-only retrieval")
            return dense_retriever

        logger.info(
            f"Creating hybrid retriever with top_k={config.top_k}, "
            f"alpha={config.alpha}"
        )

        return RRFRetriever(
            retrievers=[dense_retriever, sparse_retriever],
            weights=[config.alpha, 1 - config.alpha],
            top_k=config.top_k,
        )


def get_dense_retriever(
    index: VectorStoreIndex,
    top_k: int = 5,
) -> BaseRetriever:
    """
    Get a dense (vector similarity) retriever.

    Args:
        index: LlamaIndex VectorStoreIndex
        top_k: Number of results to return

    Returns:
        Dense retriever instance
    """
    config = RetrievalConfig(mode=RetrievalMode.DENSE, top_k=top_k)
    return RetrieverFactory.create_from_index(index, config)


def get_sparse_retriever(
    index: VectorStoreIndex,
    top_k: int = 5,
) -> BaseRetriever:
    """
    Get a sparse (BM25) retriever.

    Args:
        index: LlamaIndex VectorStoreIndex
        top_k: Number of results to return

    Returns:
        BM25 retriever instance
    """
    config = RetrievalConfig(mode=RetrievalMode.SPARSE, top_k=top_k)
    return RetrieverFactory.create_from_index(index, config)


def get_hybrid_retriever(
    index: VectorStoreIndex,
    top_k: int = 5,
    alpha: float = 0.5,
) -> BaseRetriever:
    """
    Get a hybrid retriever combining dense and sparse.

    Args:
        index: LlamaIndex VectorStoreIndex
        top_k: Number of results to return
        alpha: Weight for dense vs sparse (1.0 = pure dense, 0.0 = pure sparse)

    Returns:
        Hybrid retriever instance
    """
    config = RetrievalConfig(
        mode=RetrievalMode.HYBRID,
        top_k=top_k,
        alpha=alpha,
    )
    return RetrieverFactory.create_from_index(index, config)
