"""Document API routes."""

import hashlib
import logging
import os
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status

from apps.api.app.api.deps import (
    DatasetRepoDep,
    DbSession,
    DocumentRepoDep,
    JobRepoDep,
    JobRunnerDep,
    SettingsDep,
)
from apps.api.app.domain.document import DocumentStatus, DocumentType
from apps.api.app.domain.job import JobStatus, JobType
from apps.api.app.jobs import handle_document_parse
from apps.api.app.schemas import (
    APIResponse,
    DocumentParseRequest,
    DocumentParseResponse,
    DocumentResponse,
    DocumentSummaryResponse,
    DocumentUploadResponse,
    PaginatedResponse,
)

router = APIRouter(prefix="/documents", tags=["documents"])
logger = logging.getLogger(__name__)


def get_document_type(filename: str) -> DocumentType:
    """Determine document type from filename."""
    ext = Path(filename).suffix.lower()
    type_map = {
        ".pdf": DocumentType.PDF,
        ".txt": DocumentType.TXT,
        ".md": DocumentType.MD,
        ".csv": DocumentType.CSV,
        ".json": DocumentType.JSON,
        ".html": DocumentType.HTML,
        ".htm": DocumentType.HTML,
        ".docx": DocumentType.DOCX,
    }
    return type_map.get(ext, DocumentType.UNKNOWN)


def compute_file_hash(content: bytes) -> str:
    """Compute SHA-256 hash of file content."""
    return hashlib.sha256(content).hexdigest()


@router.post(
    "/upload/{dataset_id}",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload document",
    description="Upload a document to a dataset.",
)
async def upload_document(
    dataset_id: UUID,
    file: UploadFile = File(...),
    *,
    dataset_repo: DatasetRepoDep,
    doc_repo: DocumentRepoDep,
    db: DbSession,
    settings: SettingsDep,
) -> DocumentUploadResponse:
    """Upload a document to a dataset."""
    # Verify dataset exists
    dataset = await dataset_repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    # Read file content
    content = await file.read()
    content_hash = compute_file_hash(content)
    size_bytes = len(content)

    # Check for duplicate
    existing = await doc_repo.get_by_hash(dataset_id, content_hash)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Document with same content already exists: {existing.filename}",
        )

    # Determine document type
    filename = file.filename or "unknown"
    doc_type = get_document_type(filename)

    # Create storage path
    doc_id = uuid4()
    storage_dir = Path(settings.uploads_dir) / str(dataset_id)
    storage_dir.mkdir(parents=True, exist_ok=True)
    storage_path = storage_dir / f"{doc_id}_{filename}"

    # Write file to storage
    with open(storage_path, "wb") as f:
        f.write(content)

    # Create document record
    document = await doc_repo.create(
        id=str(doc_id),
        dataset_id=dataset_id,
        filename=filename,
        document_type=doc_type.value,
        mime_type=file.content_type,
        content_hash=content_hash,
        size_bytes=size_bytes,
        storage_path=str(storage_path),
        status=DocumentStatus.PENDING.value,
    )
    await db.commit()

    # Update dataset stats
    doc_count = await doc_repo.count_by_dataset(dataset_id)
    await dataset_repo.update_document_stats(
        dataset_id,
        doc_count=doc_count,
        total_size=dataset.total_size_bytes + size_bytes,
    )
    await db.commit()

    return DocumentUploadResponse(
        id=UUID(document.id),
        filename=document.filename,
        document_type=DocumentType(document.document_type),
        size_bytes=document.size_bytes,
        status=DocumentStatus(document.status),
    )


