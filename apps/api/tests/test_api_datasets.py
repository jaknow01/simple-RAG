"""
Tests for Dataset API endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from uuid import UUID


def test_create_dataset(client: TestClient, sample_dataset_data: dict):
    """Test creating a new dataset."""
    response = client.post("/api/v1/datasets", json=sample_dataset_data)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == sample_dataset_data["name"]
    assert data["description"] == sample_dataset_data["description"]
    assert data["tags"] == sample_dataset_data["tags"]
    assert "id" in data
    assert "created_at" in data

    # Verify ID is a valid UUID
    UUID(data["id"])


def test_list_datasets(client: TestClient, sample_dataset_data: dict):
    """Test listing datasets."""
    # Create a dataset first
    create_response = client.post("/api/v1/datasets", json=sample_dataset_data)
    assert create_response.status_code == 201

    # List datasets
    response = client.get("/api/v1/datasets")

    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


def test_get_dataset(client: TestClient, sample_dataset_data: dict):
    """Test getting a specific dataset."""
    # Create a dataset first
    create_response = client.post("/api/v1/datasets", json=sample_dataset_data)
    assert create_response.status_code == 201
    dataset_id = create_response.json()["id"]

    # Get the dataset
    response = client.get(f"/api/v1/datasets/{dataset_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == dataset_id
    assert data["name"] == sample_dataset_data["name"]


def test_get_nonexistent_dataset(client: TestClient):
    """Test getting a dataset that doesn't exist."""
    fake_id = "00000000-0000-0000-0000-000000000000"
    response = client.get(f"/api/v1/datasets/{fake_id}")

    assert response.status_code == 404


def test_update_dataset(client: TestClient, sample_dataset_data: dict):
    """Test updating a dataset."""
    # Create a dataset first
    create_response = client.post("/api/v1/datasets", json=sample_dataset_data)
    assert create_response.status_code == 201
    dataset_id = create_response.json()["id"]

    # Update the dataset
    update_data = {
        "name": "Updated Dataset Name",
        "description": "Updated description",
    }
    response = client.put(f"/api/v1/datasets/{dataset_id}", json=update_data)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == dataset_id
    assert data["name"] == update_data["name"]
    assert data["description"] == update_data["description"]


def test_delete_dataset(client: TestClient, sample_dataset_data: dict):
    """Test deleting a dataset."""
    # Create a dataset first
    create_response = client.post("/api/v1/datasets", json=sample_dataset_data)
    assert create_response.status_code == 201
    dataset_id = create_response.json()["id"]

    # Delete the dataset
    response = client.delete(f"/api/v1/datasets/{dataset_id}")

    assert response.status_code == 200
    assert response.json()["success"] is True

    # Verify it's deleted
    get_response = client.get(f"/api/v1/datasets/{dataset_id}")
    assert get_response.status_code == 404


def test_create_dataset_validation(client: TestClient):
    """Test dataset creation with invalid data."""
    invalid_data = {
        # Missing required 'name' field
        "description": "Test dataset",
    }
    response = client.post("/api/v1/datasets", json=invalid_data)

    assert response.status_code == 422  # Unprocessable Entity
