"""Index API routes."""

import logging
from datetime import datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query, status

from apps.api.app.api.deps import (
    ConfigRepoDep,
    DatasetRepoDep,
    DbSession,
    DocumentRepoDep,
    IndexRepoDep,
    JobRepoDep,
    JobRunnerDep,
)
from apps.api.app.persistence.models import IndexModel, JobModel
from apps.api.app.persistence.repository import IndexRepository, JobRepository
from apps.api.app.domain.config import (
    ChunkingConfig,
    EmbeddingConfig,
    LLMConfig,
    RAGConfig,
    RetrievalConfig,
)
from apps.api.app.domain.index import IndexStatus
from apps.api.app.domain.job import JobStatus, JobType
from apps.api.app.jobs import handle_index_build
from apps.api.app.schemas import (
    APIResponse,
    IndexBuildRequest,
    IndexBuildResponse,
    IndexCreateRequest,
    IndexResponse,
    IndexStatsResponse,
    IndexSummaryResponse,
    PaginatedResponse,
)

router = APIRouter(prefix="/indexes", tags=["indexes"])
logger = logging.getLogger(__name__)


@router.post(
    "",
    response_model=IndexResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create index",
    description="Create a new index definition (does not build it).",
)
async def create_index(
    request: IndexCreateRequest,
    index_repo: IndexRepoDep,
    dataset_repo: DatasetRepoDep,
    config_repo: ConfigRepoDep,
    db: DbSession,
) -> IndexResponse:
    """Create a new index."""
    # Verify dataset exists
    dataset = await dataset_repo.get_by_id(request.dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {request.dataset_id} not found",
        )

    # Verify config exists
    config = await config_repo.get_by_id(request.config_id)
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration {request.config_id} not found",
        )

    # Create config snapshot
    config_snapshot = {
        "chunking": config.chunking,
        "embedding": config.embedding,
        "retrieval": config.retrieval,
        "llm": config.llm,
    }

    # Generate collection name
    index_id = uuid4()
    collection_name = f"idx_{str(index_id).replace('-', '_')}"

    # Create index
    index = await index_repo.create(
        id=str(index_id),
        name=request.name,
        description=request.description,
        dataset_id=request.dataset_id,
        config_id=request.config_id,
        config_snapshot=config_snapshot,
        collection_name=collection_name,
        status=IndexStatus.PENDING.value,
    )
    await db.commit()

    # Mark config as immutable
    await config_repo.mark_immutable(request.config_id)
    await db.commit()

    return IndexResponse(
        id=UUID(index.id),
        name=index.name,
        description=index.description,
        dataset_id=UUID(index.dataset_id),
        config_id=UUID(index.config_id),
        config_snapshot=index.config_snapshot,
        status=IndexStatus(index.status),
        chunk_count=index.chunk_count,
        vector_dimension=index.vector_dimension,
        collection_name=index.collection_name,
        created_at=index.created_at,
        updated_at=index.updated_at,
    )


@router.get(
    "",
    response_model=PaginatedResponse[IndexSummaryResponse],
    summary="List indexes",
    description="List all indexes with pagination.",
)
async def list_indexes(
    index_repo: IndexRepoDep,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    dataset_id: UUID | None = Query(None, description="Filter by dataset"),
) -> PaginatedResponse[IndexSummaryResponse]:
    """List all indexes."""
    if dataset_id:
        indexes = await index_repo.get_by_dataset(dataset_id, skip=skip, limit=limit)
        all_indexes = await index_repo.get_by_dataset(dataset_id, skip=0, limit=10000)
    else:
        indexes = await index_repo.get_all(skip=skip, limit=limit)
        all_indexes = await index_repo.get_all(skip=0, limit=10000)

    items = [
        IndexSummaryResponse(
            id=UUID(i.id),
            name=i.name,
            dataset_id=UUID(i.dataset_id),
            status=IndexStatus(i.status),
            chunk_count=i.chunk_count,
            created_at=i.created_at,
        )
        for i in indexes
    ]

    return PaginatedResponse(
        items=items,
        total=len(all_indexes),
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{index_id}",
    response_model=IndexResponse,
    summary="Get index",
    description="Get a specific index by ID.",
)
async def get_index(
    index_id: UUID,
    index_repo: IndexRepoDep,
) -> IndexResponse:
    """Get an index by ID."""
    index = await index_repo.get_by_id(index_id)
    if not index:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Index {index_id} not found",
        )

    return IndexResponse(
        id=UUID(index.id),
        name=index.name,
        description=index.description,
        dataset_id=UUID(index.dataset_id),
        config_id=UUID(index.config_id),
        config_snapshot=index.config_snapshot,
        status=IndexStatus(index.status),
        error_message=index.error_message,
        chunk_count=index.chunk_count,
        vector_dimension=index.vector_dimension,
        collection_name=index.collection_name,
        created_at=index.created_at,
        updated_at=index.updated_at,
    )


