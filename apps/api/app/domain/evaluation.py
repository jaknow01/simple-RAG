"""Evaluation domain models."""

from typing import Any
from uuid import UUID

from pydantic import Field

from .base import DomainModel, Entity


class EvaluationMetrics(DomainModel):
    """Retrieval evaluation metrics."""

    # Recall@k: proportion of relevant documents retrieved
    recall_at_3: float = Field(default=0.0, ge=0.0, le=1.0)
    recall_at_5: float = Field(default=0.0, ge=0.0, le=1.0)
    recall_at_10: float = Field(default=0.0, ge=0.0, le=1.0)

    # Hit Rate@k: proportion of queries with at least one relevant doc
    hit_rate_at_3: float = Field(default=0.0, ge=0.0, le=1.0)
    hit_rate_at_5: float = Field(default=0.0, ge=0.0, le=1.0)
    hit_rate_at_10: float = Field(default=0.0, ge=0.0, le=1.0)

    # Mean Reciprocal Rank
    mrr: float = Field(default=0.0, ge=0.0, le=1.0)

    # Context Entity Recall@k: proportion of expected entities found in retrieved contexts
    cer_at_3: float = Field(default=0.0, ge=0.0, le=1.0)
    cer_at_5: float = Field(default=0.0, ge=0.0, le=1.0)
    cer_at_10: float = Field(default=0.0, ge=0.0, le=1.0)

    # Average latency in milliseconds
    avg_latency_ms: float = Field(default=0.0, ge=0.0)

    # Number of queries evaluated
    total_queries: int = Field(default=0, ge=0)

    # Answer quality metrics (for questions with expected_answer)
    avg_answer_similarity: float | None = Field(default=None, ge=0.0, le=1.0)
    min_answer_similarity: float | None = Field(default=None, ge=0.0, le=1.0)
    max_answer_similarity: float | None = Field(default=None, ge=0.0, le=1.0)
    questions_with_answers: int = Field(default=0, ge=0)


class EvaluationQuestion(DomainModel):
    """A single evaluation question with expected answers."""

    question: str
    expected_sources: list[str]  # Document IDs or filenames
    expected_answer: str | None = None  # For future answer quality evaluation


class EvaluationSet(Entity):
    """
    A set of evaluation questions and expected sources.

    Used to objectively measure retrieval quality across different
    Index configurations.
    """

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None

    # Associated dataset (questions are about this data)
    dataset_id: UUID

    # The evaluation questions
    questions: list[EvaluationQuestion] = Field(default_factory=list)

    # Metadata
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvaluationRun(Entity):
    """
    Results of running an evaluation set against an Index.

    Stores the metrics and detailed results for analysis.
    """

    # References
    evaluation_set_id: UUID
    index_id: UUID
    job_id: UUID | None = None  # Associated background job

    # Aggregated metrics
    metrics: EvaluationMetrics = Field(default_factory=EvaluationMetrics)

    # Per-question results for detailed analysis
    detailed_results: list[dict[str, Any]] = Field(default_factory=list)

    # Config snapshot at evaluation time
    index_config_snapshot: dict[str, Any] | None = None


class EvaluationSetCreate(DomainModel):
    """Schema for creating an evaluation set."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    dataset_id: UUID
    questions: list[EvaluationQuestion] = Field(default_factory=list)


class EvaluationRunCreate(DomainModel):
    """Schema for creating an evaluation run."""

    evaluation_set_id: UUID
    index_id: UUID
