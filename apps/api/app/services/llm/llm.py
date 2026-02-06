"""
LLM providers for LlamaIndex.

Supports multiple LLM providers with configurable parameters.
"""

import logging
from typing import Any, Literal

from llama_index.core.llms import LLM

from apps.api.app.core.config import get_settings
from apps.api.app.domain.config import LLMConfig

logger = logging.getLogger(__name__)


class LLMProvider:
    """Factory for creating LLM instances based on configuration."""

    @staticmethod
    def create(config: LLMConfig) -> LLM:
        """
        Create an LLM from configuration.

        Args:
            config: LLM configuration

        Returns:
            LlamaIndex LLM instance

        Raises:
            ValueError: If provider is not supported
        """
        provider = config.provider

        if provider == "openai":
            return LLMProvider._create_openai(config)
        elif provider == "google":
            return LLMProvider._create_google(config)
        elif provider == "anthropic":
            return LLMProvider._create_anthropic(config)
        elif provider == "local":
            return LLMProvider._create_local(config)
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")

    @staticmethod
    def _create_openai(config: LLMConfig) -> LLM:
        """Create OpenAI LLM."""
        from llama_index.llms.openai import OpenAI

        settings = get_settings()

        kwargs: dict[str, Any] = {
            "model": config.model_name,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "api_key": settings.openai_api_key,
        }

        logger.info(f"Creating OpenAI LLM: {config.model_name}")
        return OpenAI(**kwargs)

    @staticmethod
    def _create_google(config: LLMConfig) -> LLM:
        """Create Google (Gemini) LLM."""
        try:
            from llama_index.llms.gemini import Gemini
        except ImportError:
            raise ImportError(
                "llama-index-llms-gemini is required for Google models. "
                "Install with: pip install llama-index-llms-gemini"
            )

        settings = get_settings()

        if not settings.google_api_key:
            raise ValueError(
                "Google API key not configured. Set GOOGLE_API_KEY environment variable."
            )

        kwargs: dict[str, Any] = {
            "model": config.model_name,
            "temperature": config.temperature,
            "api_key": settings.google_api_key,
        }

        # Note: Gemini doesn't use max_tokens in the same way, it uses max_output_tokens
        # LlamaIndex should handle this mapping

        logger.info(f"Creating Google Gemini LLM: {config.model_name}")
        return Gemini(**kwargs)

    @staticmethod
    def _create_anthropic(config: LLMConfig) -> LLM:
        """Create Anthropic LLM."""
        try:
            from llama_index.llms.anthropic import Anthropic
        except ImportError:
            raise ImportError(
                "llama-index-llms-anthropic is required for Anthropic models. "
                "Install with: pip install llama-index-llms-anthropic"
            )

        import os
        api_key = os.getenv("ANTHROPIC_API_KEY")

        kwargs: dict[str, Any] = {
            "model": config.model_name,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
        }

        if api_key:
            kwargs["api_key"] = api_key

        logger.info(f"Creating Anthropic LLM: {config.model_name}")
        return Anthropic(**kwargs)

    @staticmethod
    def _create_local(config: LLMConfig) -> LLM:
        """Create local LLM (using Ollama or similar)."""
        try:
            from llama_index.llms.ollama import Ollama
        except ImportError:
            raise ImportError(
                "llama-index-llms-ollama is required for local models. "
                "Install with: pip install llama-index-llms-ollama"
            )

        # Use ollama_url from config, with fallback to environment variable
        import os
        ollama_url = config.ollama_url or os.getenv("OLLAMA_URL", "http://localhost:11434")

        if not ollama_url:
            raise ValueError(
                "Ollama URL not configured. Provide ollama_url in config or set OLLAMA_URL environment variable."
            )

        kwargs: dict[str, Any] = {
            "model": config.model_name,
            "temperature": config.temperature,
            "base_url": ollama_url,
        }

        logger.info(f"Creating local LLM via Ollama at {ollama_url}: {config.model_name}")
        return Ollama(**kwargs)


def get_llm(config: LLMConfig | None = None) -> LLM:
    """
    Get an LLM based on configuration.

    Args:
        config: LLM configuration. If None, uses defaults.

    Returns:
        LlamaIndex LLM instance
    """
    if config is None:
        config = LLMConfig()

    return LLMProvider.create(config)


# Predefined LLM configurations
LLM_PRESETS: dict[str, LLMConfig] = {
    "gpt-4o": LLMConfig(
        provider="openai",
        model_name="gpt-4o",
        temperature=0.1,
        max_tokens=4096,
    ),
    "gpt-4o-mini": LLMConfig(
        provider="openai",
        model_name="gpt-4o-mini",
        temperature=0.1,
        max_tokens=4096,
    ),
    "gpt-4-turbo": LLMConfig(
        provider="openai",
        model_name="gpt-4-turbo",
        temperature=0.1,
        max_tokens=4096,
    ),
    "gpt-3.5-turbo": LLMConfig(
        provider="openai",
        model_name="gpt-3.5-turbo",
        temperature=0.1,
        max_tokens=4096,
    ),
    "claude-3-opus": LLMConfig(
        provider="anthropic",
        model_name="claude-3-opus-20240229",
        temperature=0.1,
        max_tokens=4096,
    ),
    "claude-3-sonnet": LLMConfig(
        provider="anthropic",
        model_name="claude-3-sonnet-20240229",
        temperature=0.1,
        max_tokens=4096,
    ),
    "claude-3-haiku": LLMConfig(
        provider="anthropic",
        model_name="claude-3-haiku-20240307",
        temperature=0.1,
        max_tokens=4096,
    ),
    "llama3-8b": LLMConfig(
        provider="local",
        model_name="llama3:8b",
        temperature=0.1,
        max_tokens=4096,
        ollama_url="http://localhost:11434",
    ),
    "mistral-7b": LLMConfig(
        provider="local",
        model_name="mistral:7b",
        temperature=0.1,
        max_tokens=4096,
        ollama_url="http://localhost:11434",
    ),
}


def get_llm_preset(name: str) -> LLMConfig:
    """
    Get a predefined LLM configuration by name.

    Args:
        name: Preset name

    Returns:
        LLMConfig for the preset

    Raises:
        ValueError: If preset name is not found
    """
    if name not in LLM_PRESETS:
        available = ", ".join(LLM_PRESETS.keys())
        raise ValueError(f"Unknown LLM preset: {name}. Available: {available}")

    return LLM_PRESETS[name]
