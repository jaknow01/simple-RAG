"""
Pytest configuration and shared fixtures for API tests.
"""

import asyncio
import os
from typing import Generator

import pytest
from fastapi.testclient import TestClient

from apps.api.app.main import create_app


# Override settings for testing - use SQLite for tests
# Note: Some features may not work with SQLite (like certain PostgreSQL-specific queries)
os.environ["POSTGRES_HOST"] = "localhost"
os.environ["POSTGRES_PORT"] = "5432"
os.environ["POSTGRES_USER"] = "testuser"
os.environ["POSTGRES_PASSWORD"] = "testpass"
os.environ["POSTGRES_DB"] = "testdb"
os.environ["DEBUG"] = "true"
os.environ["ENVIRONMENT"] = "test"


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for async tests."""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
def client() -> Generator:
    """
    Create a test client.

    Note: This uses TestClient which handles the async event loop internally.
    Tests requiring database will fail unless a database is available.
    Consider using pytest.mark.integration for tests that need external services.
    """
    app = create_app()

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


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
