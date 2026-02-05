"""Evaluation API routes."""

import json
import logging
import re
from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status

from apps.api.app.api.deps import (
    ConfigRepoDep,
    DatasetRepoDep,
    DbSession,
    EvalRunRepoDep,
    EvalSetRepoDep,
    IndexRepoDep,
    JobRepoDep,
    JobRunnerDep,
)
from apps.api.app.domain.config import (
    ChunkingConfig,
    EmbeddingConfig,
    LLMConfig,
    RAGConfig,
    RetrievalConfig,
)
from apps.api.app.domain.evaluation import (
    EvaluationMetrics,
    EvaluationQuestion,
    EvaluationSet,
)
from apps.api.app.domain.index import IndexStatus
from apps.api.app.domain.job import JobStatus, JobType
from apps.api.app.jobs import handle_evaluation_run
from apps.api.app.schemas import (
    APIResponse,
    EvaluationCompareRequest,
    EvaluationCompareResponse,
    EvaluationRunRequest,
    EvaluationRunResponse,
    EvaluationRunStartResponse,
    EvaluationRunSummaryResponse,
    EvaluationSetCreateRequest,
    EvaluationSetResponse,
    EvaluationSetSummaryResponse,
    EvaluationSetUpdateRequest,
    PaginatedResponse,
)

router = APIRouter(prefix="/evaluations", tags=["evaluations"])
logger = logging.getLogger(__name__)


# ============== Helper Functions ==============


def _extract_sources_from_text(text: str) -> list[str]:
    """Extract source document names from reference answer text."""
    if not text:
        return []

    # Look for "SOURCE(S): ..." or "SOURCES: ..." pattern
    sources = []

    # Pattern 1: SOURCE(S): file1.pdf, file2.pdf
    match = re.search(r'SOURCE\(S\):\s*(.+?)(?:\n|$)', text, re.IGNORECASE)
    if match:
        sources_text = match.group(1)
        # Split by comma and clean up
        sources = [s.strip().strip('"\'') for s in sources_text.split(',')]
    else:
        # Pattern 2: Look for (SOURCE: file.pdf) inline
        inline_matches = re.findall(r'\(SOURCE:\s*([^)]+)\)', text, re.IGNORECASE)
        if inline_matches:
            sources = [s.strip().strip('"\'') for s in inline_matches]

    # Remove duplicates while preserving order
    seen = set()
    unique_sources = []
    for source in sources:
        if source and source not in seen:
            seen.add(source)
            unique_sources.append(source)

    return unique_sources


def _convert_rag_dataset_format(data: dict[str, Any]) -> list[EvaluationQuestion]:
    """
    Convert rag_dataset.json format to EvaluationQuestion objects.

    Input format:
    {
        "examples": [
            {
                "query": "...",
                "query_by": {...},
                "reference_contexts": null,
                "reference_answer": "...",
                "reference_answer_by": {...}
            }
        ]
    }

    Output: list[EvaluationQuestion]
    """
    if "examples" not in data:
        raise ValueError("Invalid format: missing 'examples' field")

    questions = []
    for example in data["examples"]:
        query = example.get("query")
        if not query:
            logger.warning("Skipping example with no query")
            continue

        reference_answer = example.get("reference_answer")

        # Extract sources from reference_contexts or reference_answer
        expected_sources = []

        # First try reference_contexts
        if example.get("reference_contexts"):
            contexts = example["reference_contexts"]
            if isinstance(contexts, list):
                expected_sources = contexts
            elif isinstance(contexts, str):
                expected_sources = [contexts]

        # If no reference_contexts, extract from reference_answer
        if not expected_sources and reference_answer:
            expected_sources = _extract_sources_from_text(reference_answer)

        # Create EvaluationQuestion
        questions.append(
            EvaluationQuestion(
                question=query,
                expected_sources=expected_sources,
                expected_answer=reference_answer,
            )
        )

    logger.info(f"Converted {len(questions)} questions from rag_dataset format")
    return questions


# ============== Evaluation Sets ==============


