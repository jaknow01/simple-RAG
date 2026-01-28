"""Health check endpoints."""

import logging

from fastapi import APIRouter, status
from qdrant_client import QdrantClient
from sqlalchemy import text

from apps.api.app.api.deps import DbSession, SettingsDep
from apps.api.app.schemas import HealthResponse

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Check the health of the API and its dependencies.",
)
async def health_check(
    settings: SettingsDep,
    db: DbSession,
) -> HealthResponse:
    """Check API health and service connectivity."""
    services: dict[str, str] = {}

    # Check PostgreSQL
    try:
        await db.execute(text("SELECT 1"))
        services["postgresql"] = "healthy"
    except Exception as e:
        logger.error(f"PostgreSQL health check failed: {e}")
        services["postgresql"] = "unhealthy"

    # Check Qdrant
    try:
        client = QdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_http_port,
            timeout=5,
        )
        client.get_collections()
        services["qdrant"] = "healthy"
    except Exception as e:
        logger.error(f"Qdrant health check failed: {e}")
        services["qdrant"] = "unhealthy"

    # Overall status
    overall_status = "healthy" if all(
        s == "healthy" for s in services.values()
    ) else "degraded"

    return HealthResponse(
        status=overall_status,
        version=settings.app_version,
        services=services,
    )


@router.get(
    "/ready",
    status_code=status.HTTP_200_OK,
    summary="Readiness check",
    description="Check if the API is ready to serve requests.",
)
async def readiness_check(db: DbSession) -> dict[str, str]:
    """Check if service is ready."""
    try:
        await db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception:
        return {"status": "not ready"}


@router.get(
    "/live",
    status_code=status.HTTP_200_OK,
    summary="Liveness check",
    description="Check if the API is alive.",
)
async def liveness_check() -> dict[str, str]:
    """Simple liveness check."""
    return {"status": "alive"}
