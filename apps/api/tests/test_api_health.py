"""
Tests for Health check API endpoints.
"""

import pytest
from fastapi.testclient import TestClient


def test_health_check(client: TestClient):
    """Test the health check endpoint."""
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    data = response.json()
    # In test environment, services may be unavailable so status could be "degraded"
    assert data["status"] in ("healthy", "degraded")
    assert "version" in data
    assert "services" in data


def test_readiness_check(client: TestClient):
    """Test the readiness check endpoint."""
    response = client.get("/api/v1/ready")

    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    # Status could be "ready" or "not ready" in test environment
    assert data["status"] in ("ready", "not ready")


def test_liveness_check(client: TestClient):
    """Test the liveness check endpoint."""
    response = client.get("/api/v1/live")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "alive"


def test_root_endpoint(client: TestClient):
    """Test the root API endpoint."""
    response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data
    assert "docs" in data
    assert "health" in data
