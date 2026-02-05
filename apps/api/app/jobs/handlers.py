"""
Job handlers for specific job types.

Each handler implements the logic for a particular job type.
"""

import logging
from typing import Any, Callable, Coroutine
from uuid import UUID

from apps.api.app.domain.config import RAGConfig
from apps.api.app.domain.evaluation import EvaluationSet
from apps.api.app.services.rag import IndexService, EvaluationService

logger = logging.getLogger(__name__)


async def handle_index_build(
    index_id: UUID,
    dataset_id: UUID,
    config: RAGConfig,
    documents_info: list[dict[str, Any]],
    progress_callback: Callable[[int, str], Coroutine[Any, Any, None]] | None = None,
) -> dict[str, Any]:
    """
    Handle index building job.

    Args:
        index_id: Index to build
        dataset_id: Source dataset
        config: RAG configuration
        documents_info: Document metadata list
        progress_callback: Progress update callback

    Returns:
        Result dictionary with chunk_count and vector_dimension
    """
    logger.info(f"Building index {index_id} from dataset {dataset_id}")

    index_service = IndexService()

    # Wrapper for sync callback
    def sync_progress(pct: int, msg: str) -> None:
        if progress_callback:
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.create_task(progress_callback(pct, msg))
            except RuntimeError:
                pass

    chunk_count, vector_dimension = await index_service.build_index(
        index_id=index_id,
        dataset_id=dataset_id,
        config=config,
        documents_info=documents_info,
        progress_callback=sync_progress,
    )

    return {
        "chunk_count": chunk_count,
        "vector_dimension": vector_dimension,
        "index_id": str(index_id),
    }


async def handle_evaluation_run(
    evaluation_set: EvaluationSet,
    index_id: UUID,
    config: RAGConfig,
    k_values: list[int] | None = None,
    progress_callback: Callable[[int, str], Coroutine[Any, Any, None]] | None = None,
) -> dict[str, Any]:
    """
    Handle evaluation run job.

    Args:
        evaluation_set: Evaluation set to run
        index_id: Index to evaluate
        config: RAG configuration
        k_values: K values for metrics
        progress_callback: Progress update callback

    Returns:
        Result dictionary with metrics
    """
    logger.info(f"Running evaluation on index {index_id}")

    evaluation_service = EvaluationService()

    # Wrapper for sync callback
    def sync_progress(pct: int, msg: str) -> None:
        if progress_callback:
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.create_task(progress_callback(pct, msg))
            except RuntimeError:
                pass

    result = await evaluation_service.run_evaluation(
        evaluation_set=evaluation_set,
        index_id=index_id,
        config=config,
        k_values=k_values,
        progress_callback=sync_progress,
    )

    # Convert question results to dicts for JSON serialization
    question_results_dicts = []
    for qr in result.question_results:
        question_results_dicts.append({
            "question": qr.question,
            "expected_sources": qr.expected_sources,
            "retrieved_sources": qr.retrieved_sources,
            "retrieved_scores": qr.retrieved_scores,
            "is_hit": qr.is_hit,
            "recall": qr.recall,
            "reciprocal_rank": qr.reciprocal_rank,
            "latency_ms": qr.latency_ms,
            "generated_answer": qr.generated_answer,
            "expected_answer": qr.expected_answer,
            "answer_similarity": qr.answer_similarity,
        })

    return {
        "evaluation_set_id": str(result.evaluation_set_id),
        "index_id": str(result.index_id),
        "metrics": result.metrics.model_dump(),
        "question_results": question_results_dicts,
        "total_questions": result.total_questions,
        "successful_questions": result.successful_questions,
    }


async def handle_document_parse(
    document_id: UUID,
    file_path: str,
    document_type: str,
    progress_callback: Callable[[int, str], Coroutine[Any, Any, None]] | None = None,
) -> dict[str, Any]:
    """
    Handle document parsing job.

    Args:
        document_id: Document to parse
        file_path: Path to the document file
        document_type: Type of document
        progress_callback: Progress update callback

    Returns:
        Result dictionary with parsed content info including parsed_content_path
    """
    from pathlib import Path
    from apps.api.app.adapters.parser import ParserAdapter, DocumentType
    from apps.api.app.services.readers import save_parsed_content
    from apps.api.app.core.config import get_settings

    logger.info(f"Parsing document {document_id}")

    if progress_callback:
        await progress_callback(10, "Initializing parser")

    adapter = ParserAdapter()
    settings = get_settings()

    # Read file
    with open(file_path, "rb") as f:
        content = f.read()

    if progress_callback:
        await progress_callback(30, "Sending to parser service")

    # Parse document
    try:
        doc_type = DocumentType(document_type)
    except ValueError:
        doc_type = DocumentType.UNKNOWN

    result = await adapter.parse_file(
        file_content=content,
        filename=file_path.split("/")[-1],
        document_id=str(document_id),
        document_type=doc_type,
    )

    if not result.success:
        if progress_callback:
            await progress_callback(100, "Parsing failed")
        return {
            "document_id": str(document_id),
            "success": False,
            "chunk_count": 0,
            "page_count": 0,
            "error_message": result.error_message,
            "parsed_content_path": None,
        }

    if progress_callback:
        await progress_callback(80, "Saving parsed content")

    # Save parsed content to disk for reuse
    parsed_dir = Path(settings.parsed_dir)
    parsed_dir.mkdir(parents=True, exist_ok=True)
    parsed_content_path = parsed_dir / f"{document_id}.json"

    save_parsed_content(result, parsed_content_path)

    if progress_callback:
        await progress_callback(100, "Parsing complete")

    return {
        "document_id": str(document_id),
        "success": result.success,
        "chunk_count": result.total_chunks,
        "page_count": result.page_count,
        "error_message": result.error_message,
        "parsed_content_path": str(parsed_content_path),
    }
