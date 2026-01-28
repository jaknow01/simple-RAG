"""RAG Configuration API routes."""

import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from apps.api.app.api.deps import ConfigRepoDep, DbSession
from apps.api.app.domain.config import (
    ChunkingConfig,
    EmbeddingConfig,
    LLMConfig,
    RetrievalConfig,
)
from apps.api.app.schemas import (
    APIResponse,
    DefaultConfigResponse,
    PaginatedResponse,
    RAGConfigCreateRequest,
    RAGConfigResponse,
    RAGConfigSummaryResponse,
    RAGConfigUpdateRequest,
)

router = APIRouter(prefix="/configs", tags=["configurations"])
logger = logging.getLogger(__name__)


@router.get(
    "/defaults",
    response_model=DefaultConfigResponse,
    summary="Get default configuration",
    description="Get the default RAG configuration values.",
)
async def get_default_config() -> DefaultConfigResponse:
    """Get default configuration values."""
    return DefaultConfigResponse(
        chunking=ChunkingConfig(),
        embedding=EmbeddingConfig(),
        retrieval=RetrievalConfig(),
        llm=LLMConfig(),
    )


@router.post(
    "",
    response_model=RAGConfigResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create configuration",
    description="Create a new RAG configuration.",
)
async def create_config(
    request: RAGConfigCreateRequest,
    repo: ConfigRepoDep,
    db: DbSession,
) -> RAGConfigResponse:
    """Create a new RAG configuration."""
    # Check for duplicate name
    existing = await repo.get_by_name(request.name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Configuration with name '{request.name}' already exists",
        )

    config = await repo.create(
        name=request.name,
        description=request.description,
        chunking=request.chunking.model_dump(),
        embedding=request.embedding.model_dump(),
        retrieval=request.retrieval.model_dump(),
        llm=request.llm.model_dump(),
        is_mutable=True,
    )
    await db.commit()

    return RAGConfigResponse(
        id=UUID(config.id),
        name=config.name,
        description=config.description,
        is_mutable=config.is_mutable,
        chunking=ChunkingConfig.model_validate(config.chunking),
        embedding=EmbeddingConfig.model_validate(config.embedding),
        retrieval=RetrievalConfig.model_validate(config.retrieval),
        llm=LLMConfig.model_validate(config.llm),
        created_at=config.created_at,
        updated_at=config.updated_at,
    )


@router.get(
    "",
    response_model=PaginatedResponse[RAGConfigSummaryResponse],
    summary="List configurations",
    description="List all RAG configurations with pagination.",
)
async def list_configs(
    repo: ConfigRepoDep,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> PaginatedResponse[RAGConfigSummaryResponse]:
    """List all configurations."""
    configs = await repo.get_all(skip=skip, limit=limit)

    items = [
        RAGConfigSummaryResponse(
            id=UUID(c.id),
            name=c.name,
            description=c.description,
            is_mutable=c.is_mutable,
            chunking_strategy=ChunkingConfig.model_validate(c.chunking).strategy,
            embedding_provider=EmbeddingConfig.model_validate(c.embedding).provider,
            retrieval_mode=RetrievalConfig.model_validate(c.retrieval).mode,
            created_at=c.created_at,
        )
        for c in configs
    ]

    all_configs = await repo.get_all(skip=0, limit=10000)
    total = len(all_configs)

    return PaginatedResponse(
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{config_id}",
    response_model=RAGConfigResponse,
    summary="Get configuration",
    description="Get a specific RAG configuration by ID.",
)
async def get_config(
    config_id: UUID,
    repo: ConfigRepoDep,
) -> RAGConfigResponse:
    """Get a configuration by ID."""
    config = await repo.get_by_id(config_id)
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration {config_id} not found",
        )

    return RAGConfigResponse(
        id=UUID(config.id),
        name=config.name,
        description=config.description,
        is_mutable=config.is_mutable,
        chunking=ChunkingConfig.model_validate(config.chunking),
        embedding=EmbeddingConfig.model_validate(config.embedding),
        retrieval=RetrievalConfig.model_validate(config.retrieval),
        llm=LLMConfig.model_validate(config.llm),
        created_at=config.created_at,
        updated_at=config.updated_at,
    )


