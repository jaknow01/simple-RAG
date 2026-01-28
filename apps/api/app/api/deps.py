"""API dependencies for dependency injection."""

from typing import Annotated, AsyncGenerator

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.app.core.config import Settings, get_settings
from apps.api.app.persistence.database import get_db
from apps.api.app.persistence.repository import (
    DatasetRepository,
    DocumentRepository,
    EvaluationRunRepository,
    EvaluationSetRepository,
    IndexRepository,
    JobRepository,
    RAGConfigRepository,
)
from apps.api.app.jobs import get_job_runner, JobRunner


# Settings dependency
SettingsDep = Annotated[Settings, Depends(get_settings)]


# Database session dependency
DbSession = Annotated[AsyncSession, Depends(get_db)]


# Repository dependencies
async def get_dataset_repo(db: DbSession) -> DatasetRepository:
    """Get dataset repository."""
    return DatasetRepository(db)


async def get_document_repo(db: DbSession) -> DocumentRepository:
    """Get document repository."""
    return DocumentRepository(db)


async def get_config_repo(db: DbSession) -> RAGConfigRepository:
    """Get RAG config repository."""
    return RAGConfigRepository(db)


async def get_index_repo(db: DbSession) -> IndexRepository:
    """Get index repository."""
    return IndexRepository(db)


async def get_job_repo(db: DbSession) -> JobRepository:
    """Get job repository."""
    return JobRepository(db)


async def get_eval_set_repo(db: DbSession) -> EvaluationSetRepository:
    """Get evaluation set repository."""
    return EvaluationSetRepository(db)


async def get_eval_run_repo(db: DbSession) -> EvaluationRunRepository:
    """Get evaluation run repository."""
    return EvaluationRunRepository(db)


DatasetRepoDep = Annotated[DatasetRepository, Depends(get_dataset_repo)]
DocumentRepoDep = Annotated[DocumentRepository, Depends(get_document_repo)]
ConfigRepoDep = Annotated[RAGConfigRepository, Depends(get_config_repo)]
IndexRepoDep = Annotated[IndexRepository, Depends(get_index_repo)]
JobRepoDep = Annotated[JobRepository, Depends(get_job_repo)]
EvalSetRepoDep = Annotated[EvaluationSetRepository, Depends(get_eval_set_repo)]
EvalRunRepoDep = Annotated[EvaluationRunRepository, Depends(get_eval_run_repo)]


# Job runner dependency
def get_runner() -> JobRunner:
    """Get job runner instance."""
    return get_job_runner()


JobRunnerDep = Annotated[JobRunner, Depends(get_runner)]