@router.post(
    "/sets",
    response_model=EvaluationSetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create evaluation set",
    description="Create a new evaluation set with questions.",
)
async def create_evaluation_set(
    request: EvaluationSetCreateRequest,
    eval_set_repo: EvalSetRepoDep,
    dataset_repo: DatasetRepoDep,
    db: DbSession,
) -> EvaluationSetResponse:
    """Create an evaluation set."""
    # Verify dataset exists
    dataset = await dataset_repo.get_by_id(request.dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {request.dataset_id} not found",
        )

    # Create evaluation set
    questions_data = [q.model_dump() for q in request.questions]

    logger.info(f"Creating evaluation set with metadata: {request.metadata}")

    eval_set = await eval_set_repo.create(
        name=request.name,
        description=request.description,
        dataset_id=request.dataset_id,
        questions=questions_data,
        metadata_=request.metadata if request.metadata else {},
    )
    await db.commit()

    logger.info(f"Created evaluation set, stored metadata: {eval_set.metadata_}")

    return EvaluationSetResponse(
        id=UUID(eval_set.id),
        name=eval_set.name,
        description=eval_set.description,
        dataset_id=UUID(eval_set.dataset_id),
        questions=request.questions,
        question_count=len(request.questions),
        metadata=eval_set.metadata_ or {},
        created_at=eval_set.created_at,
        updated_at=eval_set.updated_at,
    )


@router.get(
    "/sets",
    response_model=PaginatedResponse[EvaluationSetSummaryResponse],
    summary="List evaluation sets",
    description="List all evaluation sets with pagination.",
)
async def list_evaluation_sets(
    eval_set_repo: EvalSetRepoDep,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    dataset_id: UUID | None = Query(None, description="Filter by dataset"),
) -> PaginatedResponse[EvaluationSetSummaryResponse]:
    """List evaluation sets."""
    if dataset_id:
        eval_sets = await eval_set_repo.get_by_dataset(
            dataset_id, skip=skip, limit=limit
        )
        all_sets = await eval_set_repo.get_by_dataset(dataset_id, skip=0, limit=10000)
    else:
        eval_sets = await eval_set_repo.get_all(skip=skip, limit=limit)
        all_sets = await eval_set_repo.get_all(skip=0, limit=10000)

    items = [
        EvaluationSetSummaryResponse(
            id=UUID(s.id),
            name=s.name,
            description=s.description,
            dataset_id=UUID(s.dataset_id),
            question_count=len(s.questions) if s.questions else 0,
            metadata=s.metadata_ or {},
            created_at=s.created_at,
        )
        for s in eval_sets
    ]

    return PaginatedResponse(
        items=items,
        total=len(all_sets),
        skip=skip,
        limit=limit,
    )


@router.get(
    "/sets/{eval_set_id}",
    response_model=EvaluationSetResponse,
    summary="Get evaluation set",
    description="Get a specific evaluation set by ID.",
)
async def get_evaluation_set(
    eval_set_id: UUID,
    eval_set_repo: EvalSetRepoDep,
) -> EvaluationSetResponse:
    """Get an evaluation set."""
    eval_set = await eval_set_repo.get_by_id(eval_set_id)
    if not eval_set:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation set {eval_set_id} not found",
        )

    from apps.api.app.domain.evaluation import EvaluationQuestion

    questions = [
        EvaluationQuestion.model_validate(q) for q in (eval_set.questions or [])
    ]

    return EvaluationSetResponse(
        id=UUID(eval_set.id),
        name=eval_set.name,
        description=eval_set.description,
        dataset_id=UUID(eval_set.dataset_id),
        questions=questions,
        question_count=len(questions),
        metadata=eval_set.metadata_ or {},
        created_at=eval_set.created_at,
        updated_at=eval_set.updated_at,
    )


@router.patch(
    "/sets/{eval_set_id}",
    response_model=EvaluationSetResponse,
    summary="Update evaluation set",
    description="Update an evaluation set.",
)
async def update_evaluation_set(
    eval_set_id: UUID,
    request: EvaluationSetUpdateRequest,
    eval_set_repo: EvalSetRepoDep,
    db: DbSession,
) -> EvaluationSetResponse:
    """Update an evaluation set."""
    eval_set = await eval_set_repo.get_by_id(eval_set_id)
    if not eval_set:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation set {eval_set_id} not found",
        )

    update_data = {}
    if request.name is not None:
        update_data["name"] = request.name
    if request.description is not None:
        update_data["description"] = request.description
    if request.questions is not None:
        update_data["questions"] = [q.model_dump() for q in request.questions]

    if update_data:
        eval_set = await eval_set_repo.update(eval_set_id, **update_data)
        await db.commit()

    from apps.api.app.domain.evaluation import EvaluationQuestion

    questions = [
        EvaluationQuestion.model_validate(q) for q in (eval_set.questions or [])
    ]

    return EvaluationSetResponse(
        id=UUID(eval_set.id),
        name=eval_set.name,
        description=eval_set.description,
        dataset_id=UUID(eval_set.dataset_id),
        questions=questions,
        question_count=len(questions),
        metadata=eval_set.metadata_ or {},
        created_at=eval_set.created_at,
        updated_at=eval_set.updated_at,
    )