@router.patch(
    "/{config_id}",
    response_model=RAGConfigResponse,
    summary="Update configuration",
    description="Update a RAG configuration. Only mutable configs can be updated.",
)
async def update_config(
    config_id: UUID,
    request: RAGConfigUpdateRequest,
    repo: ConfigRepoDep,
    db: DbSession,
) -> RAGConfigResponse:
    """Update a configuration."""
    config = await repo.get_by_id(config_id)
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration {config_id} not found",
        )

    if not config.is_mutable:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Configuration is immutable (used in an index)",
        )

    # Check for name conflict
    if request.name and request.name != config.name:
        existing = await repo.get_by_name(request.name)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Configuration with name '{request.name}' already exists",
            )

    # Build update dict
    update_data = {}
    if request.name is not None:
        update_data["name"] = request.name
    if request.description is not None:
        update_data["description"] = request.description
    if request.chunking is not None:
        update_data["chunking"] = request.chunking.model_dump()
    if request.embedding is not None:
        update_data["embedding"] = request.embedding.model_dump()
    if request.retrieval is not None:
        update_data["retrieval"] = request.retrieval.model_dump()
    if request.llm is not None:
        update_data["llm"] = request.llm.model_dump()

    if update_data:
        config = await repo.update(config_id, **update_data)
        await db.commit()

    return RAGConfigResponse(
        id=UUID(config.id),
        name=config.name,
        description=config.description,
        is_mutable=config.is_mutable,
        chunking=ChunkingConfig.model_validate(config.chunking),
        embedding=EmbeddingConfig.model_validate(config.embedding),
        retrieval=RetrievalConfig.model_validate(config.retrieval),
        llm=LLMConfig.model_validate(config.llm),
        created_at=config.created_at,
        updated_at=config.updated_at,
    )


@router.post(
    "/{config_id}/clone",
    response_model=RAGConfigResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Clone configuration",
    description="Create a copy of an existing configuration.",
)
async def clone_config(
    config_id: UUID,
    repo: ConfigRepoDep,
    db: DbSession,
    name: str = Query(..., min_length=1, max_length=255),
) -> RAGConfigResponse:
    """Clone a configuration."""
    config = await repo.get_by_id(config_id)
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration {config_id} not found",
        )

    # Check for duplicate name
    existing = await repo.get_by_name(name)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Configuration with name '{name}' already exists",
        )

    new_config = await repo.create(
        name=name,
        description=f"Clone of {config.name}",
        chunking=config.chunking,
        embedding=config.embedding,
        retrieval=config.retrieval,
        llm=config.llm,
        is_mutable=True,
    )
    await db.commit()

    return RAGConfigResponse(
        id=UUID(new_config.id),
        name=new_config.name,
        description=new_config.description,
        is_mutable=new_config.is_mutable,
        chunking=ChunkingConfig.model_validate(new_config.chunking),
        embedding=EmbeddingConfig.model_validate(new_config.embedding),
        retrieval=RetrievalConfig.model_validate(new_config.retrieval),
        llm=LLMConfig.model_validate(new_config.llm),
        created_at=new_config.created_at,
        updated_at=new_config.updated_at,
    )


@router.delete(
    "/{config_id}",
    response_model=APIResponse,
    summary="Delete configuration",
    description="Delete a RAG configuration. Only mutable configs can be deleted.",
)
async def delete_config(
    config_id: UUID,
    repo: ConfigRepoDep,
    db: DbSession,
) -> APIResponse:
    """Delete a configuration."""
    config = await repo.get_by_id(config_id)
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Configuration {config_id} not found",
        )

    if not config.is_mutable:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Configuration is immutable (used in an index)",
        )

    await repo.delete(config_id)
    await db.commit()

    return APIResponse(
        success=True,
        message=f"Configuration {config_id} deleted",
    )
