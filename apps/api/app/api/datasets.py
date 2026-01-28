"""Dataset API routes."""

import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from apps.api.app.api.deps import DatasetRepoDep, DbSession
from apps.api.app.schemas import (
    APIResponse,
    DatasetCreateRequest,
    DatasetResponse,
    DatasetSummaryResponse,
    DatasetUpdateRequest,
    PaginatedResponse,
)

router = APIRouter(prefix="/datasets", tags=["datasets"])
logger = logging.getLogger(__name__)


@router.post(
    "",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create dataset",
    description="Create a new dataset for organizing documents.",
)
async def create_dataset(
    request: DatasetCreateRequest,
    repo: DatasetRepoDep,
    db: DbSession,
) -> DatasetResponse:
    """Create a new dataset."""
    # Check for duplicate name
    existing = await repo.get_by_name(request.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Dataset with name '{request.name}' already exists",
        )

    dataset = await repo.create(
        name=request.name,
        description=request.description,
        tags=request.tags,
        metadata_=request.metadata,
    )
    await db.commit()

    return DatasetResponse(
        id=UUID(dataset.id),
        name=dataset.name,
        description=dataset.description,
        document_count=dataset.document_count,
        total_size_bytes=dataset.total_size_bytes,
        tags=dataset.tags or [],
        metadata=dataset.metadata_ or {},
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
    )


@router.get(
    "",
    response_model=PaginatedResponse[DatasetSummaryResponse],
    summary="List datasets",
    description="List all datasets with pagination.",
)
async def list_datasets(
    repo: DatasetRepoDep,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> PaginatedResponse[DatasetSummaryResponse]:
    """List all datasets."""
    datasets = await repo.get_all(skip=skip, limit=limit)

    items = [
        DatasetSummaryResponse(
            id=UUID(d.id),
            name=d.name,
            description=d.description,
            document_count=d.document_count,
            total_size_bytes=d.total_size_bytes,
            created_at=d.created_at,
        )
        for d in datasets
    ]

    # Get total count
    all_datasets = await repo.get_all(skip=0, limit=10000)
    total = len(all_datasets)

    return PaginatedResponse(
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{dataset_id}",
    response_model=DatasetResponse,
    summary="Get dataset",
    description="Get a specific dataset by ID.",
)
async def get_dataset(
    dataset_id: UUID,
    repo: DatasetRepoDep,
) -> DatasetResponse:
    """Get a dataset by ID."""
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    return DatasetResponse(
        id=UUID(dataset.id),
        name=dataset.name,
        description=dataset.description,
        document_count=dataset.document_count,
        total_size_bytes=dataset.total_size_bytes,
        tags=dataset.tags or [],
        metadata=dataset.metadata_ or {},
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
    )


@router.patch(
    "/{dataset_id}",
    response_model=DatasetResponse,
    summary="Update dataset",
    description="Update a dataset's metadata.",
)
async def update_dataset(
    dataset_id: UUID,
    request: DatasetUpdateRequest,
    repo: DatasetRepoDep,
    db: DbSession,
) -> DatasetResponse:
    """Update a dataset."""
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    # Check for name conflict if updating name
    if request.name and request.name != dataset.name:
        existing = await repo.get_by_name(request.name)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Dataset with name '{request.name}' already exists",
            )

    # Build update dict
    update_data = {}
    if request.name is not None:
        update_data["name"] = request.name
    if request.description is not None:
        update_data["description"] = request.description
    if request.tags is not None:
        update_data["tags"] = request.tags
    if request.metadata is not None:
        update_data["metadata_"] = request.metadata

    if update_data:
        dataset = await repo.update(dataset_id, **update_data)
        await db.commit()

    return DatasetResponse(
        id=UUID(dataset.id),
        name=dataset.name,
        description=dataset.description,
        document_count=dataset.document_count,
        total_size_bytes=dataset.total_size_bytes,
        tags=dataset.tags or [],
        metadata=dataset.metadata_ or {},
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
    )


@router.delete(
    "/{dataset_id}",
    response_model=APIResponse,
    summary="Delete dataset",
    description="Delete a dataset and all its documents.",
)
async def delete_dataset(
    dataset_id: UUID,
    repo: DatasetRepoDep,
    db: DbSession,
) -> APIResponse:
    """Delete a dataset."""
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    await repo.delete(dataset_id)
    await db.commit()

    return APIResponse(
        success=True,
        message=f"Dataset {dataset_id} deleted",
    )
