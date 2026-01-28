"""Job API routes."""

import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from apps.api.app.api.deps import DbSession, JobRepoDep, JobRunnerDep
from apps.api.app.domain.job import JobStatus, JobType
from apps.api.app.schemas import (
    APIResponse,
    JobCancelResponse,
    JobProgressResponse,
    JobResponse,
    JobSummaryResponse,
    PaginatedResponse,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])
logger = logging.getLogger(__name__)


@router.get(
    "",
    response_model=PaginatedResponse[JobSummaryResponse],
    summary="List jobs",
    description="List all jobs with optional filters.",
)
async def list_jobs(
    job_repo: JobRepoDep,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    job_type: JobType | None = Query(None, description="Filter by job type"),
    status_filter: JobStatus | None = Query(
        None, alias="status", description="Filter by status"
    ),
    target_id: UUID | None = Query(None, description="Filter by target ID"),
    target_type: str | None = Query(None, description="Filter by target type"),
) -> PaginatedResponse[JobSummaryResponse]:
    """List jobs with filters."""
    # Get all jobs (pagination will be applied later)
    all_jobs = await job_repo.get_all(skip=0, limit=10000)

    # Apply filters
    filtered_jobs = all_jobs
    if job_type:
        filtered_jobs = [j for j in filtered_jobs if j.job_type == job_type.value]
    if status_filter:
        filtered_jobs = [j for j in filtered_jobs if j.status == status_filter.value]
    if target_id:
        filtered_jobs = [j for j in filtered_jobs if j.target_id == str(target_id)]
    if target_type:
        filtered_jobs = [j for j in filtered_jobs if j.target_type == target_type]

    # Apply pagination
    total = len(filtered_jobs)
    jobs = filtered_jobs[skip : skip + limit]

    items = [
        JobSummaryResponse(
            id=UUID(j.id),
            job_type=JobType(j.job_type),
            status=JobStatus(j.status),
            target_id=UUID(j.target_id),
            target_type=j.target_type,
            progress=j.progress,
            created_at=j.created_at,
            completed_at=j.completed_at,
        )
        for j in jobs
    ]

    return PaginatedResponse(
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/running",
    response_model=list[JobSummaryResponse],
    summary="List running jobs",
    description="List all currently running jobs.",
)
async def list_running_jobs(
    job_repo: JobRepoDep,
) -> list[JobSummaryResponse]:
    """List running jobs."""
    jobs = await job_repo.get_running_jobs()

    return [
        JobSummaryResponse(
            id=UUID(j.id),
            job_type=JobType(j.job_type),
            status=JobStatus(j.status),
            target_id=UUID(j.target_id),
            target_type=j.target_type,
            progress=j.progress,
            created_at=j.created_at,
            completed_at=j.completed_at,
        )
        for j in jobs
    ]


@router.get(
    "/pending",
    response_model=list[JobSummaryResponse],
    summary="List pending jobs",
    description="List all pending jobs.",
)
async def list_pending_jobs(
    job_repo: JobRepoDep,
    job_type: JobType | None = Query(None, description="Filter by job type"),
) -> list[JobSummaryResponse]:
    """List pending jobs."""
    jobs = await job_repo.get_pending_jobs(
        job_type=job_type.value if job_type else None
    )

    return [
        JobSummaryResponse(
            id=UUID(j.id),
            job_type=JobType(j.job_type),
            status=JobStatus(j.status),
            target_id=UUID(j.target_id),
            target_type=j.target_type,
            progress=j.progress,
            created_at=j.created_at,
            completed_at=j.completed_at,
        )
        for j in jobs
    ]


@router.get(
    "/{job_id}",
    response_model=JobResponse,
    summary="Get job",
    description="Get a specific job by ID.",
)
async def get_job(
    job_id: UUID,
    job_repo: JobRepoDep,
) -> JobResponse:
    """Get a job by ID."""
    job = await job_repo.get_by_id(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    return JobResponse(
        id=UUID(job.id),
        job_type=JobType(job.job_type),
        status=JobStatus(job.status),
        target_id=UUID(job.target_id),
        target_type=job.target_type,
        started_at=job.started_at,
        completed_at=job.completed_at,
        progress=job.progress,
        progress_message=job.progress_message,
        result=job.result,
        error_message=job.error_message,
        parameters=job.parameters or {},
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


@router.get(
    "/{job_id}/progress",
    response_model=JobProgressResponse,
    summary="Get job progress",
    description="Get progress information for a job.",
)
async def get_job_progress(
    job_id: UUID,
    job_repo: JobRepoDep,
    job_runner: JobRunnerDep,
) -> JobProgressResponse:
    """Get job progress."""
    job = await job_repo.get_by_id(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    # Check if running in job runner
    is_running = job_runner.is_job_running(job_id)
    runner_status = job_runner.get_job_status(job_id)

    # Determine status
    job_status = JobStatus(job.status)
    is_complete = job_status in (
        JobStatus.SUCCEEDED,
        JobStatus.FAILED,
        JobStatus.CANCELLED,
    )

    return JobProgressResponse(
        id=job_id,
        status=job_status,
        progress=job.progress,
        progress_message=job.progress_message,
        is_complete=is_complete,
    )


@router.post(
    "/{job_id}/cancel",
    response_model=JobCancelResponse,
    summary="Cancel job",
    description="Cancel a running job.",
)
async def cancel_job(
    job_id: UUID,
    job_repo: JobRepoDep,
    job_runner: JobRunnerDep,
    db: DbSession,
) -> JobCancelResponse:
    """Cancel a running job."""
    job = await job_repo.get_by_id(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    job_status = JobStatus(job.status)
    if job_status in (JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELLED):
        return JobCancelResponse(
            id=job_id,
            status=job_status,
            message=f"Job already in terminal state: {job_status.value}",
        )

    # Try to cancel in job runner
    cancelled = await job_runner.cancel_job(job_id)

    if cancelled:
        await job_repo.update(
            job_id,
            status=JobStatus.CANCELLED.value,
        )
        await db.commit()

        return JobCancelResponse(
            id=job_id,
            status=JobStatus.CANCELLED,
            message="Job cancelled successfully",
        )
    else:
        # Job might not be in runner (already completed or never started)
        return JobCancelResponse(
            id=job_id,
            status=job_status,
            message="Job could not be cancelled (may have already completed)",
        )


@router.delete(
    "/{job_id}",
    response_model=APIResponse,
    summary="Delete job",
    description="Delete a job record (only completed/failed/cancelled jobs).",
)
async def delete_job(
    job_id: UUID,
    job_repo: JobRepoDep,
    db: DbSession,
) -> APIResponse:
    """Delete a job record."""
    job = await job_repo.get_by_id(job_id)
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    job_status = JobStatus(job.status)
    if job_status in (JobStatus.PENDING, JobStatus.RUNNING):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete running or pending jobs. Cancel first.",
        )

    await job_repo.delete(job_id)
    await db.commit()

    return APIResponse(
        success=True,
        message=f"Job {job_id} deleted",
    )
