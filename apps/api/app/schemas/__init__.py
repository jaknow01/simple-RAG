# API Schemas
"""Pydantic schemas for API request/response models."""

from .base import (
    APIResponse,
    BaseSchema,
    EntitySchema,
    ErrorResponse,
    HealthResponse,
    PaginatedResponse,
)
from .config import (
    DefaultConfigResponse,
    RAGConfigCreateRequest,
    RAGConfigResponse,
    RAGConfigSummaryResponse,
    RAGConfigUpdateRequest,
)
from .dataset import (
    DatasetCreateRequest,
    DatasetResponse,
    DatasetSummaryResponse,
    DatasetUpdateRequest,
)
from .document import (
    DocumentParseRequest,
    DocumentParseResponse,
    DocumentResponse,
    DocumentSummaryResponse,
    DocumentUploadResponse,
)
from .evaluation import (
    EvaluationCompareRequest,
    EvaluationCompareResponse,
    EvaluationRunRequest,
    EvaluationRunResponse,
    EvaluationRunStartResponse,
    EvaluationRunSummaryResponse,
    EvaluationSetCreateRequest,
    EvaluationSetResponse,
    EvaluationSetSummaryResponse,
    EvaluationSetUpdateRequest,
)
from .index import (
    IndexBuildRequest,
    IndexBuildResponse,
    IndexCreateRequest,
    IndexResponse,
    IndexStatsResponse,
    IndexSummaryResponse,
)
from .job import (
    JobCancelResponse,
    JobListFilters,
    JobProgressResponse,
    JobResponse,
    JobSummaryResponse,
)
from .query import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    QueryRequest,
    QueryResponse,
    RetrievalOnlyResponse,
    RetrievedChunk,
    SimilaritySearchRequest,
    SimilaritySearchResponse,
)

__all__ = [
    # Base
    "APIResponse",
    "BaseSchema",
    "EntitySchema",
    "ErrorResponse",
    "HealthResponse",
    "PaginatedResponse",
    # Config
    "DefaultConfigResponse",
    "RAGConfigCreateRequest",
    "RAGConfigResponse",
    "RAGConfigSummaryResponse",
    "RAGConfigUpdateRequest",
    # Dataset
    "DatasetCreateRequest",
    "DatasetResponse",
    "DatasetSummaryResponse",
    "DatasetUpdateRequest",
    # Document
    "DocumentParseRequest",
    "DocumentParseResponse",
    "DocumentResponse",
    "DocumentSummaryResponse",
    "DocumentUploadResponse",
    # Evaluation
    "EvaluationCompareRequest",
    "EvaluationCompareResponse",
    "EvaluationRunRequest",
    "EvaluationRunResponse",
    "EvaluationRunStartResponse",
    "EvaluationRunSummaryResponse",
    "EvaluationSetCreateRequest",
    "EvaluationSetResponse",
    "EvaluationSetSummaryResponse",
    "EvaluationSetUpdateRequest",
    # Index
    "IndexBuildRequest",
    "IndexBuildResponse",
    "IndexCreateRequest",
    "IndexResponse",
    "IndexStatsResponse",
    "IndexSummaryResponse",
    # Job
    "JobCancelResponse",
    "JobListFilters",
    "JobProgressResponse",
    "JobResponse",
    "JobSummaryResponse",
    # Query
    "ChatMessage",
    "ChatRequest",
    "ChatResponse",
    "QueryRequest",
    "QueryResponse",
    "RetrievalOnlyResponse",
    "RetrievedChunk",
    "SimilaritySearchRequest",
    "SimilaritySearchResponse",
]
