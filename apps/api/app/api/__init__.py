# API routes package
"""FastAPI route aggregation."""

from fastapi import APIRouter

from .configs import router as configs_router
from .datasets import router as datasets_router
from .documents import router as documents_router
from .evaluations import router as evaluations_router
from .health import router as health_router
from .indexes import router as indexes_router
from .jobs import router as jobs_router
from .queries import router as queries_router

# Create main API router
api_router = APIRouter()

# Include all routers
api_router.include_router(health_router)
api_router.include_router(datasets_router)
api_router.include_router(documents_router)
api_router.include_router(configs_router)
api_router.include_router(indexes_router)
api_router.include_router(queries_router)
api_router.include_router(evaluations_router)
api_router.include_router(jobs_router)

__all__ = ["api_router"]