@router.get(
    "/{index_id}/stats",
    response_model=IndexStatsResponse,
    summary="Get index stats",
    description="Get statistics for an index.",
)
async def get_index_stats(
    index_id: UUID,
    index_repo: IndexRepoDep,
    dataset_repo: DatasetRepoDep,
    config_repo: ConfigRepoDep,
) -> IndexStatsResponse:
    """Get index statistics."""
    index = await index_repo.get_by_id(index_id)
    if not index:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Index {index_id} not found",
        )

    # Get dataset and config names
    dataset = await dataset_repo.get_by_id(index.dataset_id)
    config = await config_repo.get_by_id(index.config_id)

    return IndexStatsResponse(
        index_id=UUID(index.id),
        name=index.name,
        status=IndexStatus(index.status),
        chunk_count=index.chunk_count,
        vector_dimension=index.vector_dimension,
        collection_name=index.collection_name,
        dataset_name=dataset.name if dataset else None,
        config_name=config.name if config else None,
    )


@router.post(
    "/{index_id}/build",
    response_model=IndexBuildResponse,
    summary="Build index",
    description="Start building the index.",
)
async def build_index(
    index_id: UUID,
    request: IndexBuildRequest,
    index_repo: IndexRepoDep,
    document_repo: DocumentRepoDep,
    job_repo: JobRepoDep,
    job_runner: JobRunnerDep,
    db: DbSession,
) -> IndexBuildResponse:
    """Build an index."""
    index = await index_repo.get_by_id(index_id)
    if not index:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Index {index_id} not found",
        )

    if index.status == IndexStatus.READY.value:
        return IndexBuildResponse(
            index_id=index_id,
            status=IndexStatus.READY,
            message="Index already built",
        )

    if index.status == IndexStatus.BUILDING.value:
        return IndexBuildResponse(
            index_id=index_id,
            status=IndexStatus.BUILDING,
            message="Index is currently being built",
        )

    # Get documents
    documents = await document_repo.get_by_dataset(
        index.dataset_id, skip=0, limit=10000
    )
    if not documents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dataset has no documents",
        )

    # Prepare documents info
    documents_info = [
        {
            "id": str(d.id),
            "filename": d.filename,
            "document_type": d.document_type,
            "storage_path": d.storage_path,
            "parsed_content_path": d.parsed_content_path,
            "status": d.status,
        }
        for d in documents
    ]

    # Build RAGConfig from snapshot
    config_snapshot = index.config_snapshot
    rag_config = RAGConfig(
        chunking=ChunkingConfig.model_validate(config_snapshot["chunking"]),
        embedding=EmbeddingConfig.model_validate(config_snapshot["embedding"]),
        retrieval=RetrievalConfig.model_validate(config_snapshot["retrieval"]),
        llm=LLMConfig.model_validate(config_snapshot["llm"]),
    )

    # Update status to building
    await index_repo.update_status(index_id, IndexStatus.BUILDING.value)
    await db.commit()

    if request.async_processing:
        # Create job
        job = await job_repo.create(
            job_type=JobType.INDEX_BUILD.value,
            status=JobStatus.PENDING.value,
            target_id=index_id,
            target_type="index",
        )
        await db.commit()

        # Submit to job runner
        async def on_start():
            from apps.api.app.persistence.database import get_session
            async with get_session() as start_session:
                start_job_repo = JobRepository(start_session)
                await start_job_repo.update(
                    UUID(job.id),
                    status=JobStatus.RUNNING.value,
                    started_at=datetime.utcnow(),
                )
                await start_session.commit()

        async def on_progress(pct: int, msg: str):
            # Use a new session for concurrent updates
            from apps.api.app.persistence.database import get_session
            async with get_session() as progress_session:
                progress_job_repo = JobRepository(progress_session)
                await progress_job_repo.update(
                    UUID(job.id),
                    progress=pct,
                    progress_message=msg,
                )
                await progress_session.commit()

        async def on_complete(result: dict):
            # Use a new session for completion update
            from apps.api.app.persistence.database import get_session
            async with get_session() as complete_session:
                complete_job_repo = JobRepository(complete_session)
                await complete_job_repo.update(
                    UUID(job.id),
                    status=JobStatus.SUCCEEDED.value,
                    progress=100,
                    result=result,
                    completed_at=datetime.utcnow(),
                )
                await complete_session.commit()
            
            # Use another new session for index update
            async with get_session() as index_session:
                index_update_repo = IndexRepository(index_session)
                await index_update_repo.update(
                    index_id,
                    status=IndexStatus.READY.value,
                    chunk_count=result.get("chunk_count", 0),
                    vector_dimension=result.get("vector_dimension"),
                )
                await index_session.commit()

        async def on_error(msg: str, tb: str):
            # Use a new session for error updates
            from apps.api.app.persistence.database import get_session
            async with get_session() as error_session:
                error_job_repo = JobRepository(error_session)
                await error_job_repo.update(
                    UUID(job.id),
                    status=JobStatus.FAILED.value,
                    error_message=msg,
                    error_traceback=tb,
                    completed_at=datetime.utcnow(),
                )
                await error_session.commit()
            
            # Use another new session for index error update
            async with get_session() as index_error_session:
                index_error_repo = IndexRepository(index_error_session)
                await index_error_repo.update(
                    index_id,
                    status=IndexStatus.FAILED.value,
                    error_message=msg,
                )
                await index_error_session.commit()

        await job_runner.submit_job(
            job_id=UUID(job.id),
            job_type=JobType.INDEX_BUILD,
            job_func=handle_index_build,
            on_start=on_start,
            on_progress=on_progress,
            on_complete=on_complete,
            on_error=on_error,
            index_id=index_id,
            dataset_id=UUID(index.dataset_id),
            config=rag_config,
            documents_info=documents_info,
        )

        return IndexBuildResponse(
            index_id=index_id,
            status=IndexStatus.BUILDING,
            job_id=UUID(job.id),
            message="Index build started",
        )
    else:
        # Synchronous build
        try:
            result = await handle_index_build(
                index_id=index_id,
                dataset_id=UUID(index.dataset_id),
                config=rag_config,
                documents_info=documents_info,
            )

            await index_repo.update(
                index_id,
                status=IndexStatus.READY.value,
                chunk_count=result.get("chunk_count", 0),
                vector_dimension=result.get("vector_dimension"),
            )
            await db.commit()

            return IndexBuildResponse(
                index_id=index_id,
                status=IndexStatus.READY,
                message="Index built successfully",
            )
        except Exception as e:
            await index_repo.update_status(
                index_id,
                IndexStatus.FAILED.value,
                error_message=str(e),
            )
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Build failed: {e}",
            )


@router.delete(
    "/{index_id}",
    response_model=APIResponse,
    summary="Delete index",
    description="Delete an index and its vector data.",
)
async def delete_index(
    index_id: UUID,
    index_repo: IndexRepoDep,
    db: DbSession,
) -> APIResponse:
    """Delete an index."""
    index = await index_repo.get_by_id(index_id)
    if not index:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Index {index_id} not found",
        )

    # TODO: Delete vector store collection

    await index_repo.delete(index_id)
    await db.commit()

    return APIResponse(
        success=True,
        message=f"Index {index_id} deleted",
    )
