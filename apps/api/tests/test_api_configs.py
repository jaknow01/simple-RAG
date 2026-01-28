"""
Tests for RAG Configuration API endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from uuid import UUID


def test_create_config(client: TestClient, sample_config_data: dict):
    """Test creating a new RAG configuration."""
    response = client.post("/api/v1/configs", json=sample_config_data)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == sample_config_data["name"]
    assert data["description"] == sample_config_data["description"]
    assert "id" in data
    assert "created_at" in data

    # Verify configuration details
    assert data["chunking"]["strategy"] == sample_config_data["chunking"]["strategy"]
    assert data["embedding"]["provider"] == sample_config_data["embedding"]["provider"]
    assert data["retrieval"]["mode"] == sample_config_data["retrieval"]["mode"]
    assert data["llm"]["provider"] == sample_config_data["llm"]["provider"]

    # Verify ID is a valid UUID
    UUID(data["id"])


def test_list_configs(client: TestClient, sample_config_data: dict):
    """Test listing configurations."""
    # Create a config first
    create_response = client.post("/api/v1/configs", json=sample_config_data)
    assert create_response.status_code == 201

    # List configs
    response = client.get("/api/v1/configs")

    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1


def test_get_config(client: TestClient, sample_config_data: dict):
    """Test getting a specific configuration."""
    # Create a config first
    create_response = client.post("/api/v1/configs", json=sample_config_data)
    assert create_response.status_code == 201
    config_id = create_response.json()["id"]

    # Get the config
    response = client.get(f"/api/v1/configs/{config_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == config_id
    assert data["name"] == sample_config_data["name"]


def test_clone_config(client: TestClient, sample_config_data: dict):
    """Test cloning a configuration."""
    # Create a config first
    create_response = client.post("/api/v1/configs", json=sample_config_data)
    assert create_response.status_code == 201
    config_id = create_response.json()["id"]

    # Clone the config
    clone_data = {"name": "Cloned Config"}
    response = client.post(f"/api/v1/configs/{config_id}/clone", json=clone_data)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == clone_data["name"]
    assert data["id"] != config_id  # Different ID

    # Verify configuration details match
    original_config = create_response.json()
    assert data["chunking"] == original_config["chunking"]
    assert data["embedding"] == original_config["embedding"]
    assert data["retrieval"] == original_config["retrieval"]
    assert data["llm"] == original_config["llm"]


def test_update_mutable_config(client: TestClient, sample_config_data: dict):
    """Test updating a mutable configuration."""
    # Create a config first
    create_response = client.post("/api/v1/configs", json=sample_config_data)
    assert create_response.status_code == 201
    config_id = create_response.json()["id"]

    # Update the config
    update_data = {
        "name": "Updated Config",
        "chunking": {
            "strategy": "token",
            "chunk_size": 500,  # Changed from 1000
            "chunk_overlap": 50,  # Changed from 100
        },
    }
    response = client.put(f"/api/v1/configs/{config_id}", json=update_data)

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == update_data["name"]
    assert data["chunking"]["chunk_size"] == 500
    assert data["chunking"]["chunk_overlap"] == 50


def test_delete_config(client: TestClient, sample_config_data: dict):
    """Test deleting a configuration."""
    # Create a config first
    create_response = client.post("/api/v1/configs", json=sample_config_data)
    assert create_response.status_code == 201
    config_id = create_response.json()["id"]

    # Delete the config
    response = client.delete(f"/api/v1/configs/{config_id}")

    assert response.status_code == 200
    assert response.json()["success"] is True

    # Verify it's deleted
    get_response = client.get(f"/api/v1/configs/{config_id}")
    assert get_response.status_code == 404


def test_create_config_validation(client: TestClient):
    """Test configuration creation with invalid data."""
    invalid_data = {
        "name": "Invalid Config",
        # Missing required 'chunking', 'embedding', 'retrieval', 'llm' fields
    }
    response = client.post("/api/v1/configs", json=invalid_data)

    assert response.status_code == 422  # Unprocessable Entity


def test_immutable_config_cannot_be_updated(
    client: TestClient, sample_config_data: dict, sample_dataset_data: dict
):
    """Test that immutable configurations cannot be updated."""
    # Create a config
    config_response = client.post("/api/v1/configs", json=sample_config_data)
    assert config_response.status_code == 201
    config_id = config_response.json()["id"]

    # Create a dataset
    dataset_response = client.post("/api/v1/datasets", json=sample_dataset_data)
    assert dataset_response.status_code == 201
    dataset_id = dataset_response.json()["id"]

    # Create an index (which makes the config immutable)
    index_data = {
        "name": "Test Index",
        "dataset_id": dataset_id,
        "config_id": config_id,
    }
    index_response = client.post("/api/v1/indexes", json=index_data)
    assert index_response.status_code == 201

    # Try to update the config (should fail)
    update_data = {
        "name": "Updated Config",
        "chunking": {"chunk_size": 500},
    }
    response = client.put(f"/api/v1/configs/{config_id}", json=update_data)

    # Depending on implementation, this might be 400 or 403
    assert response.status_code in (400, 403, 422)
