"""Query API routes for RAG queries."""

import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from apps.api.app.api.deps import ConfigRepoDep, IndexRepoDep
from apps.api.app.domain.config import (
    ChunkingConfig,
    EmbeddingConfig,
    LLMConfig,
    RAGConfig,
    RetrievalConfig,
)
from apps.api.app.domain.index import IndexStatus
from apps.api.app.schemas import (
    ChatRequest,
    ChatResponse,
    ChatMessage,
    QueryRequest,
    QueryResponse,
    RetrievalOnlyResponse,
    RetrievedChunk,
    SimilaritySearchRequest,
    SimilaritySearchResponse,
)
from apps.api.app.services.rag import QueryService

router = APIRouter(prefix="/query", tags=["queries"])
logger = logging.getLogger(__name__)


def _get_rag_config(config_snapshot: dict) -> RAGConfig:
    """Build RAGConfig from snapshot."""
    return RAGConfig(
        chunking=ChunkingConfig.model_validate(config_snapshot["chunking"]),
        embedding=EmbeddingConfig.model_validate(config_snapshot["embedding"]),
        retrieval=RetrievalConfig.model_validate(config_snapshot["retrieval"]),
        llm=LLMConfig.model_validate(config_snapshot["llm"]),
    )


@router.post(
    "",
    response_model=QueryResponse,
    summary="RAG Query",
    description="Query an index using RAG (retrieval + generation).",
)
async def rag_query(
    request: QueryRequest,
    index_repo: IndexRepoDep,
    config_repo: ConfigRepoDep,
) -> QueryResponse:
    """Execute a RAG query."""
    # Get index
    index = await index_repo.get_by_id(request.index_id)
    if not index:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Index {request.index_id} not found",
        )

    if index.status != IndexStatus.READY.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Index is not ready (status: {index.status})",
        )

    # Get config
    if request.config_id:
        config = await config_repo.get_by_id(request.config_id)
        if not config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Configuration {request.config_id} not found",
            )
        rag_config = RAGConfig(
            chunking=ChunkingConfig.model_validate(config.chunking),
            embedding=EmbeddingConfig.model_validate(config.embedding),
            retrieval=RetrievalConfig.model_validate(config.retrieval),
            llm=LLMConfig.model_validate(config.llm),
        )
    else:
        # Use index config snapshot
        rag_config = _get_rag_config(index.config_snapshot)

    # Override top_k if specified
    if request.top_k:
        rag_config.retrieval.top_k = request.top_k

    # Execute query
    query_service = QueryService()

    try:
        result = await query_service.query(
            index_id=request.index_id,
            query=request.query,
            config=rag_config,
            generate_answer=request.generate_answer,
        )

        if request.generate_answer:
            # Full RAG query result
            chunks = [
                RetrievedChunk(
                    text=node.node.get_content()[:2000],
                    score=node.score,
                    node_id=node.node.node_id,
                    metadata=node.node.metadata,
                )
                for node in result.source_nodes
            ]

            return QueryResponse(
                query=result.query,
                answer=result.answer,
                chunks=chunks,
                metadata=result.metadata,
            )
        else:
            # Retrieval only
            chunks = [
                RetrievedChunk(
                    text=node.node.get_content()[:2000],
                    score=node.score,
                    node_id=node.node.node_id,
                    metadata=node.node.metadata,
                )
                for node in result.nodes
            ]

            return QueryResponse(
                query=result.query,
                answer=None,
                chunks=chunks,
                metadata=result.metadata,
            )

    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query failed: {e}",
        )


@router.post(
    "/retrieve",
    response_model=RetrievalOnlyResponse,
    summary="Retrieval only",
    description="Retrieve relevant chunks without generating an answer.",
)
async def retrieve_only(
    request: QueryRequest,
    index_repo: IndexRepoDep,
    config_repo: ConfigRepoDep,
) -> RetrievalOnlyResponse:
    """Retrieve without generating."""
    # Force generate_answer to False
    request.generate_answer = False

    result = await rag_query(request, index_repo, config_repo)

    return RetrievalOnlyResponse(
        query=result.query,
        chunks=result.chunks,
        metadata=result.metadata,
    )


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Chat",
    description="Chat interface with conversation history.",
)
async def chat(
    request: ChatRequest,
    index_repo: IndexRepoDep,
    config_repo: ConfigRepoDep,
) -> ChatResponse:
    """Chat with conversation history."""
    # Get index
    index = await index_repo.get_by_id(request.index_id)
    if not index:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Index {request.index_id} not found",
        )

    if index.status != IndexStatus.READY.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Index is not ready (status: {index.status})",
        )

    # Get config
    if request.config_id:
        config = await config_repo.get_by_id(request.config_id)
        if not config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Configuration {request.config_id} not found",
            )
        rag_config = RAGConfig(
            chunking=ChunkingConfig.model_validate(config.chunking),
            embedding=EmbeddingConfig.model_validate(config.embedding),
            retrieval=RetrievalConfig.model_validate(config.retrieval),
            llm=LLMConfig.model_validate(config.llm),
        )
    else:
        rag_config = _get_rag_config(index.config_snapshot)

    # Convert messages
    messages = [
        {"role": m.role, "content": m.content}
        for m in request.messages
    ]

    # Execute chat
    query_service = QueryService()

    try:
        result = await query_service.chat(
            index_id=request.index_id,
            messages=messages,
            config=rag_config,
        )

        sources = [
            RetrievedChunk(
                text=node.node.get_content()[:2000],
                score=node.score,
                node_id=node.node.node_id,
                metadata=node.node.metadata,
            )
            for node in result.source_nodes
        ]

        return ChatResponse(
            message=ChatMessage(role="assistant", content=result.answer),
            sources=sources,
            metadata=result.metadata,
        )

    except Exception as e:
        logger.error(f"Chat failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat failed: {e}",
        )


@router.post(
    "/similarity",
    response_model=SimilaritySearchResponse,
    summary="Similarity search",
    description="Direct similarity search in the vector store.",
)
async def similarity_search(
    request: SimilaritySearchRequest,
    index_repo: IndexRepoDep,
) -> SimilaritySearchResponse:
    """Direct similarity search."""
    # Get index
    index = await index_repo.get_by_id(request.index_id)
    if not index:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Index {request.index_id} not found",
        )

    if index.status != IndexStatus.READY.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Index is not ready (status: {index.status})",
        )

    # Build config from snapshot
    rag_config = _get_rag_config(index.config_snapshot)
    rag_config.retrieval.top_k = request.top_k

    # Execute retrieval
    query_service = QueryService()

    try:
        result = await query_service.retrieve_only(
            index_id=request.index_id,
            query=request.query,
            config=rag_config,
            top_k=request.top_k,
        )

        # Filter by score threshold if specified
        nodes = result.nodes
        if request.score_threshold:
            nodes = [n for n in nodes if (n.score or 0) >= request.score_threshold]

        results = [
            RetrievedChunk(
                text=node.node.get_content(),
                score=node.score,
                node_id=node.node.node_id,
                metadata=node.node.metadata,
            )
            for node in nodes
        ]

        return SimilaritySearchResponse(
            query=request.query,
            results=results,
            total_results=len(results),
        )

    except Exception as e:
        logger.error(f"Similarity search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Similarity search failed: {e}",
        )