@router.get(
    "/dataset/{dataset_id}",
    response_model=PaginatedResponse[DocumentSummaryResponse],
    summary="List documents",
    description="List all documents in a dataset.",
)
async def list_documents(
    dataset_id: UUID,
    doc_repo: DocumentRepoDep,
    dataset_repo: DatasetRepoDep,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> PaginatedResponse[DocumentSummaryResponse]:
    """List documents in a dataset."""
    # Verify dataset exists
    dataset = await dataset_repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    documents = await doc_repo.get_by_dataset(dataset_id, skip=skip, limit=limit)

    items = [
        DocumentSummaryResponse(
            id=UUID(d.id),
            filename=d.filename,
            document_type=DocumentType(d.document_type),
            size_bytes=d.size_bytes,
            status=DocumentStatus(d.status),
            created_at=d.created_at,
        )
        for d in documents
    ]

    total = await doc_repo.count_by_dataset(dataset_id)

    return PaginatedResponse(
        items=items,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get document",
    description="Get a specific document by ID.",
)
async def get_document(
    document_id: UUID,
    doc_repo: DocumentRepoDep,
) -> DocumentResponse:
    """Get a document by ID."""
    document = await doc_repo.get_by_id(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document {document_id} not found",
        )

    return DocumentResponse(
        id=UUID(document.id),
        dataset_id=UUID(document.dataset_id),
        filename=document.filename,
        document_type=DocumentType(document.document_type),
        mime_type=document.mime_type,
        content_hash=document.content_hash,
        size_bytes=document.size_bytes,
        page_count=document.page_count,
        status=DocumentStatus(document.status),
        error_message=document.error_message,
        metadata=document.metadata_ or {},
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


@router.post(
    "/{document_id}/parse",
    response_model=DocumentParseResponse,
    summary="Parse document",
    description="Trigger parsing of an uploaded document.",
)
async def parse_document(
    document_id: UUID,
    request: DocumentParseRequest,
    doc_repo: DocumentRepoDep,
    job_repo: JobRepoDep,
    job_runner: JobRunnerDep,
    db: DbSession,
) -> DocumentParseResponse:
    """Parse a document."""
    document = await doc_repo.get_by_id(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document {document_id} not found",
        )

    if document.status == DocumentStatus.READY.value:
        return DocumentParseResponse(
            document_id=document_id,
            status=DocumentStatus.READY,
            message="Document already parsed",
        )

    if document.status == DocumentStatus.PROCESSING.value:
        return DocumentParseResponse(
            document_id=document_id,
            status=DocumentStatus.PROCESSING,
            message="Document is currently being parsed",
        )

    # Update status to processing
    await doc_repo.update(document_id, status=DocumentStatus.PROCESSING.value)
    await db.commit()

    if request.async_processing:
        # Create job
        job = await job_repo.create(
            job_type=JobType.DOCUMENT_PARSE.value,
            status=JobStatus.PENDING.value,
            target_id=document_id,
            target_type="document",
        )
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
            await doc_repo.update(
                document_id,
                status=DocumentStatus.READY.value,
                page_count=result.get("page_count"),
                parsed_content_path=result.get("parsed_content_path"),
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
            await doc_repo.update(
                document_id,
                status=DocumentStatus.FAILED.value,
                error_message=msg,
            )
            await db.commit()

        await job_runner.submit_job(
            job_id=UUID(job.id),
            job_type=JobType.DOCUMENT_PARSE,
            job_func=handle_document_parse,
            on_start=on_start,
            on_progress=on_progress,
            on_complete=on_complete,
            on_error=on_error,
            document_id=document_id,
            file_path=document.storage_path,
            document_type=document.document_type,
        )

        return DocumentParseResponse(
            document_id=document_id,
            status=DocumentStatus.PROCESSING,
            job_id=UUID(job.id),
            message="Document parsing started",
        )
    else:
        # Synchronous parsing
        try:
            result = await handle_document_parse(
                document_id=document_id,
                file_path=document.storage_path,
                document_type=document.document_type,
            )

            if not result.get("success"):
                await doc_repo.update(
                    document_id,
                    status=DocumentStatus.FAILED.value,
                    error_message=result.get("error_message"),
                )
                await db.commit()
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Parsing failed: {result.get('error_message')}",
                )

            await doc_repo.update(
                document_id,
                status=DocumentStatus.READY.value,
                page_count=result.get("page_count"),
                parsed_content_path=result.get("parsed_content_path"),
            )
            await db.commit()

            return DocumentParseResponse(
                document_id=document_id,
                status=DocumentStatus.READY,
                message="Document parsed successfully",
            )
        except HTTPException:
            raise
        except Exception as e:
            await doc_repo.update(
                document_id,
                status=DocumentStatus.FAILED.value,
                error_message=str(e),
            )
            await db.commit()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Parsing failed: {e}",
            )


@router.delete(
    "/{document_id}",
    response_model=APIResponse,
    summary="Delete document",
    description="Delete a document from the dataset.",
)
async def delete_document(
    document_id: UUID,
    doc_repo: DocumentRepoDep,
    dataset_repo: DatasetRepoDep,
    db: DbSession,
) -> APIResponse:
    """Delete a document."""
    document = await doc_repo.get_by_id(document_id)
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document {document_id} not found",
        )

    # Delete file from storage
    if document.storage_path and os.path.exists(document.storage_path):
        os.remove(document.storage_path)

    # Update dataset stats
    dataset = await dataset_repo.get_by_id(document.dataset_id)
    if dataset:
        doc_count = await doc_repo.count_by_dataset(document.dataset_id)
        await dataset_repo.update_document_stats(
            UUID(document.dataset_id),
            doc_count=max(0, doc_count - 1),
            total_size=max(0, dataset.total_size_bytes - document.size_bytes),
        )

    await doc_repo.delete(document_id)
    await db.commit()

    return APIResponse(
        success=True,
        message=f"Document {document_id} deleted",
    )
