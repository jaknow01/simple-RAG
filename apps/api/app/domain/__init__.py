# Domain models and entities
"""Domain layer containing core business entities and value objects."""

from .base import DomainModel, Entity
from .config import (
    ChunkingConfig,
    ChunkingStrategy,
    EmbeddingConfig,
    EmbeddingProvider,
    LLMConfig,
    RAGConfig,
    RAGConfigCreate,
    RAGConfigStored,
    RetrievalConfig,
    RetrievalMode,
)
from .dataset import Dataset, DatasetCreate, DatasetUpdate
from .document import Document, DocumentCreate, DocumentStatus, DocumentType
from .evaluation import (
    EvaluationMetrics,
    EvaluationQuestion,
    EvaluationRun,
    EvaluationRunCreate,
    EvaluationSet,
    EvaluationSetCreate,
)
from .index import Index, IndexCreate, IndexStatus, IndexSummary
from .job import Job, JobCreate, JobStatus, JobType, JobUpdate

__all__ = [
    # Base
    "DomainModel",
    "Entity",
    # Dataset
    "Dataset",
    "DatasetCreate",
    "DatasetUpdate",
    # Document
    "Document",
    "DocumentCreate",
    "DocumentStatus",
    "DocumentType",
    # Config
    "ChunkingConfig",
    "ChunkingStrategy",
    "EmbeddingConfig",
    "EmbeddingProvider",
    "LLMConfig",
    "RAGConfig",
    "RAGConfigCreate",
    "RAGConfigStored",
    "RetrievalConfig",
    "RetrievalMode",
    # Index
    "Index",
    "IndexCreate",
    "IndexStatus",
    "IndexSummary",
    # Job
    "Job",
    "JobCreate",
    "JobStatus",
    "JobType",
    "JobUpdate",
    # Evaluation
    "EvaluationMetrics",
    "EvaluationQuestion",
    "EvaluationRun",
    "EvaluationRunCreate",
    "EvaluationSet",
    "EvaluationSetCreate",
]
