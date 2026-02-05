"""Evaluation API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from apps.api.app.domain.evaluation import EvaluationMetrics, EvaluationQuestion
from .base import BaseSchema, EntitySchema


class EvaluationSetCreateRequest(BaseSchema):
    """Request schema for creating an evaluation set."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    dataset_id: UUID
    questions: list[EvaluationQuestion] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvaluationSetUpdateRequest(BaseSchema):
    """Request schema for updating an evaluation set."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    questions: list[EvaluationQuestion] | None = None


class EvaluationSetResponse(EntitySchema):
    """Response schema for an evaluation set."""

    name: str
    description: str | None = None
    dataset_id: UUID
    questions: list[EvaluationQuestion]
    question_count: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvaluationSetSummaryResponse(BaseSchema):
    """Summary response for listing evaluation sets."""

    id: UUID
    name: str
    description: str | None = None
    dataset_id: UUID
    question_count: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class EvaluationRunRequest(BaseSchema):
    """Request schema for running an evaluation."""

    evaluation_set_id: UUID
    index_id: UUID
    k_values: list[int] = Field(
        default=[3, 5, 10], description="K values for metrics"
    )
    async_processing: bool = Field(
        default=True, description="Whether to run asynchronously"
    )


class EvaluationRunResponse(EntitySchema):
    """Response schema for an evaluation run."""

    evaluation_set_id: UUID
    index_id: UUID
    job_id: UUID | None = None
    metrics: EvaluationMetrics
    detailed_results: list[dict[str, Any]] = Field(default_factory=list)
    index_config_snapshot: dict[str, Any] | None = None


class EvaluationRunSummaryResponse(BaseSchema):
    """Summary response for listing evaluation runs."""

    id: UUID
    evaluation_set_id: UUID
    index_id: UUID
    metrics: EvaluationMetrics
    created_at: datetime


class EvaluationRunStartResponse(BaseSchema):
    """Response after starting an evaluation run."""

    run_id: UUID
    job_id: UUID | None = None
    status: str
    message: str


class EvaluationCompareRequest(BaseSchema):
    """Request to compare multiple indexes."""

    evaluation_set_id: UUID
    index_ids: list[UUID] = Field(..., min_length=2, max_length=10)
    k_values: list[int] = Field(default=[3, 5, 10])


class EvaluationCompareResponse(BaseSchema):
    """Response comparing multiple indexes."""

    evaluation_set_id: UUID
    results: dict[str, EvaluationMetrics]  # index_id -> metrics
    best_index_id: UUID | None = None
    comparison_summary: str | None = None
