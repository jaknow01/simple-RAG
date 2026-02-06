"""RAG Configuration domain models."""

from enum import Enum
from typing import Literal

from pydantic import Field, model_validator

from .base import DomainModel, Entity


class ChunkingStrategy(str, Enum):
    """Available chunking strategies."""

    TOKEN = "token"  # Token-based chunking
    SENTENCE = "sentence"  # Sentence-based chunking
    SEMANTIC = "semantic"  # Semantic chunking
    FIXED = "fixed"  # Fixed character-based chunking


class EmbeddingProvider(str, Enum):
    """Available embedding providers."""

    OPENAI = "openai"
    GOOGLE = "google"
    HUGGINGFACE = "huggingface"
    LOCAL = "local"


class RetrievalMode(str, Enum):
    """Retrieval modes for vector search."""

    DENSE = "dense"  # Pure vector similarity
    SPARSE = "sparse"  # BM25 only
    HYBRID = "hybrid"  # Dense + BM25 with fusion


class ChunkingConfig(DomainModel):
    """Configuration for document chunking."""

    strategy: ChunkingStrategy = Field(default=ChunkingStrategy.TOKEN)
    chunk_size: int = Field(default=1000, ge=100, le=8000)
    chunk_overlap: int = Field(default=100, ge=0, le=1000)

    # Sentence chunking specific
    sentences_per_chunk: int | None = Field(default=None, ge=1, le=50)

    # Semantic chunking specific
    breakpoint_threshold: float | None = Field(default=None, ge=0.0, le=1.0)


class EmbeddingConfig(DomainModel):
    """Configuration for embedding model."""

    provider: EmbeddingProvider | None = Field(default=None)
    model_name: str | None = Field(default=None)
    dimensions: int | None = Field(default=None, ge=64, le=4096)
    batch_size: int = Field(default=100, ge=1, le=1000)
    ollama_url: str | None = Field(
        default=None,
        description="URL for Ollama server (required when provider is 'local')"
    )

    @model_validator(mode='after')
    def set_defaults_from_settings(self):
        """Set provider and model_name from settings if not explicitly provided."""
        # Import here to avoid circular dependency
        from apps.api.app.core.config import get_settings

        settings = get_settings()

        # Set defaults from environment if None
        if self.provider is None:
            self.provider = EmbeddingProvider(settings.default_embedding_provider)
        if self.model_name is None:
            self.model_name = settings.default_embedding_model
        # Note: dimensions is automatically determined from the embedding model at runtime

        return self

    @model_validator(mode='after')
    def validate_local_provider(self):
        """Validate that ollama_url is provided when using local provider."""
        if self.provider == EmbeddingProvider.LOCAL and not self.ollama_url:
            raise ValueError(
                "ollama_url is required when provider is 'local'. "
                "Please provide the URL of your Ollama server (e.g., http://localhost:11434)"
            )
        return self


class RetrievalConfig(DomainModel):
    """Configuration for retrieval."""

    mode: RetrievalMode = Field(default=RetrievalMode.HYBRID)
    top_k: int = Field(default=5, ge=1, le=100)

    # Hybrid search parameters
    alpha: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Weight for dense vs sparse (1.0 = pure dense, 0.0 = pure sparse)",
    )

    # Reranking
    enable_rerank: bool = Field(default=False)
    rerank_model: str | None = Field(default=None)
    rerank_top_n: int | None = Field(default=None, ge=1, le=50)


class LLMConfig(DomainModel):
    """Configuration for the LLM used in generation."""

    provider: Literal["openai", "google", "anthropic", "local"] | None = Field(default=None)
    model_name: str | None = Field(default=None)
    temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=1, le=128000)
    ollama_url: str | None = Field(
        default=None,
        description="URL for Ollama server (required when provider is 'local')"
    )

    @model_validator(mode='after')
    def set_defaults_from_settings(self):
        """Set provider and model_name from settings if not explicitly provided."""
        from apps.api.app.core.config import get_settings

        settings = get_settings()

        if self.provider is None:
            self.provider = settings.default_llm_provider
        if self.model_name is None:
            self.model_name = settings.default_llm_model

        return self

    @model_validator(mode='after')
    def validate_local_provider(self):
        """Validate that ollama_url is provided when using local provider."""
        if self.provider == "local" and not self.ollama_url:
            raise ValueError(
                "ollama_url is required when provider is 'local'. "
                "Please provide the URL of your Ollama server (e.g., http://localhost:11434)"
            )
        return self


class RAGConfig(DomainModel):
    """
    Complete RAG configuration.

    This is a reusable configuration that defines all parameters
    for chunking, embedding, retrieval, and generation.

    Note: This extends DomainModel (not Entity) for lightweight use
    in services. Stored configs use RAGConfigStored which extends Entity.
    """

    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)


class RAGConfigStored(Entity):
    """
    Stored RAG configuration with identity and metadata.

    This is the persisted version with name and mutability tracking.
    """

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None

    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)

    # Whether this config can be modified (False after used in an Index)
    is_mutable: bool = Field(default=True)


class RAGConfigCreate(DomainModel):
    """Schema for creating a new RAG configuration."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
