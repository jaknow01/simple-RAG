"""Job API schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import Field

from apps.api.app.domain.job import JobStatus, JobType
from .base import BaseSchema, EntitySchema


class JobResponse(EntitySchema):
    """Response schema for a job."""

    job_type: JobType
    status: JobStatus
    target_id: UUID
    target_type: str
    started_at: datetime | None = None
    completed_at: datetime | None = None
    progress: int = 0
    progress_message: str | None = None
    result: dict[str, Any] | None = None
    error_message: str | None = None
    parameters: dict[str, Any] = Field(default_factory=dict)


class JobSummaryResponse(BaseSchema):
    """Summary response for listing jobs."""

    id: UUID
    job_type: JobType
    status: JobStatus
    target_id: UUID
    target_type: str
    progress: int = 0
    created_at: datetime
    completed_at: datetime | None = None


class JobProgressResponse(BaseSchema):
    """Response for job progress check."""

    id: UUID
    status: JobStatus
    progress: int
    progress_message: str | None = None
    is_complete: bool


class JobCancelResponse(BaseSchema):
    """Response after cancelling a job."""

    id: UUID
    status: JobStatus
    message: str


class JobListFilters(BaseSchema):
    """Filters for listing jobs."""

    job_type: JobType | None = None
    status: JobStatus | None = None
    target_id: UUID | None = None
    target_type: str | None = None
