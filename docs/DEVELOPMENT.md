# Development Guide

Guide for developers working on the RAG Experimentation Platform.

## Table of Contents

1. [Local Setup](#local-setup)
2. [Project Structure](#project-structure)
3. [Development Workflow](#development-workflow)
4. [Adding New Providers](#adding-new-providers)
5. [Testing](#testing)
6. [Code Style](#code-style)
7. [Contributing](#contributing)

---

## Local Setup

### Prerequisites

**Required:**
- Python 3.13+
- Docker & Docker Compose
- Git

**Optional:**
- NVIDIA GPU (for parser with OCR)
- CUDA Toolkit (if running parser locally)

### Quick Setup

```bash
# 1. Clone repository
git clone https://github.com/yourusername/simple-RAG.git
cd simple-RAG

# 2. Create virtual environment (optional, for local development)
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install dependencies (if running locally)
pip install -e .

# 4. Copy environment file
cp .env.example .env

# 5. Configure API keys
nano .env
# Set at least: OPENAI_API_KEY=sk-...

# 6. Start services
docker compose up -d

# 7. Check health
curl http://localhost:8080/api/v1/health

# 8. View logs
docker compose logs -f
```

### Development with Hot Reload

**Backend Development:**

```yaml
# docker-compose.dev.yml
services:
  backend:
    build:
      context: .
      dockerfile: apps/api/Dockerfile
      target: development  # If you have multi-stage build
    volumes:
      - ./apps/api:/app/apps/api  # Mount source code
      - ./data:/app/data
    environment:
      - DEBUG=true
      - ENVIRONMENT=development
    command: uvicorn apps.api.app.main:app --host 0.0.0.0 --port 8080 --reload
```

**Start in development mode:**
```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```

**Or run backend locally:**
```bash
# Install dependencies
cd apps/api
pip install -r requirements.txt

# Set environment
export POSTGRES_HOST=localhost
export QDRANT_HOST=localhost
export DEBUG=true

# Run migrations
alembic upgrade head

# Start server with hot reload
uvicorn app.main:app --reload --port 8080
```

### Database Migrations

**Create a new migration:**
```bash
cd apps/api

# Generate migration from models
alembic revision --autogenerate -m "Add new table"

# Review generated migration
cat alembic/versions/003_add_new_table.py

# Apply migration
alembic upgrade head
```

**Rollback migration:**
```bash
# Rollback one version
alembic downgrade -1

# Rollback to specific version
alembic downgrade 002
```

**View migration history:**
```bash
alembic history

alembic current
```

### Running Tests

```bash
# Unit tests
pytest apps/api/tests/

# Specific test file
pytest apps/api/tests/test_api_datasets.py

# With coverage
pytest --cov=apps/api/app --cov-report=html

# Integration tests (requires services running)
docker compose up -d
pytest apps/api/tests/integration/
```

### Using uv (Modern Package Manager)

This project uses `uv` for dependency management:

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync

# Add a dependency
uv add fastapi

# Add dev dependency
uv add --dev pytest

# Update dependencies
uv lock --upgrade
```

---

## Project Structure

```
simple-RAG/
├── apps/
│   ├── api/                    # FastAPI backend
│   │   ├── app/
│   │   │   ├── main.py         # Application entry point
│   │   │   ├── api/            # API routes
│   │   │   │   ├── __init__.py
│   │   │   │   ├── datasets.py
│   │   │   │   ├── documents.py
│   │   │   │   ├── configs.py
│   │   │   │   ├── indexes.py
│   │   │   │   ├── queries.py
│   │   │   │   ├── evaluations.py
│   │   │   │   └── jobs.py
│   │   │   ├── core/           # Core configuration
│   │   │   │   └── config.py
│   │   │   ├── domain/         # Domain models
│   │   │   │   ├── base.py
│   │   │   │   ├── dataset.py
│   │   │   │   ├── document.py
│   │   │   │   ├── config.py
│   │   │   │   ├── index.py
│   │   │   │   ├── job.py
│   │   │   │   └── evaluation.py
│   │   │   ├── schemas/        # Pydantic schemas (API)
│   │   │   │   ├── base.py
│   │   │   │   ├── dataset.py
│   │   │   │   ├── document.py
│   │   │   │   ├── config.py
│   │   │   │   ├── index.py
│   │   │   │   ├── query.py
│   │   │   │   ├── evaluation.py
│   │   │   │   └── job.py
│   │   │   ├── persistence/    # Database layer
│   │   │   │   ├── database.py
│   │   │   │   ├── models.py   # SQLAlchemy models
│   │   │   │   └── repository.py
│   │   │   ├── services/       # Business logic
│   │   │   │   ├── llm/        # LLM & Embedding services
│   │   │   │   │   ├── embeddings.py
│   │   │   │   │   ├── llm.py
│   │   │   │   │   ├── chunkers.py
│   │   │   │   │   └── node_parser.py
│   │   │   │   ├── retrieval/  # Retrieval services
│   │   │   │   │   ├── retrievers.py
│   │   │   │   │   ├── fusion.py
│   │   │   │   │   └── rerankers.py
│   │   │   │   ├── vector_store/ # Vector store
│   │   │   │   │   ├── base.py
│   │   │   │   │   ├── qdrant.py
│   │   │   │   │   └── factory.py
│   │   │   │   ├── readers/    # Document readers
│   │   │   │   │   ├── factory.py
│   │   │   │   │   ├── parser_service.py
│   │   │   │   │   ├── parsed_content.py
│   │   │   │   │   └── structured.py
│   │   │   │   └── rag/        # RAG services
│   │   │   │       ├── index_service.py
│   │   │   │       ├── query_service.py
│   │   │   │       └── evaluation_service.py
│   │   │   ├── adapters/       # External service adapters
│   │   │   │   ├── parser.py
│   │   │   │   └── vector_store.py
│   │   │   └── jobs/           # Background job handlers
│   │   │       ├── runner.py
│   │   │       └── handlers.py
│   │   ├── alembic/            # Database migrations
│   │   │   ├── env.py
│   │   │   └── versions/
│   │   ├── tests/              # Tests
│   │   └── Dockerfile
│   └── web/                    # Frontend (if applicable)
├── services/
│   └── parser/                 # Parser microservice
│       ├── app/
│       │   ├── main.py
│       │   ├── parser_service.py
│       │   └── config.py
│       └── Dockerfile.gpu
├── deepdoc/                    # DeepDoc parsing library
│   └── vision/
├── data/                       # Data directory
│   ├── uploads/                # Uploaded documents
│   └── parsed/                 # Parsed content
├── docs/                       # Documentation
│   ├── API_REFERENCE.md
│   ├── CONFIGURATION.md
│   ├── TROUBLESHOOTING.md
│   ├── DEPLOYMENT.md
│   └── DEVELOPMENT.md
├── docker-compose.yml          # Docker Compose config
├── docker-compose.gpu.yml      # GPU support
├── .env.example                # Environment template
├── pyproject.toml              # Python project config
├── uv.lock                     # Dependency lock file
└── README.md
```

### Architecture Overview

**Layers:**

1. **API Layer** (`apps/api/app/api/`)
   - FastAPI routes
   - Request/response handling
   - Input validation

2. **Domain Layer** (`apps/api/app/domain/`)
   - Business entities
   - Domain logic
   - Validation rules

3. **Service Layer** (`apps/api/app/services/`)
   - Business logic implementation
   - Orchestration
   - External service coordination

4. **Persistence Layer** (`apps/api/app/persistence/`)
   - Database models
   - Repository pattern
   - Data access

5. **Adapters** (`apps/api/app/adapters/`)
   - External service integration
   - Parser service
   - Vector store

**Key Design Patterns:**

- **Repository Pattern**: Data access abstraction
- **Dependency Injection**: FastAPI dependencies
- **Service Layer**: Business logic separation
- **Adapter Pattern**: External service integration
- **Background Jobs**: Async processing with progress tracking

---

## Development Workflow

### Creating a New Feature

**Example: Adding a new endpoint**

1. **Define Domain Model** (if needed)
```python
# apps/api/app/domain/my_feature.py
from .base import Entity
from pydantic import Field

class MyFeature(Entity):
    name: str = Field(..., min_length=1)
    value: int = Field(default=0)
```

2. **Create Database Model**
```python
# apps/api/app/persistence/models.py
class MyFeatureModel(BaseModel):
    __tablename__ = "my_features"

    name = Column(String(255), nullable=False)
    value = Column(Integer, default=0)
```

3. **Generate Migration**
```bash
cd apps/api
alembic revision --autogenerate -m "Add my_feature table"
alembic upgrade head
```

4. **Add Repository Methods**
```python
# apps/api/app/persistence/repository.py
class MyFeatureRepository(BaseRepository[MyFeatureModel]):
    async def get_by_name(self, name: str):
        result = await self.session.execute(
            select(MyFeatureModel).where(MyFeatureModel.name == name)
        )
        return result.scalar_one_or_none()
```

5. **Create API Schemas**
```python
# apps/api/app/schemas/my_feature.py
class MyFeatureCreateRequest(BaseSchema):
    name: str
    value: int = 0

class MyFeatureResponse(EntitySchema):
    name: str
    value: int
```

6. **Create API Routes**
```python
# apps/api/app/api/my_feature.py
from fastapi import APIRouter

router = APIRouter(prefix="/my-features", tags=["my-features"])

@router.post("", response_model=MyFeatureResponse)
async def create_my_feature(
    request: MyFeatureCreateRequest,
    repo: MyFeatureRepoDep,
    db: DbSession,
):
    feature = await repo.create(
        name=request.name,
        value=request.value,
    )
    await db.commit()
    return MyFeatureResponse.model_validate(feature)
```

7. **Register Router**
```python
# apps/api/app/api/__init__.py
from .my_feature import router as my_feature_router

api_router.include_router(my_feature_router)
```

8. **Write Tests**
```python
# apps/api/tests/test_my_feature.py
import pytest

async def test_create_my_feature(client):
    response = await client.post(
        "/api/v1/my-features",
        json={"name": "test", "value": 42}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "test"
    assert data["value"] == 42
```

### Adding a Service

```python
# apps/api/app/services/my_service.py
import logging

logger = logging.getLogger(__name__)

class MyService:
    """Service for handling my feature logic."""

    async def process_data(self, data: dict) -> dict:
        """Process data with business logic."""
        logger.info(f"Processing data: {data}")

        # Business logic here
        result = {
            "processed": True,
            "output": data.get("input", "") * 2
        }

        return result
```

**Using the Service:**
```python
# In API route
from apps.api.app.services.my_service import MyService

@router.post("/process")
async def process(data: dict):
    service = MyService()
    result = await service.process_data(data)
    return result
```

### Adding Background Jobs

```python
# apps/api/app/jobs/handlers.py
async def handle_my_job(param1: str, param2: int, on_progress=None):
    """Background job handler."""
    logger.info(f"Starting job with {param1}, {param2}")

    try:
        # Step 1
        if on_progress:
            await on_progress(10, "Starting step 1")

        # Do work
        await asyncio.sleep(1)

        # Step 2
        if on_progress:
            await on_progress(50, "Starting step 2")

        # More work
        await asyncio.sleep(1)

        # Done
        if on_progress:
            await on_progress(100, "Completed")

        return {"success": True, "result": "done"}

    except Exception as e:
        logger.error(f"Job failed: {e}", exc_info=True)
        raise
```

**Triggering the Job:**
```python
# In API route
@router.post("/my-job")
async def start_job(
    request: JobRequest,
    job_repo: JobRepoDep,
    job_runner: JobRunnerDep,
    db: DbSession,
):
    # Create job record
    job = await job_repo.create(
        job_type=JobType.MY_JOB.value,
        status=JobStatus.PENDING.value,
    )
    await db.commit()

    # Submit to job runner
    async def on_progress(pct: int, msg: str):
        await job_repo.update(UUID(job.id), progress=pct, progress_message=msg)
        await db.commit()

    async def on_complete(result: dict):
        await job_repo.update(
            UUID(job.id),
            status=JobStatus.SUCCEEDED.value,
            result=result,
        )
        await db.commit()

    await job_runner.submit_job(
        job_id=UUID(job.id),
        job_type=JobType.MY_JOB,
        job_func=handle_my_job,
        on_progress=on_progress,
        on_complete=on_complete,
        param1=request.param1,
        param2=request.param2,
    )

    return {"job_id": job.id}
```

---

## Adding New Providers

### Adding an Embedding Provider

1. **Update Domain Enum**
```python
# apps/api/app/domain/config.py
class EmbeddingProvider(str, Enum):
    OPENAI = "openai"
    GOOGLE = "google"
    HUGGINGFACE = "huggingface"
    COHERE = "cohere"  # NEW
```

2. **Add Provider Implementation**
```python
# apps/api/app/services/llm/embeddings.py
def create_embed_model(config: EmbeddingConfig) -> BaseEmbedding:
    """Factory for creating embedding models."""
    if config.provider == EmbeddingProvider.COHERE:
        from llama_index.embeddings.cohere import CohereEmbedding
        return CohereEmbedding(
            api_key=settings.cohere_api_key,
            model_name=config.model_name,
        )
    # ... existing providers
```

3. **Add Environment Variable**
```python
# apps/api/app/core/config.py
class Settings(BaseSettings):
    # ... existing settings
    cohere_api_key: str | None = None
```

4. **Update .env.example**
```bash
# Cohere API Key
COHERE_API_KEY=your-cohere-api-key
```

5. **Test**
```python
# apps/api/tests/test_embeddings.py
async def test_cohere_embeddings():
    config = EmbeddingConfig(
        provider=EmbeddingProvider.COHERE,
        model_name="embed-english-v3.0",
    )
    embed_model = create_embed_model(config)
    embeddings = await embed_model.aget_text_embedding("test")
    assert len(embeddings) > 0
```

### Adding an LLM Provider

Similar process:

1. Update `LLMConfig` in domain
2. Add provider to `create_llm()` factory
3. Add API key to settings
4. Test integration

### Adding a Retrieval Strategy

```python
# apps/api/app/services/retrieval/retrievers.py
class CustomRetriever(BaseRetriever):
    """Custom retrieval strategy."""

    def __init__(self, index, config: RetrievalConfig):
        self.index = index
        self.config = config

    async def retrieve(self, query: str) -> list[NodeWithScore]:
        """Custom retrieval logic."""
        # Your implementation
        pass
```

**Register in factory:**
```python
# apps/api/app/services/retrieval/factory.py
def create_retriever(index, config: RetrievalConfig):
    if config.mode == RetrievalMode.CUSTOM:
        return CustomRetriever(index, config)
    # ... existing modes
```

---

## Testing

### Unit Tests

**Test Structure:**
```python
# tests/test_my_module.py
import pytest
from apps.api.app.services.my_service import MyService

class TestMyService:
    """Tests for MyService."""

    def test_initialization(self):
        service = MyService()
        assert service is not None

    async def test_process_data(self):
        service = MyService()
        result = await service.process_data({"input": "test"})
        assert result["processed"] is True
        assert result["output"] == "testtest"

    async def test_process_data_invalid_input(self):
        service = MyService()
        with pytest.raises(ValueError):
            await service.process_data({})
```

**Running Tests:**
```bash
# All tests
pytest

# Specific file
pytest tests/test_my_module.py

# Specific test
pytest tests/test_my_module.py::TestMyService::test_process_data

# With coverage
pytest --cov=apps/api/app --cov-report=html

# View coverage
open htmlcov/index.html
```

### Integration Tests

**Test Fixtures:**
```python
# tests/conftest.py
import pytest
from fastapi.testclient import TestClient
from apps.api.app.main import create_app

@pytest.fixture
def client():
    """Test client."""
    app = create_app()
    with TestClient(app) as client:
        yield client

@pytest.fixture
async def db_session():
    """Database session for tests."""
    async with get_session() as session:
        yield session
        await session.rollback()
```

**Integration Test:**
```python
# tests/integration/test_index_workflow.py
async def test_full_index_workflow(client, db_session):
    """Test complete indexing workflow."""
    # Create dataset
    response = await client.post(
        "/api/v1/datasets",
        json={"name": "Test Dataset"}
    )
    dataset_id = response.json()["id"]

    # Upload document
    with open("test.pdf", "rb") as f:
        response = await client.post(
            f"/api/v1/documents/upload/{dataset_id}",
            files={"file": f}
        )
    doc_id = response.json()["id"]

    # Create config
    response = await client.post(
        "/api/v1/configs",
        json={"name": "Test Config"}
    )
    config_id = response.json()["id"]

    # Create index
    response = await client.post(
        "/api/v1/indexes",
        json={
            "name": "Test Index",
            "dataset_id": dataset_id,
            "config_id": config_id
        }
    )
    index_id = response.json()["id"]

    # Build index
    response = await client.post(
        f"/api/v1/indexes/{index_id}/build",
        json={"async_processing": False}
    )
    assert response.json()["status"] == "ready"

    # Query
    response = await client.post(
        "/api/v1/query",
        json={
            "index_id": index_id,
            "query": "test query"
        }
    )
    assert len(response.json()["chunks"]) > 0
```

### Mocking External Services

```python
# tests/test_with_mocks.py
from unittest.mock import AsyncMock, patch

async def test_with_openai_mock():
    """Test with mocked OpenAI API."""
    with patch('openai.AsyncOpenAI') as mock_openai:
        # Configure mock
        mock_openai.return_value.embeddings.create = AsyncMock(
            return_value={"data": [{"embedding": [0.1] * 1536}]}
        )

        # Test code that uses OpenAI
        service = EmbeddingService()
        result = await service.embed("test")

        # Verify
        assert len(result) == 1536
        mock_openai.return_value.embeddings.create.assert_called_once()
```

---

## Code Style

### Python Style Guide

**Follow PEP 8 and use these tools:**

```bash
# Format code with black
black apps/api/

# Sort imports with isort
isort apps/api/

# Lint with ruff
ruff check apps/api/

# Type checking with mypy
mypy apps/api/
```

**Configuration:**
```toml
# pyproject.toml
[tool.black]
line-length = 88
target-version = ['py313']

[tool.isort]
profile = "black"
line_length = 88

[tool.ruff]
line-length = 88
target-version = "py313"
```

### Naming Conventions

**Files:**
- Snake case: `my_module.py`
- Lowercase: `conftest.py`

**Classes:**
- Pascal case: `MyClass`, `UserRepository`
- Suffix services: `IndexService`, `QueryService`
- Suffix repositories: `DatasetRepository`

**Functions/Methods:**
- Snake case: `def get_user()`, `async def process_data()`
- Verb-first: `create_`, `get_`, `update_`, `delete_`

**Variables:**
- Snake case: `user_id`, `chunk_count`
- Descriptive: `total_documents` not `n`

**Constants:**
- Upper case: `MAX_RETRIES`, `DEFAULT_TIMEOUT`

### Documentation

**Docstrings:**
```python
def complex_function(param1: str, param2: int) -> dict:
    """
    Brief description of what the function does.

    Longer explanation if needed, covering edge cases,
    important behavior, or implementation details.

    Args:
        param1: Description of param1
        param2: Description of param2

    Returns:
        dict: Description of return value

    Raises:
        ValueError: When param2 is negative
        RuntimeError: When external service fails

    Example:
        >>> result = complex_function("test", 42)
        >>> print(result)
        {"success": True}
    """
    pass
```

**Type Hints:**
Always use type hints:
```python
from typing import Optional, List, Dict

def process(
    items: List[str],
    config: Optional[Dict[str, Any]] = None
) -> bool:
    pass
```

### Logging

```python
import logging

logger = logging.getLogger(__name__)

# Log levels
logger.debug("Detailed information for debugging")
logger.info("General information about execution")
logger.warning("Warning about potential issues")
logger.error("Error occurred but execution continues")
logger.exception("Error with full traceback")

# Structured logging
logger.info(
    "Index built successfully",
    extra={
        "index_id": str(index_id),
        "chunk_count": 1234,
        "duration_ms": 5000,
    }
)
```

---

## Contributing

### Pull Request Process

1. **Fork and Clone**
```bash
git clone https://github.com/yourusername/simple-RAG.git
cd simple-RAG
```

2. **Create Branch**
```bash
git checkout -b feature/my-feature
# or
git checkout -b fix/my-bug
```

3. **Make Changes**
- Write code
- Add tests
- Update documentation

4. **Run Tests**
```bash
pytest
black apps/
ruff check apps/
```

5. **Commit**
```bash
git add .
git commit -m "Add feature: description"
```

**Commit Message Format:**
```
<type>: <description>

[optional body]

[optional footer]
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

Examples:
- `feat: add Cohere embedding provider`
- `fix: handle empty chunks in retrieval`
- `docs: update API reference for new endpoint`
- `refactor: simplify index build logic`

6. **Push and Create PR**
```bash
git push origin feature/my-feature
```

Create pull request on GitHub with:
- Clear title
- Description of changes
- Related issue number
- Screenshots (if UI changes)

### Code Review Guidelines

**For Contributors:**
- Keep PRs small and focused
- Write clear descriptions
- Add tests for new code
- Update documentation
- Respond to feedback promptly

**For Reviewers:**
- Review within 48 hours
- Be constructive and specific
- Ask questions for clarification
- Approve when ready

### Release Process

1. **Version Bump**
```python
# apps/api/app/core/config.py
app_version: str = "0.2.0"  # Update version
```

2. **Update Changelog**
```markdown
## [0.2.0] - 2026-02-10

### Added
- New Cohere embedding provider
- Async batch processing for documents

### Fixed
- Sparse vector format error
- Memory leak in embedding cache

### Changed
- Improved error messages for API errors
```

3. **Tag Release**
```bash
git tag v0.2.0
git push origin v0.2.0
```

4. **Build and Push Images**
```bash
docker build -t myorg/rag-backend:0.2.0 -f apps/api/Dockerfile .
docker push myorg/rag-backend:0.2.0
```

---

## Useful Development Commands

```bash
# Format code
black apps/
isort apps/

# Lint
ruff check apps/
mypy apps/

# Run tests
pytest
pytest --cov
pytest -v
pytest -k "test_name"

# Database migrations
cd apps/api
alembic revision --autogenerate -m "message"
alembic upgrade head
alembic downgrade -1

# Docker development
docker compose up -d
docker compose logs -f backend
docker compose restart backend
docker exec -it rag-backend bash

# Python shell in container
docker exec -it rag-backend python
>>> from apps.api.app.main import app

# Database shell
docker exec -it rag-postgres psql -U raguser -d ragdb

# Clean up
docker compose down
docker compose down -v  # With volumes
docker system prune -a  # Clean Docker
```

---

## Resources

**Documentation:**
- FastAPI: https://fastapi.tiangolo.com/
- LlamaIndex: https://docs.llamaindex.ai/
- Qdrant: https://qdrant.tech/documentation/
- SQLAlchemy: https://docs.sqlalchemy.org/
- Pydantic: https://docs.pydantic.dev/

**Tools:**
- Docker: https://docs.docker.com/
- pytest: https://docs.pytest.org/
- uv: https://github.com/astral-sh/uv

**Communities:**
- LlamaIndex Discord
- FastAPI Discord
- Stack Overflow
