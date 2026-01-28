"""
In-process job runner for background tasks.

Handles index building and evaluation runs asynchronously.
Designed to be replaceable with a queue worker in the future.
"""

import asyncio
import logging
import traceback
from datetime import datetime
from typing import Any, Callable, Coroutine
from uuid import UUID

from apps.api.app.domain.job import Job, JobStatus, JobType

logger = logging.getLogger(__name__)


class JobRunner:
    """
    In-process job runner for background tasks.

    Runs jobs in asyncio tasks and tracks their status.
    Isolated behind an interface for future migration to a queue worker.
    """

    def __init__(self, max_concurrent_jobs: int = 5):
        """
        Initialize the job runner.

        Args:
            max_concurrent_jobs: Maximum number of concurrent jobs
        """
        self.max_concurrent_jobs = max_concurrent_jobs
        self._running_jobs: dict[str, asyncio.Task] = {}
        self._job_results: dict[str, dict[str, Any]] = {}
        self._semaphore = asyncio.Semaphore(max_concurrent_jobs)

    async def submit_job(
        self,
        job_id: UUID,
        job_type: JobType,
        job_func: Callable[..., Coroutine[Any, Any, dict[str, Any]]],
        on_progress: Callable[[int, str], Coroutine[Any, Any, None]] | None = None,
        on_complete: Callable[[dict[str, Any]], Coroutine[Any, Any, None]] | None = None,
        on_error: Callable[[str, str], Coroutine[Any, Any, None]] | None = None,
        on_start: Callable[[], Coroutine[Any, Any, None]] | None = None,
        **kwargs: Any,
    ) -> None:
        """
        Submit a job for background execution.

        Args:
            job_id: Unique job identifier
            job_type: Type of job
            job_func: Async function to execute
            on_progress: Optional callback for progress updates (pct, msg)
            on_complete: Optional callback when job completes (result)
            on_error: Optional callback on error (message, traceback)
            on_start: Optional callback when job actually starts
            **kwargs: Arguments to pass to job_func
        """
        job_id_str = str(job_id)

        if job_id_str in self._running_jobs:
            raise ValueError(f"Job {job_id} is already running")

        # Create task
        task = asyncio.create_task(
            self._run_job(
                job_id=job_id,
                job_type=job_type,
                job_func=job_func,
                on_progress=on_progress,
                on_complete=on_complete,
                on_error=on_error,
                on_start=on_start,
                **kwargs,
            )
        )

        self._running_jobs[job_id_str] = task
        logger.info(f"Submitted job {job_id} ({job_type.value})")

    async def _run_job(
        self,
        job_id: UUID,
        job_type: JobType,
        job_func: Callable[..., Coroutine[Any, Any, dict[str, Any]]],
        on_progress: Callable[[int, str], Coroutine[Any, Any, None]] | None = None,
        on_complete: Callable[[dict[str, Any]], Coroutine[Any, Any, None]] | None = None,
        on_error: Callable[[str, str], Coroutine[Any, Any, None]] | None = None,
        on_start: Callable[[], Coroutine[Any, Any, None]] | None = None,
        **kwargs: Any,
    ) -> None:
        """Execute a job with error handling and callbacks."""
        job_id_str = str(job_id)

        async with self._semaphore:
            try:
                logger.info(f"Starting job {job_id}")

                # Call start callback
                if on_start:
                    await on_start()

                # Create progress callback wrapper
                async def progress_callback(pct: int, msg: str) -> None:
                    if on_progress:
                        await on_progress(pct, msg)

                # Run the job function
                result = await job_func(progress_callback=progress_callback, **kwargs)

                # Store result
                self._job_results[job_id_str] = {
                    "status": "succeeded",
                    "result": result,
                    "completed_at": datetime.utcnow().isoformat(),
                }

                # Call completion callback
                if on_complete:
                    await on_complete(result)

                logger.info(f"Job {job_id} completed successfully")

            except asyncio.CancelledError:
                logger.info(f"Job {job_id} was cancelled")
                self._job_results[job_id_str] = {
                    "status": "cancelled",
                    "completed_at": datetime.utcnow().isoformat(),
                }
                raise

            except Exception as e:
                error_msg = str(e)
                error_tb = traceback.format_exc()

                logger.error(f"Job {job_id} failed: {error_msg}")
                logger.debug(f"Traceback: {error_tb}")

                self._job_results[job_id_str] = {
                    "status": "failed",
                    "error_message": error_msg,
                    "error_traceback": error_tb,
                    "completed_at": datetime.utcnow().isoformat(),
                }

                # Call error callback
                if on_error:
                    await on_error(error_msg, error_tb)

            finally:
                # Remove from running jobs
                self._running_jobs.pop(job_id_str, None)

    async def cancel_job(self, job_id: UUID) -> bool:
        """
        Cancel a running job.

        Args:
            job_id: Job to cancel

        Returns:
            True if job was cancelled, False if not found
        """
        job_id_str = str(job_id)
        task = self._running_jobs.get(job_id_str)

        if task is None:
            return False

        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

        logger.info(f"Cancelled job {job_id}")
        return True

    def get_job_status(self, job_id: UUID) -> dict[str, Any] | None:
        """
        Get the status of a job.

        Args:
            job_id: Job identifier

        Returns:
            Status dictionary or None if not found
        """
        job_id_str = str(job_id)

        # Check if running
        if job_id_str in self._running_jobs:
            return {
                "status": "running",
                "job_id": job_id_str,
            }

        # Check results
        if job_id_str in self._job_results:
            return {
                "job_id": job_id_str,
                **self._job_results[job_id_str],
            }

        return None

    def is_job_running(self, job_id: UUID) -> bool:
        """Check if a job is currently running."""
        return str(job_id) in self._running_jobs

    @property
    def running_job_count(self) -> int:
        """Get the number of currently running jobs."""
        return len(self._running_jobs)

    @property
    def running_jobs(self) -> list[str]:
        """Get list of running job IDs."""
        return list(self._running_jobs.keys())


# Global job runner instance
_job_runner: JobRunner | None = None


def get_job_runner() -> JobRunner:
    """Get the global job runner instance."""
    global _job_runner
    if _job_runner is None:
        _job_runner = JobRunner()
    return _job_runner
