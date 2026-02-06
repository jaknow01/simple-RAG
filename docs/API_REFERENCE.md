# API Reference

Complete REST API documentation for the RAG Experimentation Platform.

## Base URL

```
http://localhost:8080/api/v1
```

## API Documentation

- Swagger UI: `http://localhost:8080/docs`
- ReDoc: `http://localhost:8080/redoc`
- OpenAPI JSON: `http://localhost:8080/openapi.json`

---

## Health Check

### GET /health

Check API health status.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2026-02-05T12:00:00Z",
  "version": "0.1.0"
}
```

**Status Codes:**
- `200 OK` - Service is healthy
- `503 Service Unavailable` - Service is unhealthy

---

## Datasets

Datasets organize collections of documents for indexing.

### POST /datasets

Create a new dataset.

**Request Body:**
```json
{
  "name": "My Dataset",
  "description": "Collection of technical documentation",
  "tags": ["technical", "docs"],
  "metadata": {
    "source": "internal",
    "version": "1.0"
  }
}
```

**Response:** `201 Created`
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "My Dataset",
  "description": "Collection of technical documentation",
  "document_count": 0,
  "total_size_bytes": 0,
  "tags": ["technical", "docs"],
  "metadata": {"source": "internal", "version": "1.0"},
  "created_at": "2026-02-05T12:00:00Z",
  "updated_at": "2026-02-05T12:00:00Z"
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8080/api/v1/datasets" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Dataset",
    "description": "Collection of technical documentation"
  }'
```

### GET /datasets

List all datasets with pagination.

**Query Parameters:**
- `skip` (int, default: 0) - Number of records to skip
- `limit` (int, default: 20, max: 100) - Number of records to return

**Response:** `200 OK`
```json
{
  "items": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "My Dataset",
      "description": "Collection of technical documentation",
      "document_count": 5,
      "total_size_bytes": 1024000,
      "created_at": "2026-02-05T12:00:00Z"
    }
  ],
  "total": 1,
  "skip": 0,
  "limit": 20
}
```

### GET /datasets/{dataset_id}

Get a specific dataset.

**Response:** `200 OK`
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "My Dataset",
  "description": "Collection of technical documentation",
  "document_count": 5,
  "total_size_bytes": 1024000,
  "tags": ["technical", "docs"],
  "metadata": {"source": "internal"},
  "created_at": "2026-02-05T12:00:00Z",
  "updated_at": "2026-02-05T12:00:00Z"
}
```

### PATCH /datasets/{dataset_id}

Update a dataset.

**Request Body:**
```json
{
  "name": "Updated Dataset Name",
  "description": "Updated description"
}
```

### DELETE /datasets/{dataset_id}

Delete a dataset and all its documents.

**Response:** `200 OK`
```json
{
  "success": true,
  "message": "Dataset 550e8400-e29b-41d4-a716-446655440000 deleted"
}
```

---

## Documents

Upload and manage documents within datasets.

### POST /documents/upload/{dataset_id}

Upload a document to a dataset.

**Request:** Multipart form data
- `file` (required) - Document file

**Supported Formats:**
- PDF, TXT, MD, HTML, DOCX, CSV, JSON

**Response:** `201 Created`
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "filename": "document.pdf",
  "document_type": "pdf",
  "size_bytes": 102400,
  "status": "pending"
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8080/api/v1/documents/upload/{dataset_id}" \
  -F "file=@/path/to/document.pdf"
```

**Status Codes:**
- `201 Created` - Document uploaded successfully
- `404 Not Found` - Dataset not found
- `409 Conflict` - Document with same content already exists

### GET /documents/dataset/{dataset_id}

List documents in a dataset.

**Query Parameters:**
- `skip` (int, default: 0)
- `limit` (int, default: 20, max: 100)

**Response:** `200 OK`
```json
{
  "items": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440001",
      "filename": "document.pdf",
      "document_type": "pdf",
      "size_bytes": 102400,
      "status": "ready",
      "created_at": "2026-02-05T12:00:00Z"
    }
  ],
  "total": 1,
  "skip": 0,
  "limit": 20
}
```

