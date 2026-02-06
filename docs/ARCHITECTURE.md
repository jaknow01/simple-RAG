# System Architecture

This document provides a comprehensive overview of the Simple RAG system architecture, component interactions, and design patterns.

## Table of Contents
- [High-Level Architecture](#high-level-architecture)
- [Backend Architecture](#backend-architecture)
- [Frontend Architecture](#frontend-architecture)
- [Data Layer](#data-layer)
- [Service Layer](#service-layer)
- [Design Patterns](#design-patterns)
- [Scalability Considerations](#scalability-considerations)

## High-Level Architecture

### Component Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                         User Layer                                │
│  Web Browser ──▶ React Frontend (Port 3000)                      │
└─────────────────────────┬────────────────────────────────────────┘
                          │ HTTP/REST
┌─────────────────────────▼────────────────────────────────────────┐
│                    Application Layer                              │
│  FastAPI Backend (Port 8080)                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────┐        │
│  │  API Routes  │  │   Services   │  │  Job Runner    │        │
│  │  (FastAPI)   │  │  (Business)  │  │  (Async Tasks) │        │
│  └──────┬───────┘  └──────┬───────┘  └────────┬───────┘        │
│         │                  │                    │                 │
│  ┌──────▼──────────────────▼────────────────────▼─────┐         │
│  │            Repository Layer (Data Access)           │         │
│  └──────┬────────────────┬──────────────────┬──────────┘         │
└─────────┼────────────────┼──────────────────┼───────────────────┘
          │                │                  │
┌─────────▼────────┐  ┌───▼──────────┐  ┌────▼─────────┐
│   PostgreSQL     │  │    Qdrant    │  │Parser Service│
│   (Metadata)     │  │   (Vectors)  │  │  (DeepDoc)   │
│   Port 5432      │  │  Port 6333   │  │  Port 8000   │
└──────────────────┘  └──────────────┘  └──────────────┘
```

### Service Communication

**Synchronous (Request/Response):**
- Frontend ↔ Backend: REST API calls
- Backend ↔ PostgreSQL: Database queries
- Backend ↔ Qdrant: Vector operations
- Backend ↔ Parser: Document parsing requests

**Asynchronous (Background Jobs):**
- Index building
- Document parsing
- Evaluation execution
- Bulk imports

## Backend Architecture

### Layered Architecture

The backend follows a clean layered architecture pattern:

```
┌─────────────────────────────────────────────┐
│          API Layer (FastAPI Routes)         │
│  - Request validation                       │
│  - Response serialization                   │
│  - HTTP error handling                      │
└────────────────┬────────────────────────────┘
                 │
┌────────────────▼────────────────────────────┐
│         Schema Layer (Pydantic)             │
│  - Request/Response models                  │
│  - Validation rules                         │
│  - Type conversion                          │
└────────────────┬────────────────────────────┘
                 │
┌────────────────▼────────────────────────────┐
│         Service Layer (Business Logic)      │
│  - RAG operations                           │
│  - Document processing                      │
│  - Evaluation logic                         │
│  - Job management                           │
└────────────────┬────────────────────────────┘
                 │
┌────────────────▼────────────────────────────┐
│         Domain Layer (Business Entities)    │
│  - Dataset, Document, Index                 │
│  - Configuration                            │
│  - Evaluation                               │
└────────────────┬────────────────────────────┘
                 │
┌────────────────▼────────────────────────────┐
│      Persistence Layer (Repositories)       │
│  - CRUD operations                          │
│  - Query optimization                       │
│  - Transaction management                   │
└────────────────┬────────────────────────────┘
                 │
┌────────────────▼────────────────────────────┐
│          Data Layer (Databases)             │
│  - PostgreSQL (metadata)                    │
│  - Qdrant (vectors)                         │
└─────────────────────────────────────────────┘
```

### Directory Structure

```
apps/api/
├── app/
│   ├── main.py                 # Application entry point
│   ├── core/
│   │   ├── config.py           # Settings management
│   │   └── security.py         # Auth (future)
│   ├── api/
│   │   ├── deps.py             # Dependency injection
│   │   ├── health.py           # Health check routes
│   │   ├── datasets.py         # Dataset CRUD
│   │   ├── documents.py        # Document management
│   │   ├── configs.py          # Configuration CRUD
│   │   ├── indexes.py          # Index management
│   │   ├── queries.py          # RAG query execution
│   │   ├── evaluations.py      # Evaluation management
│   │   └── jobs.py             # Job monitoring
│   ├── domain/
│   │   ├── base.py             # Base models
│   │   ├── dataset.py          # Dataset entities
│   │   ├── document.py         # Document entities
│   │   ├── config.py           # RAG configuration
│   │   ├── index.py            # Index entities
│   │   ├── job.py              # Job entities
│   │   └── evaluation.py       # Evaluation entities
│   ├── schemas/
│   │   └── [same structure as domain, but for API]
│   ├── persistence/
│   │   ├── models.py           # SQLAlchemy ORM models
│   │   ├── repository.py       # Base repository + implementations
│   │   └── database.py         # Database session management
│   ├── services/
│   │   ├── rag/
│   │   │   ├── index_service.py      # Index building
│   │   │   ├── query_service.py      # Query execution
│   │   │   └── evaluation_service.py # Evaluation
│   │   ├── llm/
│   │   │   ├── embeddings.py         # Embedding models
│   │   │   ├── llm.py                # LLM providers
│   │   │   └── chunkers.py           # Text chunking
│   │   ├── readers/
│   │   │   ├── factory.py            # Reader selection
│   │   │   ├── parser_service.py     # DeepDoc integration
│   │   │   └── parsed_content.py     # Cached content
│   │   ├── retrieval/
│   │   │   ├── factory.py            # Retriever factory
│   │   │   └── rerankers.py          # Reranking strategies
│   │   └── vector_store/
│   │       ├── factory.py            # Vector store abstraction
│   │       └── qdrant_store.py       # Qdrant implementation
│   └── jobs/
│       ├── runner.py           # Job execution engine
│       └── handlers.py         # Job type handlers
├── alembic/                    # Database migrations
└── tests/                      # Test suite
```

### Key Components

#### 1. API Layer (`app/api/`)

**Responsibilities:**
- HTTP request/response handling
- Input validation via Pydantic
- Dependency injection
- Error handling and status codes

**Example Route Structure:**
```python
@router.post("/query", response_model=QueryResponse)
async def execute_query(
    request: QueryRequest,
    query_service: QueryServiceDep,
) -> QueryResponse:
    """Execute RAG query with answer generation."""
    result = await query_service.query(
        index_id=request.index_id,
        query=request.query,
        config=request.config,
    )
    return QueryResponse.from_domain(result)
```

#### 2. Service Layer (`app/services/`)

**RAG Services:**
- `IndexService` - Builds vector indexes from datasets
- `QueryService` - Executes queries and generates answers
- `EvaluationService` - Runs evaluations and computes metrics

**LLM Services:**
- `EmbeddingModelFactory` - Creates embedding models
- `LLMProvider` - Manages LLM connections
- `ChunkerFactory` - Provides text chunking strategies

**Reader Services:**
- `DocumentReaderFactory` - Selects appropriate reader
- `ParserServiceReader` - Integrates with DeepDoc
- `ParsedContentReader` - Loads cached parses

**Retrieval Services:**
- `RetrieverFactory` - Creates retrievers (dense/sparse/hybrid)
- `RerankerFactory` - Provides reranking strategies
- `VectorStoreFactory` - Manages vector store connections

#### 3. Domain Layer (`app/domain/`)

**Core Entities:**

```python
# Base entity with UUID and timestamps
class Entity(DomainModel):
    id: UUID
    created_at: datetime
    updated_at: datetime

# Example domain model
class Index(Entity):
    name: str
    dataset_id: UUID
    config_id: UUID
    config_snapshot: dict[str, Any]  # Frozen config
    status: IndexStatus
    collection_name: str
    chunk_count: int
    vector_dimension: int
```

**Design Principles:**
- Domain models are framework-agnostic
- Business logic resides here
- Rich models with behavior, not just data
- Validation rules defined with Pydantic

#### 4. Persistence Layer (`app/persistence/`)

**Repository Pattern:**

```python
class BaseRepository[T]:
    """Generic CRUD operations."""

    async def create(self, **kwargs) -> T: ...
    async def get_by_id(self, id: UUID) -> T | None: ...
    async def get_all(self, skip: int, limit: int) -> list[T]: ...
    async def update(self, id: UUID, **kwargs) -> T: ...
    async def delete(self, id: UUID) -> None: ...

class IndexRepository(BaseRepository[IndexModel]):
    """Index-specific queries."""

    async def get_by_dataset(
        self,
        dataset_id: UUID
    ) -> list[IndexModel]: ...

    async def get_by_status(
        self,
        status: IndexStatus
    ) -> list[IndexModel]: ...
```

**Benefits:**
- Decouples business logic from data access
- Enables easy testing with mock repositories
- Centralizes query logic
- Provides transaction boundaries

### Job System Architecture

```
┌─────────────────────────────────────────────────┐
│              Job Submission                      │
│  API Endpoint ──▶ Create Job ──▶ Submit to Queue│
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────┐
│              Job Runner                          │
│  ┌────────────────────────────────────────┐    │
│  │  Semaphore (Concurrency Control)       │    │
│  │  Max 5 concurrent jobs                 │    │
│  └────────┬───────────────────────────────┘    │
│           │                                      │
│  ┌────────▼───────────────────────────────┐    │
│  │  asyncio.create_task(job_func)         │    │
│  │  - on_start callback                   │    │
│  │  - on_progress callback (updates DB)   │    │
│  │  - on_complete callback (store result) │    │
│  │  - on_error callback (log error)       │    │
│  └────────────────────────────────────────┘    │
└─────────────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────┐
│           Job Handlers                           │
│  - handle_index_build(...)                      │
│  - handle_document_parse(...)                   │
│  - handle_evaluation_run(...)                   │
│  - handle_dataset_import(...)                   │
└─────────────────────────────────────────────────┘
```

**Job Lifecycle:**
1. **PENDING** - Job created, waiting for worker
2. **RUNNING** - Worker executing job
3. **SUCCEEDED** - Job completed successfully
4. **FAILED** - Job encountered error
5. **CANCELLED** - User cancelled job

## Frontend Architecture

### Component Hierarchy

```
┌─────────────────────────────────────────────────┐
│              App Root                            │
│  - Router configuration                          │
│  - Global providers (Query, Theme)              │
└────────────────┬────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────┐
│              Layout                              │
│  - Navigation sidebar                            │
│  - Header with search                            │
│  - Content area                                  │
└────────────────┬────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────┐
│              Pages                               │
│  Dashboard | Datasets | Configs | Indexes       │
│  Evaluations | Jobs | Chat                      │
└────────────────┬────────────────────────────────┘
                 │
┌────────────────▼────────────────────────────────┐
│            Components                            │
│  - Shared UI components (Button, Card, etc.)   │
│  - Feature components (DataTable, Charts)       │
│  - Form components (Input, Select, etc.)        │
└─────────────────────────────────────────────────┘
```

### State Management Strategy

**TanStack Query (React Query):**
- Server state caching
- Automatic refetching
- Optimistic updates
- Background sync

```typescript
// Example query hook
const { data: indexes, isLoading } = useQuery({
  queryKey: ['indexes', datasetId],
  queryFn: () => indexesApi.list(0, 100, datasetId),
  staleTime: 30000, // 30 seconds
})

// Example mutation
const createMutation = useMutation({
  mutationFn: indexesApi.create,
  onSuccess: () => {
    queryClient.invalidateQueries(['indexes'])
    toast.success('Index created')
  },
})
```

**Zustand (Lightweight Global State):**
- UI state (sidebar, theme)
- User preferences
- Job notifications

```typescript
interface AppState {
  jobs: Job[]
  addJob: (job: Job) => void
  updateJob: (id: string, updates: Partial<Job>) => void
}

const useAppStore = create<AppState>((set) => ({
  jobs: [],
  addJob: (job) => set((state) => ({
    jobs: [...state.jobs, job]
  })),
  updateJob: (id, updates) => set((state) => ({
    jobs: state.jobs.map(j =>
      j.id === id ? { ...j, ...updates } : j
    ),
  })),
}))
```

### Data Fetching Patterns

**List Pages:**
```typescript
// Pagination, filtering, and search
const { data, isLoading } = useQuery({
  queryKey: ['datasets', page, filters],
  queryFn: () => datasetsApi.list(page * 20, 20, filters),
})
```

**Detail Pages:**
```typescript
// Fetch parent + related resources in parallel
const { data: index } = useQuery({
  queryKey: ['indexes', id],
  queryFn: () => indexesApi.get(id),
})

const { data: dataset } = useQuery({
  queryKey: ['datasets', index?.dataset_id],
  queryFn: () => datasetsApi.get(index.dataset_id),
  enabled: !!index?.dataset_id, // Only fetch when we have ID
})
```

## Data Layer

### PostgreSQL Schema

**Tables and Relationships:**

```sql
-- Core entities
datasets (id, name, description, tags, metadata)
  ↓ one-to-many
documents (id, dataset_id, filename, status, storage_path)

rag_configs (id, name, chunking_config, embedding_config, ...)
  ↓ referenced by
indexes (id, dataset_id, config_id, config_snapshot, status)

-- Evaluation
evaluation_sets (id, dataset_id, name, questions)
  ↓ one-to-many
evaluation_runs (id, evaluation_set_id, index_id, metrics)

-- Background jobs
jobs (id, job_type, target_id, status, progress, result)
```

**Key Constraints:**
- Foreign keys with CASCADE DELETE
- Unique constraints on (dataset_id, content_hash) for documents
- Check constraints on status enums
- Index on frequently queried fields

### Qdrant Collections

**Collection Structure:**
```python
collection_name = f"index_{index_id}"

point = {
    "id": str(uuid4()),
    "vector": {
        "dense": [0.1, 0.2, ...],  # Embedding vector
        "sparse": {                 # BM25 sparse vector
            "indices": [1, 5, 10],
            "values": [0.5, 0.3, 0.1]
        }
    },
    "payload": {
        "text": "chunk content",
        "document_id": "uuid",
        "source": "filename.pdf",
        "chunk_index": 0,
        "page_number": 1,
        # ... other metadata
    }
}
```

**Collection Management:**
- One collection per index
- Collections deleted when index is deleted
- Hybrid search enabled for collections
- Payloads indexed for filtering

## Service Layer Deep Dive

### Index Building Pipeline

```
1. Initialize
   ├─ Load embedding model
   ├─ Detect vector dimensions
   └─ Create Qdrant collection

2. Load Documents (per document)
   ├─ Check for cached parse
   ├─ Parse document (built-in or DeepDoc)
   ├─ Extract text and metadata
   └─ Progress callback (N%)

3. Chunk Documents
   ├─ Apply chunking strategy
   ├─ Filter empty chunks
   └─ Create TextNode objects

4. Generate Embeddings
   ├─ Batch nodes (default 100)
   ├─ Call embedding model
   ├─ Attach embeddings to nodes
   └─ Progress callback (80%)

5. Build Sparse Vectors (if hybrid)
   ├─ Extract text corpus
   ├─ Compute BM25 weights
   └─ Create sparse vectors

6. Index in Qdrant
   ├─ Insert points with vectors
   ├─ Store metadata in payload
   ├─ Progress callback (95%)
   └─ Mark index READY
```

### Query Execution Pipeline

```
1. Load Index
   ├─ Get index metadata from DB
   ├─ Load config snapshot
   └─ Connect to Qdrant collection

2. Create Retriever
   ├─ Dense: VectorStoreIndex.as_retriever()
   ├─ Sparse: BM25Retriever(stored_texts)
   └─ Hybrid: Qdrant native hybrid search

3. Retrieve Nodes
   ├─ Execute similarity search
   ├─ Retrieve top-k chunks
   └─ Return ranked nodes

4. Rerank (optional)
   ├─ Cohere / Cross-Encoder / LLM
   ├─ Re-score all nodes
   └─ Re-sort by new scores

5. Generate Answer (optional)
   ├─ Build context from nodes
   ├─ Format prompt template
   ├─ Call LLM
   └─ Return answer + sources
```

## Design Patterns

### 1. Factory Pattern

Used for creating providers based on configuration:

```python
class EmbeddingModelFactory:
    @staticmethod
    def create(config: EmbeddingConfig) -> BaseEmbedding:
        if config.provider == "openai":
            return OpenAIEmbedding(...)
        elif config.provider == "google":
            return GeminiEmbedding(...)
        # ...
```

### 2. Repository Pattern

Abstracts data access:

```python
class DatasetRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, name: str, **kwargs) -> Dataset:
        dataset = DatasetModel(name=name, **kwargs)
        self.session.add(dataset)
        await self.session.flush()
        return dataset
```

### 3. Dependency Injection

FastAPI dependencies for loose coupling:

```python
async def get_dataset_repo(
    db: DbSession
) -> DatasetRepository:
    return DatasetRepository(db)

@router.get("/datasets")
async def list_datasets(
    repo: DatasetRepoDep,  # Injected
):
    return await repo.get_all()
```

### 4. Strategy Pattern

Different chunking/retrieval strategies:

```python
class ChunkerFactory:
    @staticmethod
    def create(config: ChunkingConfig) -> NodeParser:
        if config.strategy == "token":
            return TokenTextSplitter(...)
        elif config.strategy == "sentence":
            return SentenceSplitter(...)
        # ...
```

### 5. Observer Pattern

Job progress callbacks:

```python
async def build_index(
    progress_callback: Callable[[int, str], None]
):
    progress_callback(10, "Loading documents")
    # ... work
    progress_callback(50, "Generating embeddings")
    # ... work
    progress_callback(100, "Complete")
```

## Scalability Considerations

### Current Architecture (Single-Node)

**Bottlenecks:**
- Single job runner (5 concurrent jobs max)
- In-process job queue
- Shared Qdrant instance

**Suitable For:**
- Development and research
- Small to medium datasets (<10K documents)
- <10 concurrent users

### Scaling Strategies

**Horizontal Scaling (Future):**

1. **External Job Queue**
   - Replace in-process queue with Celery + Redis/RabbitMQ
   - Multiple worker nodes
   - Distributed job processing

2. **Qdrant Clustering**
   - Qdrant cluster mode
   - Horizontal scaling for vector search
   - Replication for reliability

3. **PostgreSQL Read Replicas**
   - Read-heavy operations from replicas
   - Write operations to primary
   - Connection pooling (PgBouncer)

4. **API Load Balancing**
   - Multiple backend instances
   - Load balancer (nginx, HAProxy)
   - Session affinity not required (stateless API)

5. **Caching Layer**
   - Redis for frequently accessed data
   - Query result caching
   - Configuration caching

**Vertical Scaling:**
- More CPU cores for parallel embedding generation
- More RAM for larger indexes
- GPU for faster embedding models
- SSD storage for faster Qdrant operations

### Resource Requirements by Scale

| Scale | Documents | Chunks | RAM | CPU | Storage |
|-------|-----------|--------|-----|-----|---------|
| Small | <1K | <10K | 8GB | 4 cores | 50GB |
| Medium | 1K-10K | 10K-100K | 16GB | 8 cores | 200GB |
| Large | 10K-100K | 100K-1M | 32GB+ | 16+ cores | 500GB+ |
| Enterprise | >100K | >1M | 64GB+ | 32+ cores | 1TB+ |

## Security Architecture

### Current Implementation

**Data Protection:**
- Content-based deduplication (SHA-256)
- Document immutability after indexing
- Configuration snapshots prevent tampering

**API Security:**
- CORS configuration
- Request validation (Pydantic)
- Error message sanitization

**Database:**
- Parameterized queries (SQLAlchemy)
- Foreign key constraints
- Cascade deletion rules

### Future Considerations

**Authentication & Authorization:**
- JWT-based authentication
- Role-based access control (RBAC)
- API key management

**Data Encryption:**
- TLS for all connections
- Encryption at rest for sensitive data
- Secrets management (HashiCorp Vault)

**Audit Logging:**
- Action tracking
- Access logs
- Change history

## Monitoring and Observability

### Current Logging

**Structured Logging:**
```python
logger.info(
    "Index build started",
    extra={
        "index_id": str(index_id),
        "dataset_id": str(dataset_id),
        "chunk_count": len(chunks)
    }
)
```

**Log Levels:**
- DEBUG: Detailed diagnostic information
- INFO: General informational messages
- WARNING: Recoverable issues
- ERROR: Errors requiring attention
- CRITICAL: System-level failures

### Health Checks

**Endpoints:**
- `/health` - API health
- `/health/database` - PostgreSQL connectivity
- `/health/parser` - Parser service availability

**Docker Health Checks:**
- Backend: HTTP check every 30s
- PostgreSQL: `pg_isready` check
- Qdrant: Health endpoint check

### Future Monitoring

**Metrics Collection:**
- Prometheus for metrics
- Grafana for visualization
- Request latency histograms
- Job completion rates
- Error rates by endpoint

**Distributed Tracing:**
- OpenTelemetry integration
- Request tracing across services
- Performance bottleneck identification

**Alerting:**
- Failed job alerts
- High error rate alerts
- Resource utilization alerts

## Summary

The Simple RAG architecture provides:

✅ **Clean separation of concerns** - Layered architecture with clear boundaries

✅ **Extensibility** - Factory patterns for easy provider addition

✅ **Maintainability** - Repository pattern and dependency injection

✅ **Scalability** - Async design ready for horizontal scaling

✅ **Type safety** - Pydantic models throughout the stack

✅ **Testability** - Mock-friendly design with interface abstractions

The system is production-ready for research and medium-scale deployments, with a clear path to enterprise scaling through external job queues, database clustering, and horizontal API scaling.
