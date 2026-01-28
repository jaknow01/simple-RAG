"""Tests for application startup behavior (migrations, job cleanup)."""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from apps.api.app.main import cleanup_stuck_jobs, run_migrations


class TestMigrations:
    """Test database migration behavior on startup."""

    def test_run_migrations_success(self):
        """Test that migrations run successfully."""
        with patch("apps.api.app.main.command.upgrade") as mock_upgrade:
            with patch("apps.api.app.main.Path") as mock_path:
                # Mock alembic.ini exists
                mock_path.return_value.parent.parent = MagicMock()
                mock_path_instance = MagicMock()
                mock_path_instance.exists.return_value = True
                mock_path.return_value.parent.parent.__truediv__.return_value = (
                    mock_path_instance
                )

                # Should not raise
                run_migrations()

                # Verify upgrade was called with "head"
                mock_upgrade.assert_called_once()

    def test_run_migrations_missing_config(self):
        """Test that migrations fail gracefully if alembic.ini is missing."""
        with patch("apps.api.app.main.Path") as mock_path:
            # Mock alembic.ini doesn't exist
            mock_path_instance = MagicMock()
            mock_path_instance.exists.return_value = False
            mock_path.return_value.parent.parent.__truediv__.return_value = (
                mock_path_instance
            )

            # Should raise FileNotFoundError
            with pytest.raises(FileNotFoundError):
                run_migrations()


class TestJobCleanup:
    """Test stuck job cleanup on startup."""

    @pytest.mark.asyncio
    async def test_cleanup_no_stuck_jobs(self):
        """Test cleanup when there are no stuck jobs."""
        # Mock get_session context manager
        mock_session = AsyncMock()
        mock_repo = AsyncMock()
        mock_repo.get_running_jobs.return_value = []
        mock_repo.get_pending_jobs.return_value = []

        with patch("apps.api.app.main.get_session") as mock_get_session:
            with patch("apps.api.app.main.JobRepository") as mock_repo_class:
                mock_get_session.return_value.__aenter__.return_value = mock_session
                mock_get_session.return_value.__aexit__.return_value = None
                mock_repo_class.return_value = mock_repo

                # Should complete without error
                await cleanup_stuck_jobs()

                # Verify repos were called
                mock_repo.get_running_jobs.assert_called_once()
                mock_repo.get_pending_jobs.assert_called_once()
                mock_repo.update.assert_not_called()

    @pytest.mark.asyncio
    async def test_cleanup_with_stuck_jobs(self):
        """Test cleanup marks stuck jobs as failed."""
        # Create mock stuck jobs
        mock_running_job = MagicMock()
        mock_running_job.id = "job-1"
        mock_running_job.job_type = "index_build"
        mock_running_job.target_type = "index"
        mock_running_job.target_id = "index-1"

        mock_pending_job = MagicMock()
        mock_pending_job.id = "job-2"
        mock_pending_job.job_type = "document_parse"
        mock_pending_job.target_type = "document"
        mock_pending_job.target_id = "doc-1"

        mock_session = AsyncMock()
        mock_repo = AsyncMock()
        mock_repo.get_running_jobs.return_value = [mock_running_job]
        mock_repo.get_pending_jobs.return_value = [mock_pending_job]

        with patch("apps.api.app.main.get_session") as mock_get_session:
            with patch("apps.api.app.main.JobRepository") as mock_repo_class:
                mock_get_session.return_value.__aenter__.return_value = mock_session
                mock_get_session.return_value.__aexit__.return_value = None
                mock_repo_class.return_value = mock_repo

                # Run cleanup
                await cleanup_stuck_jobs()

                # Verify both jobs were marked as failed
                assert mock_repo.update.call_count == 2

                # Check first call (running job)
                first_call = mock_repo.update.call_args_list[0]
                assert first_call[0][0] == "job-1"
                assert first_call[1]["status"] == "failed"
                assert "system restart" in first_call[1]["error_message"].lower()
                assert first_call[1]["completed_at"] is not None

                # Check second call (pending job)
                second_call = mock_repo.update.call_args_list[1]
                assert second_call[0][0] == "job-2"
                assert second_call[1]["status"] == "failed"

    @pytest.mark.asyncio
    async def test_cleanup_handles_errors_gracefully(self):
        """Test that cleanup errors don't crash the application."""
        # Mock get_session to raise an exception
        with patch("apps.api.app.main.get_session") as mock_get_session:
            mock_get_session.side_effect = Exception("Database connection failed")

            # Should not raise - errors are caught and logged
            await cleanup_stuck_jobs()