### GET /documents/{document_id}

Get a specific document.

**Response:** `200 OK`
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "dataset_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "document.pdf",
  "document_type": "pdf",
  "mime_type": "application/pdf",
  "content_hash": "sha256:abc123...",
  "size_bytes": 102400,
  "page_count": 10,
  "status": "ready",
  "error_message": null,
  "metadata": {},
  "created_at": "2026-02-05T12:00:00Z",
  "updated_at": "2026-02-05T12:00:00Z"
}
```

### POST /documents/{document_id}/parse

Trigger document parsing.

**Request Body:**
```json
{
  "async_processing": true
}
```

**Response:** `200 OK`
```json
{
  "document_id": "660e8400-e29b-41d4-a716-446655440001",
  "status": "processing",
  "job_id": "770e8400-e29b-41d4-a716-446655440002",
  "message": "Document parsing started"
}
```

### DELETE /documents/{document_id}

Delete a document.

---

## Configurations

Define RAG configurations for chunking, embedding, retrieval, and LLM settings.

### POST /configs

Create a new RAG configuration.

**Request Body:**
```json
{
  "name": "Default Config",
  "description": "Standard configuration for technical docs",
  "chunking": {
    "strategy": "token",
    "chunk_size": 1000,
    "chunk_overlap": 100
  },
  "embedding": {
    "provider": "openai",
    "model_name": "text-embedding-3-small",
    "batch_size": 100
  },
  "retrieval": {
    "mode": "hybrid",
    "top_k": 5,
    "alpha": 0.5,
    "enable_rerank": false
  },
  "llm": {
    "provider": "openai",
    "model_name": "gpt-4o-mini",
    "temperature": 0.1,
    "max_tokens": 1024
  }
}
```

**Chunking Strategies:**
- `token` - Token-based chunking (default)
- `sentence` - Sentence-based chunking
- `semantic` - Semantic chunking (groups similar content)
- `fixed` - Fixed character-based chunking

**Embedding Providers:**
- `openai` - OpenAI embeddings
- `google` - Google Gemini embeddings
- `huggingface` - HuggingFace models (local)
- `local` - Custom local models

**Retrieval Modes:**
- `dense` - Pure vector similarity
- `sparse` - BM25 keyword search
- `hybrid` - Combined dense + BM25 with RRF (default)

**Response:** `201 Created`
```json
{
  "id": "880e8400-e29b-41d4-a716-446655440003",
  "name": "Default Config",
  "description": "Standard configuration for technical docs",
  "is_mutable": true,
  "chunking": {...},
  "embedding": {...},
  "retrieval": {...},
  "llm": {...},
  "created_at": "2026-02-05T12:00:00Z",
  "updated_at": "2026-02-05T12:00:00Z"
}
```

### GET /configs

List all configurations.

### GET /configs/{config_id}

Get a specific configuration.

### PATCH /configs/{config_id}

Update a configuration (only if mutable).

**Note:** Configurations become immutable after being used in an index build.

### DELETE /configs/{config_id}

Delete a configuration (only if not used by any index).

### GET /configs/defaults

Get default configuration values from environment.

---

## Indexes

Build vector indexes from datasets using configurations.

### POST /indexes

Create an index definition.

**Request Body:**
```json
{
  "name": "Tech Docs Index",
  "description": "Index for technical documentation",
  "dataset_id": "550e8400-e29b-41d4-a716-446655440000",
  "config_id": "880e8400-e29b-41d4-a716-446655440003"
}
```

**Response:** `201 Created`
```json
{
  "id": "990e8400-e29b-41d4-a716-446655440004",
  "name": "Tech Docs Index",
  "description": "Index for technical documentation",
  "dataset_id": "550e8400-e29b-41d4-a716-446655440000",
  "config_id": "880e8400-e29b-41d4-a716-446655440003",
  "config_snapshot": {...},
  "status": "pending",
  "chunk_count": 0,
  "vector_dimension": null,
  "collection_name": "idx_990e8400_e29b_41d4_a716_446655440004",
  "created_at": "2026-02-05T12:00:00Z",
  "updated_at": "2026-02-05T12:00:00Z"
}
```

### POST /indexes/{index_id}/build

Start building the index.

**Request Body:**
```json
{
  "async_processing": true
}
```

**Response:** `200 OK`
```json
{
  "index_id": "990e8400-e29b-41d4-a716-446655440004",
  "status": "building",
  "job_id": "aa0e8400-e29b-41d4-a716-446655440005",
  "message": "Index build started"
}
```

**Index Status Flow:**
1. `pending` - Index created, not built
2. `building` - Currently building
3. `ready` - Built and ready for queries
4. `failed` - Build failed (see error_message)

### GET /indexes

List all indexes.

**Query Parameters:**
- `skip`, `limit` - Pagination
- `dataset_id` - Filter by dataset

### GET /indexes/{index_id}

Get a specific index with full details.

### GET /indexes/{index_id}/stats

Get index statistics.

**Response:** `200 OK`
```json
{
  "index_id": "990e8400-e29b-41d4-a716-446655440004",
  "name": "Tech Docs Index",
  "status": "ready",
  "chunk_count": 1234,
  "vector_dimension": 1536,
  "collection_name": "idx_990e8400_e29b_41d4_a716_446655440004",
  "dataset_name": "My Dataset",
  "config_name": "Default Config"
}
```

### DELETE /indexes/{index_id}

Delete an index and its vector data.

---

## Queries

Execute RAG queries against built indexes.

### POST /query

Execute a RAG query with retrieval and generation.

**Request Body:**
```json
{
  "index_id": "990e8400-e29b-41d4-a716-446655440004",
  "query": "What are the benefits of RAG?",
  "generate_answer": true,
  "top_k": 5,
  "config_id": null
}
```

**Parameters:**
- `index_id` (required) - Index to query
- `query` (required) - Query text
- `generate_answer` (default: true) - Generate LLM answer or return chunks only
- `top_k` (optional) - Override retrieval top_k
- `config_id` (optional) - Use different config than index's

**Response:** `200 OK`
```json
{
  "query": "What are the benefits of RAG?",
  "answer": "RAG (Retrieval-Augmented Generation) provides several benefits...",
  "chunks": [
    {
      "text": "RAG combines retrieval with generation...",
      "score": 0.85,
      "node_id": "node_123",
      "metadata": {
        "filename": "document.pdf",
        "page": 5
      }
    }
  ],
  "metadata": {
    "retrieval_time_ms": 45,
    "generation_time_ms": 1200,
    "model": "gpt-4o-mini"
  }
}
```

### POST /query/retrieve

Retrieval only (no generation).

**Request Body:**
```json
{
  "index_id": "990e8400-e29b-41d4-a716-446655440004",
  "query": "What are the benefits of RAG?",
  "generate_answer": false,
  "top_k": 10
}
```

**Response:** `200 OK`
```json
{
  "query": "What are the benefits of RAG?",
  "chunks": [...],
  "metadata": {
    "retrieval_time_ms": 45,
    "mode": "hybrid"
  }
}
```

### POST /query/chat

Chat interface with conversation history.

**Request Body:**
```json
{
  "index_id": "990e8400-e29b-41d4-a716-446655440004",
  "messages": [
    {"role": "user", "content": "What is RAG?"},
    {"role": "assistant", "content": "RAG stands for..."},
    {"role": "user", "content": "What are its benefits?"}
  ],
  "config_id": null
}
```

**Response:** `200 OK`
```json
{
  "message": {
    "role": "assistant",
    "content": "Based on the context, RAG provides..."
  },
  "sources": [...],
  "metadata": {...}
}
```

### POST /query/similarity

Direct similarity search without LLM.

**Request Body:**
```json
{
  "index_id": "990e8400-e29b-41d4-a716-446655440004",
  "query": "machine learning",
  "top_k": 10,
  "score_threshold": 0.7
}
```

**Response:** `200 OK`
```json
{
  "query": "machine learning",
  "results": [...],
  "total_results": 8
}
```

---

## Evaluations

Evaluate index performance with test sets.

### POST /evaluations/sets

Create an evaluation set.

**Request Body:**
```json
{
  "name": "Tech Docs Eval Set",
  "description": "Questions for technical documentation",
  "dataset_id": "550e8400-e29b-41d4-a716-446655440000",
  "questions": [
    {
      "question": "What is RAG?",
      "expected_sources": ["rag_intro.pdf"],
      "expected_answer": "RAG combines retrieval with generation..."
    }
  ],
  "metadata": {
    "version": "1.0",
    "created_by": "admin"
  }
}
```

**Response:** `201 Created`

### POST /evaluations/sets/upload-json

Upload evaluation set from JSON file.

**Request:** Multipart form data
- `file` (required) - JSON file
- `name` (required) - Name for the evaluation set
- `description` (optional)
- `dataset_id` (required)
- `metadata` (optional) - JSON string

**Supported Formats:**
1. Standard format:
```json
{
  "questions": [
    {
      "question": "What is RAG?",
      "expected_sources": ["doc.pdf"],
      "expected_answer": "RAG is..."
    }
  ],
  "metadata": {...}
}
```

2. RAGflow format:
```json
{
  "examples": [
    {
      "query": "What is RAG?",
      "reference_contexts": ["doc.pdf"],
      "reference_answer": "RAG is..."
    }
  ]
}
```

**cURL Example:**
```bash
curl -X POST "http://localhost:8080/api/v1/evaluations/sets/upload-json" \
  -F "file=@eval_set.json" \
  -F "name=My Eval Set" \
  -F "dataset_id=550e8400-e29b-41d4-a716-446655440000"
