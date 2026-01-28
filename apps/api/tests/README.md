# API Tests

This directory contains unit and integration tests for the RAG Experimentation Platform API.

## Running Tests

### Install Test Dependencies

First, ensure you have pytest and testing dependencies installed:

```bash
uv pip install pytest pytest-asyncio pytest-cov httpx
```

### Run All Tests

From the project root directory:

```bash
pytest apps/api/tests/
```

### Run Specific Test Files

```bash
pytest apps/api/tests/test_api_datasets.py
pytest apps/api/tests/test_api_configs.py
```

### Run with Coverage

```bash
pytest apps/api/tests/ --cov=apps.api.app --cov-report=html
```

This will generate an HTML coverage report in `htmlcov/index.html`.

### Run Tests in Verbose Mode

```bash
pytest apps/api/tests/ -v
```

### Run Tests and Show Print Statements

```bash
pytest apps/api/tests/ -s
```

## Test Structure

- `conftest.py` - Shared fixtures and test configuration
- `test_api_*.py` - API endpoint tests
- Individual test files are organized by API route:
  - `test_api_datasets.py` - Dataset CRUD operations
  - `test_api_configs.py` - RAG configuration management
  - `test_api_health.py` - Health check endpoints

## Writing New Tests

When adding new tests:

1. Follow the existing naming convention: `test_<feature>_<scenario>`
2. Use fixtures from `conftest.py` for common setup
3. Test both success and error cases
4. Include validation tests for request payloads
5. Clean up resources in test teardown if needed

## Test Database

Tests use an in-memory SQLite database that is created fresh for each test function. This ensures test isolation and fast execution.

## CI/CD Integration

These tests should be run in your CI/CD pipeline before deploying:

```yaml
# Example GitHub Actions
- name: Run tests
  run: pytest apps/api/tests/ --cov=apps.api.app
```

## Known Issues

- Parser service integration tests require the parser service to be running
- Some tests may need mocked external services (OpenAI, etc.)
- Long-running jobs (index building, evaluation) are tested with mocked functions
