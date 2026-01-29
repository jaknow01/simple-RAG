"""
Parser Service - FastAPI Application

A microservice for parsing documents using DeepDoc.
Exposes REST API endpoints for parsing PDFs and other document types.
"""

import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Ensure the service root is in path
_service_root = Path(__file__).parent.parent
if str(_service_root) not in sys.path:
    sys.path.insert(0, str(_service_root))

from .config import get_settings
from .gpu_utils import apply_gpu_config
from .parser_service import get_parser_service, detect_document_type, clear_parser_cache
from .schemas import (
    DocumentType,
    HealthResponse,
    ParseRequest,
    ParseResponse,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info(f"Starting {settings.service_name}")
    os.makedirs(settings.temp_dir, exist_ok=True)
    os.makedirs(settings.model_cache_dir, exist_ok=True)

    # Configure GPU memory dynamically based on available hardware
    # MUST be done before loading ONNX models
    logger.info("Configuring GPU memory allocation...")
    apply_gpu_config()

    # Initialize parser service (lazy loads parsers on first use)
    get_parser_service()
    logger.info("Parser service initialized")

    yield

    # Shutdown
    logger.info(f"Shutting down {settings.service_name}")


app = FastAPI(
    title="Parser Service",
    description="Document parsing service using DeepDoc from RAGFlow",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        models_loaded=True,  # Could check actual model loading status
    )


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": settings.service_name,
        "version": "0.1.0",
        "status": "running",
    }


@app.post("/parse", response_model=ParseResponse)
async def parse_document(
    file: Annotated[UploadFile, File(description="Document file to parse")],
    document_id: Annotated[str, Form(description="Unique document identifier")],
    document_type: Annotated[
        str, Form(description="Document type (pdf, docx, txt, etc.)")
    ] = "unknown",
    chunk_size: Annotated[int, Form(description="Chunk size in tokens")] = 1000,
    chunk_overlap: Annotated[int, Form(description="Chunk overlap in tokens")] = 100,
    extract_tables: Annotated[bool, Form(description="Extract tables")] = True,
    ocr_enabled: Annotated[bool, Form(description="Enable OCR")] = True,
) -> ParseResponse:
    """
    Parse a document file.

    Accepts multipart form data with the document file and parsing options.
    Returns parsed chunks with metadata.
    """
    import time
    start_time = time.time()

    try:
        logger.info(f"Starting parse for document {document_id}")

        # Validate file size
        content = await file.read()
        file_size_mb = len(content) / (1024 * 1024)
        logger.info(f"Document {document_id}: size={file_size_mb:.2f}MB, type={document_type}")

        if len(content) > settings.max_file_size:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size is {settings.max_file_size} bytes",
            )

        # Map document type string to enum
        try:
            doc_type = DocumentType(document_type.lower())
        except ValueError:
            doc_type = DocumentType.UNKNOWN

        # Create parse request
        request = ParseRequest(
            document_id=document_id,
            filename=file.filename or "unknown",
            document_type=doc_type,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            extract_tables=extract_tables,
            ocr_enabled=ocr_enabled,
        )

        # Parse document
        logger.info(f"Calling parser service for document {document_id}")
        service = get_parser_service()
        # Run parser in a thread to avoid event loop conflicts
        response = await asyncio.to_thread(service.parse_bytes, content, request)

        elapsed = time.time() - start_time
        logger.info(
            f"Document {document_id} parsed: "
            f"success={response.success}, chunks={response.total_chunks}, "
            f"time={elapsed:.2f}s"
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        elapsed = time.time() - start_time
        logger.exception(f"Error parsing document {document_id} after {elapsed:.2f}s")
        return ParseResponse(
            document_id=document_id,
            success=False,
            error_message=str(e),
        )


@app.post("/parse/bytes", response_model=ParseResponse)
async def parse_bytes(
    content: bytes,
    request: ParseRequest,
) -> ParseResponse:
    """
    Parse document from raw bytes.

    For internal service-to-service communication.
    """
    try:
        service = get_parser_service()
        # Run parser in a thread to avoid event loop conflicts
        return await asyncio.to_thread(service.parse_bytes, content, request)
    except Exception as e:
        logger.exception(f"Error parsing document {request.document_id}")
        return ParseResponse(
            document_id=request.document_id,
            success=False,
            error_message=str(e),
        )


@app.get("/detect-type")
async def detect_type(filename: str) -> dict:
    """
    Detect document type from filename.

    Args:
        filename: The filename to analyze

    Returns:
        Detected document type
    """
    doc_type = detect_document_type(filename)
    return {
        "filename": filename,
        "document_type": doc_type.value,
    }


@app.get("/supported-types")
async def supported_types() -> dict:
    """Get list of supported document types."""
    return {
        "types": [t.value for t in DocumentType if t != DocumentType.UNKNOWN],
        "description": {
            "pdf": "PDF documents (with OCR support)",
            "docx": "Microsoft Word documents",
            "txt": "Plain text files",
            "html": "HTML documents",
            "md": "Markdown files",
            "json": "JSON/JSONL files",
            "excel": "Excel spreadsheets (xlsx, xls, csv)",
            "ppt": "PowerPoint presentations",
        },
    }


@app.post("/admin/clear-cache")
async def clear_cache() -> dict:
    """
    Clear parser cache to free up memory.

    This endpoint can be called to clear cached parser instances
    and free up memory. Parsers will be reloaded on next use.
    """
    clear_parser_cache()
    return {
        "success": True,
        "message": "Parser cache cleared",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.service_host,
        port=settings.service_port,
        reload=settings.debug,
    )