```

### GET /evaluations/sets

List evaluation sets.

### GET /evaluations/sets/{eval_set_id}

Get a specific evaluation set.

### POST /evaluations/run

Run an evaluation.

**Request Body:**
```json
{
  "evaluation_set_id": "bb0e8400-e29b-41d4-a716-446655440006",
  "index_id": "990e8400-e29b-41d4-a716-446655440004",
  "k_values": [1, 3, 5, 10],
  "async_processing": true
}
```

**Response:** `200 OK`
```json
{
  "run_id": "cc0e8400-e29b-41d4-a716-446655440007",
  "job_id": "dd0e8400-e29b-41d4-a716-446655440008",
  "status": "running",
  "message": "Evaluation started"
}
```

### GET /evaluations/runs

List evaluation runs.

**Query Parameters:**
- `index_id` - Filter by index
- `eval_set_id` - Filter by evaluation set

### GET /evaluations/runs/{run_id}

Get evaluation run results.

**Response:** `200 OK`
```json
{
  "id": "cc0e8400-e29b-41d4-a716-446655440007",
  "evaluation_set_id": "bb0e8400-e29b-41d4-a716-446655440006",
  "index_id": "990e8400-e29b-41d4-a716-446655440004",
  "metrics": {
    "recall_at_1": 0.75,
    "recall_at_3": 0.85,
    "recall_at_5": 0.90,
    "recall_at_10": 0.95,
    "hit_rate_at_1": 0.70,
    "hit_rate_at_3": 0.80,
    "hit_rate_at_5": 0.85,
    "hit_rate_at_10": 0.90,
    "mrr": 0.82
  },
  "detailed_results": [...],
  "created_at": "2026-02-05T12:00:00Z"
}
```

**Metrics Explained:**
- `recall_at_k` - Fraction of expected sources found in top-k results
- `hit_rate_at_k` - Fraction of queries with at least one expected source in top-k
- `mrr` - Mean Reciprocal Rank (average of 1/rank of first correct result)

### POST /evaluations/compare

Compare multiple indexes on the same evaluation set.

**Request Body:**
```json
{
  "evaluation_set_id": "bb0e8400-e29b-41d4-a716-446655440006",
  "index_ids": [
    "990e8400-e29b-41d4-a716-446655440004",
    "ee0e8400-e29b-41d4-a716-446655440009"
  ],
  "k_values": [1, 3, 5, 10]
}
```

**Response:** `200 OK`
```json
{
  "evaluation_set_id": "bb0e8400-e29b-41d4-a716-446655440006",
  "results": {
    "990e8400-e29b-41d4-a716-446655440004": {
      "recall_at_5": 0.90,
      "mrr": 0.82
    },
    "ee0e8400-e29b-41d4-a716-446655440009": {
      "recall_at_5": 0.85,
      "mrr": 0.78
    }
  },
  "best_index_id": "990e8400-e29b-41d4-a716-446655440004",
  "comparison_summary": "Best index by MRR: 990e8400... (MRR: 0.8200)"
}
```

---

## Jobs

Monitor background tasks.

### GET /jobs

List all jobs.

**Query Parameters:**
- `skip`, `limit` - Pagination
- `job_type` - Filter by type (index_build, document_parse, evaluation_run)
- `status` - Filter by status (pending, running, succeeded, failed)

**Response:** `200 OK`
```json
{
  "items": [
    {
      "id": "aa0e8400-e29b-41d4-a716-446655440005",
      "job_type": "index_build",
      "status": "running",
      "progress": 45,
      "progress_message": "Processing document 5 of 10",
      "target_type": "index",
      "target_id": "990e8400-e29b-41d4-a716-446655440004",
      "created_at": "2026-02-05T12:00:00Z",
      "started_at": "2026-02-05T12:00:01Z"
    }
  ],
  "total": 1,
  "skip": 0,
  "limit": 20
}
```

### GET /jobs/{job_id}

Get job details.

**Response:** `200 OK`
```json
{
  "id": "aa0e8400-e29b-41d4-a716-446655440005",
  "job_type": "index_build",
  "status": "succeeded",
  "progress": 100,
  "progress_message": "Index built successfully",
  "target_type": "index",
  "target_id": "990e8400-e29b-41d4-a716-446655440004",
  "result": {
    "chunk_count": 1234,
    "vector_dimension": 1536
  },
  "error_message": null,
  "created_at": "2026-02-05T12:00:00Z",
  "started_at": "2026-02-05T12:00:01Z",
  "completed_at": "2026-02-05T12:05:30Z"
}
```

---

## Error Responses

All endpoints return consistent error responses.

**400 Bad Request:**
```json
{
  "error": "Bad Request",
  "detail": "Invalid configuration: chunk_size must be between 100 and 8000"
}
```

**404 Not Found:**
```json
{
  "error": "Not Found",
  "detail": "Dataset 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

**409 Conflict:**
```json
{
  "error": "Conflict",
  "detail": "Dataset with name 'My Dataset' already exists"
}
```

**500 Internal Server Error:**
```json
{
  "error": "Internal Server Error",
  "detail": "An unexpected error occurred"
}
```

---

## Rate Limiting

Currently no rate limiting is implemented. For production deployments, consider adding rate limiting at the reverse proxy level (nginx, traefik).

---

## Authentication

Currently no authentication is implemented. For production deployments, consider:
- API keys
- JWT tokens
- OAuth 2.0

---

## Pagination

All list endpoints support pagination:
- `skip` (int) - Number of records to skip (default: 0)
- `limit` (int) - Number of records to return (default: 20, max: 100)

Response includes:
```json
{
  "items": [...],
  "total": 100,
  "skip": 0,
  "limit": 20
}
```

---

## Async Processing

Many operations support async processing:
- Document parsing
- Index building
- Evaluation runs

Set `async_processing: true` in the request to:
1. Get immediate response with job ID
2. Poll `/jobs/{job_id}` for progress
3. Retrieve results when complete

For synchronous operations, set `async_processing: false` (request waits for completion).
