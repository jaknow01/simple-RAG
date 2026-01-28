"""
Pytest configuration and shared fixtures for API tests.
"""

import asyncio
import os
from typing import AsyncGenerator, Generator

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from apps.api.app.core.config import get_settings
from apps.api.app.main import create_app
from apps.api.app.persistence.database import get_session
from apps.api.app.persistence.models import Base


# Test database URL (in-memory SQLite)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Override settings for testing
os.environ["POSTGRES_HOST"] = "localhost"
os.environ["POSTGRES_PORT"] = "5432"
os.environ["DEBUG"] = "true"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_engine():
    """Create a test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Drop all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture(scope="function")
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session."""
    async_session_maker = sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session_maker() as session:
        yield session


@pytest.fixture(scope="function")
def app(db_session):
    """Create a test FastAPI application."""
    app = create_app()

    # Override database dependency
    async def override_get_session():
        yield db_session

    app.dependency_overrides[get_session] = override_get_session

    return app


@pytest.fixture(scope="function")
def client(app) -> Generator:
    """Create a test client."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="function")
async def async_client(app) -> AsyncGenerator:
    """Create an async test client."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def sample_dataset_data() -> dict:
    """Sample dataset data for testing."""
    return {
        "name": "Test Dataset",
        "description": "A test dataset for unit tests",
        "tags": ["test", "sample"],
    }


@pytest.fixture
def sample_config_data() -> dict:
    """Sample RAG configuration data for testing."""
    return {
        "name": "Test Config",
        "description": "A test configuration",
        "chunking": {
            "strategy": "token",
            "chunk_size": 1000,
            "chunk_overlap": 100,
        },
        "embedding": {
            "provider": "openai",
            "model_name": "text-embedding-3-small",
            "dimensions": 1536,
        },
        "retrieval": {
            "mode": "hybrid",
            "top_k": 5,
            "enable_rerank": False,
        },
        "llm": {
            "provider": "openai",
            "model_name": "gpt-4o-mini",
            "temperature": 0.0,
            "max_tokens": 1000,
        },
    }