@router.delete(
    "/sets/{eval_set_id}",
    response_model=APIResponse,
    summary="Delete evaluation set",
    description="Delete an evaluation set.",
)
async def delete_evaluation_set(
    eval_set_id: UUID,
    eval_set_repo: EvalSetRepoDep,
    db: DbSession,
) -> APIResponse:
    """Delete an evaluation set."""
    eval_set = await eval_set_repo.get_by_id(eval_set_id)
    if not eval_set:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation set {eval_set_id} not found",
        )

    await eval_set_repo.delete(eval_set_id)
    await db.commit()

    return APIResponse(
        success=True,
        message=f"Evaluation set {eval_set_id} deleted",
    )


@router.post(
    "/sets/upload-json",
    response_model=EvaluationSetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload evaluation set from JSON",
    description="Upload a JSON file containing evaluation questions. "
    "Supports both standard format and rag_dataset.json format.",
)
async def upload_evaluation_json(
    file: UploadFile = File(...),
    name: str = Query(..., description="Name for the evaluation set"),
    description: str | None = Query(None, description="Description"),
    dataset_id: UUID = Query(..., description="Associated dataset ID"),
    metadata: str | None = Query(None, description="JSON string of metadata to attach"),
    eval_set_repo: EvalSetRepoDep = None,
    dataset_repo: DatasetRepoDep = None,
    db: DbSession = None,
) -> EvaluationSetResponse:
    """Upload an evaluation set from JSON file."""
    # Verify dataset exists
    dataset = await dataset_repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    # Read and parse JSON file
    try:
        content = await file.read()
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid JSON file: {e}",
        )

    # Detect format and convert
    questions: list[EvaluationQuestion] = []

    if "examples" in data:
        # rag_dataset.json format
        logger.info("Detected rag_dataset.json format")
        try:
            questions = _convert_rag_dataset_format(data)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to convert rag_dataset format: {e}",
            )
    elif "questions" in data:
        # Standard format
        logger.info("Detected standard format")
        try:
            questions = [
                EvaluationQuestion.model_validate(q) for q in data["questions"]
            ]
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid question format: {e}",
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unknown JSON format. Expected 'examples' (rag_dataset) or 'questions' field.",
        )

    # Extract metadata from file if present
    file_metadata = data.get("metadata", {})
    
    # Merge with metadata from query parameter (query param takes precedence)
    combined_metadata = {**file_metadata}
    if metadata:
        try:
            query_metadata = json.loads(metadata)
            combined_metadata.update(query_metadata)
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse metadata query parameter: {metadata}")

    # Create evaluation set
    questions_data = [q.model_dump() for q in questions]

    eval_set = await eval_set_repo.create(
        name=name,
        description=description,
        dataset_id=dataset_id,
        questions=questions_data,
        metadata_=combined_metadata,
    )
    await db.commit()

    logger.info(
        f"Created evaluation set '{name}' from uploaded JSON with {len(questions)} questions"
    )

    return EvaluationSetResponse(
        id=UUID(eval_set.id),
        name=eval_set.name,
        description=eval_set.description,
        dataset_id=UUID(eval_set.dataset_id),
        questions=questions,
        question_count=len(questions),
        metadata=eval_set.metadata_ or {},
        created_at=eval_set.created_at,
        updated_at=eval_set.updated_at,
    )


# ============== Evaluation Runs ==============


