"""
Reranker providers for improving retrieval quality.

Supports Cohere reranking and other reranking strategies.
"""

import logging
import os
from typing import Any, List

from llama_index.core.postprocessor.types import BaseNodePostprocessor
from llama_index.core.schema import NodeWithScore, QueryBundle

from apps.api.app.domain.config import RetrievalConfig

logger = logging.getLogger(__name__)


class RerankerFactory:
    """Factory for creating rerankers."""

    @staticmethod
    def create(
        reranker_type: str = "cohere",
        model: str | None = None,
        top_n: int | None = None,
    ) -> BaseNodePostprocessor:
        """
        Create a reranker.

        Args:
            reranker_type: Type of reranker (cohere, cross_encoder, etc.)
            model: Model name for the reranker
            top_n: Number of results to return after reranking

        Returns:
            BaseNodePostprocessor instance

        Raises:
            ValueError: If reranker type is not supported
        """
        reranker_type = reranker_type.lower()

        if reranker_type == "cohere":
            return RerankerFactory._create_cohere_reranker(model, top_n)
        elif reranker_type == "cross_encoder":
            return RerankerFactory._create_cross_encoder_reranker(model, top_n)
        elif reranker_type == "llm":
            return RerankerFactory._create_llm_reranker(model, top_n)
        elif reranker_type == "none" or reranker_type == "identity":
            return IdentityReranker()
        else:
            raise ValueError(f"Unsupported reranker type: {reranker_type}")

    @staticmethod
    def _create_cohere_reranker(
        model: str | None,
        top_n: int | None,
    ) -> BaseNodePostprocessor:
        """Create Cohere reranker."""
        try:
            from llama_index.postprocessor.cohere_rerank import CohereRerank
        except ImportError:
            raise ImportError(
                "llama-index-postprocessor-cohere-rerank is required. "
                "Install with: pip install llama-index-postprocessor-cohere-rerank"
            )

        api_key = os.getenv("COHERE_API_KEY")
        if not api_key:
            raise ValueError("COHERE_API_KEY environment variable not set")

        kwargs: dict[str, Any] = {
            "api_key": api_key,
        }

        if model:
            kwargs["model"] = model
        else:
            kwargs["model"] = "rerank-english-v3.0"

        if top_n:
            kwargs["top_n"] = top_n

        logger.info(f"Creating Cohere reranker with model={kwargs.get('model')}")
        return CohereRerank(**kwargs)

    @staticmethod
    def _create_cross_encoder_reranker(
        model: str | None,
        top_n: int | None,
    ) -> BaseNodePostprocessor:
        """Create cross-encoder reranker using sentence-transformers."""
        try:
            from llama_index.core.postprocessor import SentenceTransformerRerank
        except ImportError:
            raise ImportError(
                "sentence-transformers is required for cross-encoder reranking"
            )

        model_name = model or "cross-encoder/ms-marco-MiniLM-L-6-v2"

        kwargs: dict[str, Any] = {
            "model": model_name,
        }

        if top_n:
            kwargs["top_n"] = top_n

        logger.info(f"Creating cross-encoder reranker with model={model_name}")
        return SentenceTransformerRerank(**kwargs)

    @staticmethod
    def _create_llm_reranker(
        model: str | None,
        top_n: int | None,
    ) -> BaseNodePostprocessor:
        """Create LLM-based reranker."""
        from llama_index.core.postprocessor import LLMRerank

        from apps.api.app.domain.config import LLMConfig
        from apps.api.app.services.llm import get_llm

        llm_config = LLMConfig(model_name=model) if model else LLMConfig()
        llm = get_llm(llm_config)

        kwargs: dict[str, Any] = {
            "llm": llm,
        }

        if top_n:
            kwargs["top_n"] = top_n

        logger.info(f"Creating LLM reranker with model={llm_config.model_name}")
        return LLMRerank(**kwargs)


class IdentityReranker(BaseNodePostprocessor):
    """A no-op reranker that returns nodes unchanged."""

    def _postprocess_nodes(
        self,
        nodes: List[NodeWithScore],
        query_bundle: QueryBundle | None = None,
    ) -> List[NodeWithScore]:
        """Return nodes unchanged."""
        return nodes


def get_reranker(
    config: RetrievalConfig | None = None,
) -> BaseNodePostprocessor | None:
    """
    Get a reranker based on configuration.

    Args:
        config: Retrieval configuration

    Returns:
        Reranker instance, or None if reranking is disabled
    """
    if config is None:
        return None

    if not config.enable_rerank:
        return None

    reranker_model = config.rerank_model or "cohere"
    top_n = config.rerank_top_n

    # Determine reranker type from model name
    if "cohere" in reranker_model.lower() or reranker_model.startswith("rerank"):
        reranker_type = "cohere"
        model = reranker_model if reranker_model != "cohere" else None
    elif "cross-encoder" in reranker_model.lower():
        reranker_type = "cross_encoder"
        model = reranker_model
    elif "gpt" in reranker_model.lower() or "claude" in reranker_model.lower():
        reranker_type = "llm"
        model = reranker_model
    else:
        # Assume it's a model name for cross-encoder
        reranker_type = "cross_encoder"
        model = reranker_model

    return RerankerFactory.create(reranker_type, model, top_n)


# Predefined reranker configurations
RERANKER_PRESETS: dict[str, dict[str, Any]] = {
    "cohere-english": {
        "type": "cohere",
        "model": "rerank-english-v3.0",
    },
    "cohere-multilingual": {
        "type": "cohere",
        "model": "rerank-multilingual-v3.0",
    },
    "cross-encoder-small": {
        "type": "cross_encoder",
        "model": "cross-encoder/ms-marco-MiniLM-L-6-v2",
    },
    "cross-encoder-large": {
        "type": "cross_encoder",
        "model": "cross-encoder/ms-marco-MiniLM-L-12-v2",
    },
}


def get_reranker_preset(
    name: str,
    top_n: int | None = None,
) -> BaseNodePostprocessor:
    """
    Get a reranker from preset configuration.

    Args:
        name: Preset name
        top_n: Override top_n parameter

    Returns:
        Reranker instance
    """
    if name not in RERANKER_PRESETS:
        available = ", ".join(RERANKER_PRESETS.keys())
        raise ValueError(f"Unknown reranker preset: {name}. Available: {available}")

    preset = RERANKER_PRESETS[name]
    return RerankerFactory.create(
        reranker_type=preset["type"],
        model=preset.get("model"),
        top_n=top_n,
    )
