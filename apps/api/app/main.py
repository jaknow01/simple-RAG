"""
RAG Experimentation Platform API.

FastAPI application for managing RAG experiments with configurable
chunking, embedding, retrieval, and evaluation strategies.
"""

import logging
import subprocess
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from apps.api.app.api import api_router
from apps.api.app.core.config import get_settings
from apps.api.app.persistence.database import get_session
from apps.api.app.persistence.repository import JobRepository
from apps.api.app.schemas import ErrorResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def run_migrations():
    """Run Alembic database migrations using subprocess."""
    try:
        logger.info("Running database migrations...")

        # Get the API directory path
        api_dir = Path(__file__).parent.parent
        alembic_ini_path = api_dir / "alembic.ini"

        if not alembic_ini_path.exists():
            logger.error(f"Alembic config not found at {alembic_ini_path}")
            raise FileNotFoundError(f"Alembic config not found: {alembic_ini_path}")

        # Run alembic upgrade using subprocess to avoid async issues
        result = subprocess.run(
            ["alembic", "upgrade", "head"],
            cwd=str(api_dir),
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode != 0:
            logger.error(f"Migration failed with return code {result.returncode}")
            logger.error(f"STDOUT: {result.stdout}")
            logger.error(f"STDERR: {result.stderr}")
            raise RuntimeError(f"Alembic migration failed: {result.stderr}")

        logger.info("Database migrations completed successfully")
        if result.stdout:
            logger.debug(f"Migration output: {result.stdout}")

    except Exception as e:
        logger.error(f"Failed to run database migrations: {e}", exc_info=True)
        raise


async def cleanup_stuck_jobs():
    """Clean up jobs that were stuck in RUNNING or PENDING state during shutdown."""
    try:
        logger.info("Checking for stuck jobs from previous session...")

        async with get_session() as session:
            job_repo = JobRepository(session)

            # Get all running and pending jobs
            running_jobs = await job_repo.get_running_jobs()
            pending_jobs = await job_repo.get_pending_jobs()

            stuck_jobs = running_jobs + pending_jobs

            if not stuck_jobs:
                logger.info("No stuck jobs found")
                return

            logger.warning(f"Found {len(stuck_jobs)} stuck jobs, marking as failed...")

            # Mark each job as failed
            for job in stuck_jobs:
                await job_repo.update(
                    job.id,
                    status="failed",
                    completed_at=datetime.utcnow(),
                    error_message="Job was interrupted by system restart or shutdown",
                    progress_message="Failed due to system restart",
                )
                logger.info(
                    f"Marked stuck job as failed: {job.id} (type: {job.job_type}, "
                    f"target: {job.target_type}/{job.target_id})"
                )

            # Session will auto-commit on context exit
            logger.info(f"Successfully cleaned up {len(stuck_jobs)} stuck jobs")

    except Exception as e:
        logger.error(f"Failed to cleanup stuck jobs: {e}", exc_info=True)
        # Don't raise - this shouldn't prevent app startup


async def validate_parser_configuration():
    """Validate parser service availability if enabled."""
    from apps.api.app.adapters.parser import ParserAdapter
    from apps.api.app.core.config import get_settings

    settings = get_settings()

    if settings.use_parser_service:
        logger.info("Parser service mode enabled - checking connectivity...")
        adapter = ParserAdapter()
        is_healthy = await adapter.health_check()

        if not is_healthy:
            logger.error(
                f"Parser service unavailable at {settings.parser_service_url}. "
                f"Start the parser service or set USE_PARSER_SERVICE=false"
            )
            raise RuntimeError("Parser service unavailable but USE_PARSER_SERVICE=true")

        logger.info(f"Parser service healthy at {settings.parser_service_url}")
    else:
        logger.info("Using LlamaIndex built-in readers (parser service disabled)")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    settings = get_settings()

    # Startup
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Environment: {settings.environment}")

    # Run database migrations
    run_migrations()

    # Clean up stuck jobs from previous session
    await cleanup_stuck_jobs()

    # Validate parser configuration
    await validate_parser_configuration()

    # Create data directories
    Path(settings.data_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.uploads_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.parsed_dir).mkdir(parents=True, exist_ok=True)
    logger.info(f"Data directories created: {settings.data_dir}")

    yield

    # Shutdown
    logger.info("Shutting down...")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="""
RAG Experimentation Platform API

A platform for comparing and evaluating different RAG (Retrieval-Augmented Generation)
configurations. Features include:

- **Datasets**: Manage document collections
- **Documents**: Upload and parse various document types (PDF, TXT, CSV, JSON, etc.)
- **Configurations**: Define RAG configurations (chunking, embedding, retrieval, LLM)
- **Indexes**: Build vector indexes from datasets using configurations
- **Queries**: Execute RAG queries and chat interactions
- **Evaluations**: Run evaluation sets and compare index performance
- **Jobs**: Monitor background tasks

## Key Features

- Hybrid retrieval (Dense + BM25) with Reciprocal Rank Fusion (RRF)
- Configurable chunking strategies (token, sentence, semantic)
- Multiple embedding providers (OpenAI, HuggingFace, local)
- Evaluation metrics: Recall@k, HitRate@k, MRR
- Reproducible experiments with configuration snapshots
        """,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API routes
    app.include_router(api_router, prefix="/api/v1")

    # Exception handlers
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """Handle unexpected exceptions."""
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse(
                error="Internal Server Error",
                detail=str(exc) if settings.debug else "An unexpected error occurred",
            ).model_dump(),
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        """Handle value errors as bad requests."""
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=ErrorResponse(
                error="Bad Request",
                detail=str(exc),
            ).model_dump(),
        )

    # Root endpoint
    @app.get("/", tags=["root"])
    async def root():
        """API root endpoint."""
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/api/v1/health",
        }

    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "apps.api.app.main:app",
        host="0.0.0.0",
        port=8080,
        reload=settings.debug,
    )
