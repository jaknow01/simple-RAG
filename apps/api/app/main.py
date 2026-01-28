"""
RAG Experimentation Platform API.

FastAPI application for managing RAG experiments with configurable
chunking, embedding, retrieval, and evaluation strategies.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from apps.api.app.api import api_router
from apps.api.app.core.config import get_settings
from apps.api.app.schemas import ErrorResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    settings = get_settings()

    # Startup
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Environment: {settings.environment}")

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
