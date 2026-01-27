"""Job/Run domain models for background tasks."""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import Field

from .base import DomainModel, Entity


class JobStatus(str, Enum):
    """Job execution status."""

    PENDING = "pending"  # Waiting to start
    RUNNING = "running"  # Currently executing
    SUCCEEDED = "succeeded"  # Completed successfully
    FAILED = "failed"  # Execution failed
    CANCELLED = "cancelled"  # Cancelled by user


class JobType(str, Enum):
    """Types of background jobs."""

    INDEX_BUILD = "index_build"  # Build an index from a dataset
    DOCUMENT_PARSE = "document_parse"  # Parse uploaded documents
    EVALUATION_RUN = "evaluation_run"  # Run evaluation against an index
    DATASET_IMPORT = "dataset_import"  # Import documents into a dataset


class Job(Entity):
    """
    A background task with persistent status.

    Jobs track long-running operations like index builds and
    evaluation runs, allowing for status monitoring and error reporting.
    """

    job_type: JobType
    status: JobStatus = Field(default=JobStatus.PENDING)

    # Reference to the target entity (Index, Dataset, etc.)
    target_id: UUID
    target_type: str  # e.g., "index", "dataset", "evaluation"

    # Execution tracking
    started_at: datetime | None = None
    completed_at: datetime | None = None

    # Progress (0-100)
    progress: int = Field(default=0, ge=0, le=100)
    progress_message: str | None = None

    # Result/error information
    result: dict[str, Any] | None = None
    error_message: str | None = None
    error_traceback: str | None = None

    # Job parameters (input configuration)
    parameters: dict[str, Any] = Field(default_factory=dict)

    @property
    def duration_seconds(self) -> float | None:
        """Calculate job duration if completed."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None

    @property
    def is_terminal(self) -> bool:
        """Check if job is in a terminal state."""
        return self.status in (
            JobStatus.SUCCEEDED,
            JobStatus.FAILED,
            JobStatus.CANCELLED,
        )


class JobCreate(DomainModel):
    """Schema for creating a new Job."""

    job_type: JobType
    target_id: UUID
    target_type: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class JobUpdate(DomainModel):
    """Schema for updating a Job status."""

    status: JobStatus | None = None
    progress: int | None = Field(None, ge=0, le=100)
    progress_message: str | None = None
    result: dict[str, Any] | None = None
    error_message: str | None = None
    error_traceback: str | None = None