@router.post(
    "/run",
    response_model=EvaluationRunStartResponse,
    summary="Run evaluation",
    description="Run an evaluation set against an index.",
)
async def run_evaluation(
    request: EvaluationRunRequest,
    eval_set_repo: EvalSetRepoDep,
    eval_run_repo: EvalRunRepoDep,
    index_repo: IndexRepoDep,
    job_repo: JobRepoDep,
    job_runner: JobRunnerDep,
    db: DbSession,
) -> EvaluationRunStartResponse:
    """Run an evaluation."""
    # Verify evaluation set
    eval_set = await eval_set_repo.get_by_id(request.evaluation_set_id)
    if not eval_set:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation set {request.evaluation_set_id} not found",
        )

    # Verify index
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

    # Create evaluation run record
    eval_run = await eval_run_repo.create(
        evaluation_set_id=request.evaluation_set_id,
        index_id=request.index_id,
        metrics={},
        index_config_snapshot=index.config_snapshot,
    )
    await db.commit()

    # Build RAGConfig from snapshot
    config_snapshot = index.config_snapshot
    rag_config = RAGConfig(
        chunking=ChunkingConfig.model_validate(config_snapshot["chunking"]),
        embedding=EmbeddingConfig.model_validate(config_snapshot["embedding"]),
        retrieval=RetrievalConfig.model_validate(config_snapshot["retrieval"]),
        llm=LLMConfig.model_validate(config_snapshot["llm"]),
    )

    # Build EvaluationSet domain object
    from apps.api.app.domain.evaluation import EvaluationQuestion

    eval_set_domain = EvaluationSet(
        id=UUID(eval_set.id),
        name=eval_set.name,
        description=eval_set.description,
        dataset_id=UUID(eval_set.dataset_id),
        questions=[
            EvaluationQuestion.model_validate(q) for q in (eval_set.questions or [])
        ],
        created_at=eval_set.created_at,
        updated_at=eval_set.updated_at,
    )

    if request.async_processing:
        # Create job
        job = await job_repo.create(
            job_type=JobType.EVALUATION_RUN.value,
            status=JobStatus.PENDING.value,
            target_id=UUID(eval_run.id),
            target_type="evaluation_run",
        )
        await db.commit()

        # Update eval run with job_id
        await eval_run_repo.update(UUID(eval_run.id), job_id=str(job.id))
        await db.commit()

        # Submit to job runner
        async def on_start():
            await job_repo.update(
                UUID(job.id),
                status=JobStatus.RUNNING.value,
                started_at=datetime.utcnow(),
            )
            await db.commit()

        async def on_progress(pct: int, msg: str):
            await job_repo.update(
                UUID(job.id),
                progress=pct,
                progress_message=msg,
            )
            await db.commit()

        async def on_complete(result: dict):
            await job_repo.update(
                UUID(job.id),
                status=JobStatus.SUCCEEDED.value,
                progress=100,
                result=result,
                completed_at=datetime.utcnow(),
            )
            await eval_run_repo.update(
                UUID(eval_run.id),
                metrics=result.get("metrics", {}),
                detailed_results=result.get("question_results", []),
            )
            await db.commit()

        async def on_error(msg: str, tb: str):
            await job_repo.update(
                UUID(job.id),
                status=JobStatus.FAILED.value,
                error_message=msg,
                error_traceback=tb,
                completed_at=datetime.utcnow(),
            )
            await db.commit()

        await job_runner.submit_job(
            job_id=UUID(job.id),
            job_type=JobType.EVALUATION_RUN,
            job_func=handle_evaluation_run,
            on_start=on_start,
            on_progress=on_progress,
            on_complete=on_complete,
            on_error=on_error,
            evaluation_set=eval_set_domain,
            index_id=request.index_id,
            config=rag_config,
            k_values=request.k_values,
        )

        return EvaluationRunStartResponse(
            run_id=UUID(eval_run.id),
            job_id=UUID(job.id),
            status="running",
            message="Evaluation started",
        )
    else:
        # Synchronous evaluation
        try:
            result = await handle_evaluation_run(
                evaluation_set=eval_set_domain,
                index_id=request.index_id,
                config=rag_config,
                k_values=request.k_values,
            )

            await eval_run_repo.update(
                UUID(eval_run.id),
                metrics=result.get("metrics", {}),
            )
            await db.commit()

            return EvaluationRunStartResponse(
                run_id=UUID(eval_run.id),
                status="completed",
                message="Evaluation completed",
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Evaluation failed: {e}",
            )


@router.get(
    "/runs",
    response_model=PaginatedResponse[EvaluationRunSummaryResponse],
    summary="List evaluation runs",
    description="List all evaluation runs with pagination.",
)
async def list_evaluation_runs(
    eval_run_repo: EvalRunRepoDep,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    index_id: UUID | None = Query(None, description="Filter by index"),
    eval_set_id: UUID | None = Query(None, description="Filter by evaluation set"),
) -> PaginatedResponse[EvaluationRunSummaryResponse]:
    """List evaluation runs."""
    if index_id:
        runs = await eval_run_repo.get_by_index(index_id, skip=skip, limit=limit)
        all_runs = await eval_run_repo.get_by_index(index_id, skip=0, limit=10000)
    elif eval_set_id:
        runs = await eval_run_repo.get_by_evaluation_set(
            eval_set_id, skip=skip, limit=limit
        )
        all_runs = await eval_run_repo.get_by_evaluation_set(
            eval_set_id, skip=0, limit=10000
        )
    else:
        runs = await eval_run_repo.get_all(skip=skip, limit=limit)
        all_runs = await eval_run_repo.get_all(skip=0, limit=10000)

    items = [
        EvaluationRunSummaryResponse(
            id=UUID(r.id),
            evaluation_set_id=UUID(r.evaluation_set_id),
            index_id=UUID(r.index_id),
            metrics=EvaluationMetrics.model_validate(r.metrics)
            if r.metrics
            else EvaluationMetrics(),
            created_at=r.created_at,
        )
        for r in runs
    ]

    return PaginatedResponse(
        items=items,
        total=len(all_runs),
        skip=skip,
        limit=limit,
    )


@router.get(
    "/runs/{run_id}",
    response_model=EvaluationRunResponse,
    summary="Get evaluation run",
    description="Get a specific evaluation run by ID.",
)
async def get_evaluation_run(
    run_id: UUID,
    eval_run_repo: EvalRunRepoDep,
) -> EvaluationRunResponse:
    """Get an evaluation run."""
    run = await eval_run_repo.get_by_id(run_id)
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation run {run_id} not found",
        )

    return EvaluationRunResponse(
        id=UUID(run.id),
        evaluation_set_id=UUID(run.evaluation_set_id),
        index_id=UUID(run.index_id),
        job_id=UUID(run.job_id) if run.job_id else None,
        metrics=EvaluationMetrics.model_validate(run.metrics)
        if run.metrics
        else EvaluationMetrics(),
        detailed_results=run.detailed_results or [],
        index_config_snapshot=run.index_config_snapshot,
        created_at=run.created_at,
        updated_at=run.updated_at,
    )


@router.post(
    "/compare",
    response_model=EvaluationCompareResponse,
    summary="Compare indexes",
    description="Compare multiple indexes on the same evaluation set.",
)
async def compare_indexes(
    request: EvaluationCompareRequest,
    eval_set_repo: EvalSetRepoDep,
    index_repo: IndexRepoDep,
) -> EvaluationCompareResponse:
    """Compare multiple indexes."""
    # Verify evaluation set
    eval_set = await eval_set_repo.get_by_id(request.evaluation_set_id)
    if not eval_set:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation set {request.evaluation_set_id} not found",
        )

    # Verify all indexes
    indexes = []
    configs = []
    for index_id in request.index_ids:
        index = await index_repo.get_by_id(index_id)
        if not index:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Index {index_id} not found",
            )
        if index.status != IndexStatus.READY.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Index {index_id} is not ready",
            )
        indexes.append(index)

        config_snapshot = index.config_snapshot
        rag_config = RAGConfig(
            chunking=ChunkingConfig.model_validate(config_snapshot["chunking"]),
            embedding=EmbeddingConfig.model_validate(config_snapshot["embedding"]),
            retrieval=RetrievalConfig.model_validate(config_snapshot["retrieval"]),
            llm=LLMConfig.model_validate(config_snapshot["llm"]),
        )
        configs.append(rag_config)

    # Build evaluation set domain object
    from apps.api.app.domain.evaluation import EvaluationQuestion

    eval_set_domain = EvaluationSet(
        id=UUID(eval_set.id),
        name=eval_set.name,
        description=eval_set.description,
        dataset_id=UUID(eval_set.dataset_id),
        questions=[
            EvaluationQuestion.model_validate(q) for q in (eval_set.questions or [])
        ],
        created_at=eval_set.created_at,
        updated_at=eval_set.updated_at,
    )

    # Run comparison
    from apps.api.app.services.rag import EvaluationService

    eval_service = EvaluationService()

    try:
        results = await eval_service.compare_indexes(
            evaluation_set=eval_set_domain,
            index_ids=request.index_ids,
            configs=configs,
            k_values=request.k_values,
        )

        # Convert results to response format
        metrics_dict = {
            str(index_id): result.metrics for index_id, result in results.items()
        }

        # Find best index by MRR
        best_index_id = None
        best_mrr = 0.0
        for index_id, metrics in metrics_dict.items():
            if metrics.mrr > best_mrr:
                best_mrr = metrics.mrr
                best_index_id = UUID(index_id)

        return EvaluationCompareResponse(
            evaluation_set_id=request.evaluation_set_id,
            results=metrics_dict,
            best_index_id=best_index_id,
            comparison_summary=f"Best index by MRR: {best_index_id} (MRR: {best_mrr:.4f})",
        )

    except Exception as e:
        logger.error(f"Comparison failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Comparison failed: {e}",
        )
