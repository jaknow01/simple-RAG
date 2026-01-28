# CLAUDE.md - RAG Experimentation Platform (Enterprise MVP)

## 1. Project Overview & Intent
This repository contains a professional-grade RAG (Retrieval-Augmented Generation) experimentation platform. The primary goal is to compare different RAG configurations (chunking, embedding, retrieval strategies) on the same datasets with high reproducibility and modularity.
The core objective is to build a **RAG Experimentation and Reproducibility Platform**. Unlike a simple chatbot, this system is a laboratory for AI engineers to test, compare, and evaluate different RAG configurations side-by-side.

The platform must answer the question: *"Which chunking strategy, embedding model, and retrieval parameters yield the best results for our specific datasets?"*

### Key Value Propositions:
* **Experimentation**: Ability to derive multiple "Indexes" from a single "Dataset" to test different ingestion parameters.
* **Reproducibility**: Every index and evaluation run is tied to a specific, immutable configuration snapshot.
* **Evaluation-Centric**: The system focuses on retrieval-quality metrics (Recall, Hit Rate) to provide objective data on RAG performance. The file for standardized evaluations is data/rag_dataset.json

### User Journey / Core Workflow
1. **Data Ingestion**: User uploads a Dataset (PDFs, Text, CSVs).
2. **Parsing**: The system uses the `parser-service` (DeepDoc) to extract high-quality structured text from PDF documents and Llamaindex parsers for structured data sources.
3. **Index Building**: User defines a Config (e.g., TokenChunker with size 1000, OpenAI Embeddings). The system creates an Index.
4. **Experimentation**: User creates a *second* Index with a different Config (e.g., size 500, Local Embeddings) for the same Dataset.
5. **Evaluation**: User uploads an Eval Set (questions and gold sources) and runs it against both Indexes.
6. **Comparison**: User reviews metrics (Recall@k, HitRate@k) to determine the superior configuration.

## 2. System Architecture (Microservices)
The system is decomposed into independent services to allow for separate professional scaling and modularity:

* **frontend-app**: React/Next.js dashboard for dataset management, RAG configuration, and chat interface.
* **backend-service**: FastAPI + LlamaIndex. Handles RAG orchestration, vector store management, and query logic.
* **parser-service**: A dedicated service running RAGFlow’s DeepDoc engine. It exposes a REST API to transform complex PDFs into structured Markdown/JSON.
* **vector-store**: Qdrant (supporting dense and hybrid search).
* **database**: PostgreSQL (system of record for metadata, configs, and evaluation runs).

## 3. Technical Requirements
* **Language**: Python 3.11+.
* **RAG Engine**: LlamaIndex (Core framework).
* **Parsing**: DeepDoc (RAGFlow) via REST API used for parsing PDF documents. For structured data like SQL databases or CSV files use parsers from Llamaindex
* **Package Management**: `uv` (mandatory `pyproject.toml` and `uv.lock`).
* **Infrastructure**: Docker Compose (all services containerized).
* **Storage**: PostgreSQL for metadata; mounted volumes for raw documents and large artifacts.

## 4. Core Domain Model
* **Dataset**: Collection of raw documents and metadata.
* **Document**: Belongs to a dataset; contains filename, type, hash, and elastic JSON metadata for future filtering.
* **Index**: A derived artifact from a Dataset + Ingestion Config Snapshot (immutable).
* **Config**: Reusable parameters for LLM, embeddings, chunking, and retrieval.
* **Runs/Jobs**: Background tasks for index builds and evaluation runs with persistent status (PENDING, RUNNING, SUCCEEDED, FAILED).

## 5. RAG & Evaluation Logic
* **Retrieval**: Hybrid retrieval (Dense Vector + BM25) using Reciprocal Rank Fusion (RRF).
* **RAG Method**: "Stuff" approach (retrieve -> context chunks -> single prompt -> answer).
* **Chunking**: Token-based (default: 1000 tokens, 100 overlap).
* **Evaluation**: Retrieval-only metrics: Recall@k and HitRate@k for $k \in [3, 5, 10]$.
* **Integration**: `backend-service` implements a custom LlamaIndex reader to communicate with `parser-service`.

## 6. Coding Standards & Organization
* **Structure**: `apps/api/app/{api, schemas, services, domain, adapters, persistence, jobs}`.
* **Standards**: Strict type hinting, Pydantic v2 models, and async/await for I/O and service communication.
* **Job Runner**: In-process job runner isolated behind an interface for future migration to a queue worker.
* **Testing**: Pytest for unit and integration tests, including "fake" providers for offline deterministic testing.
* **Git**: The project is a git repo which means that you must document the elements that you build/modify with meaningful commits that will allow the developers to track the project's progress

## Current Status & Next Steps

### Completed Implementation (Session 2025-01-28)

**1. LlamaIndex Component Providers** (`apps/api/app/services/llm/`)
- `embeddings.py` - OpenAI, HuggingFace, Local embedding providers with factory pattern
- `llm.py` - OpenAI, Anthropic, Ollama LLM providers
- `chunkers.py` - Token, Sentence, Semantic chunking strategies
- `node_parser.py` - Document-to-node conversion utilities

**2. Vector Store Abstraction** (`apps/api/app/services/vector_store/`)
- `base.py` - VectorStoreConfig, VectorStoreProvider abstract class
- `qdrant.py` - Qdrant implementation with hybrid search support
- `factory.py` - VectorStoreFactory for creating vector stores

**3. Custom Document Readers** (`apps/api/app/services/readers/`)
- `parser_service.py` - ParserServiceReader communicating with parser-service via REST
- `structured.py` - CSVReader, JSONReader for local structured data
- `factory.py` - DocumentReaderFactory for selecting readers by document type

**4. Retrieval Components** (`apps/api/app/services/retrieval/`)
- `retrievers.py` - Dense, Sparse (BM25), Hybrid retriever factory
- `fusion.py` - Reciprocal Rank Fusion (RRF) implementation and RRFRetriever
- `rerankers.py` - Cohere, CrossEncoder, LLM reranker providers

**5. Core RAG Services** (`apps/api/app/services/rag/`)
- `index_service.py` - Build indexes from documents with progress tracking
- `query_service.py` - RAG queries with "stuff" approach
- `evaluation_service.py` - Compute Recall@k, HitRate@k, MRR metrics

**6. Background Job System** (`apps/api/app/jobs/`)
- `runner.py` - In-process async JobRunner with task management
- `handlers.py` - Job handlers for index_build, evaluation_run, document_parse

**7. API Schemas** (`apps/api/app/schemas/`)
- `base.py` - APIResponse, ErrorResponse, PaginatedResponse, HealthResponse
- `dataset.py`, `document.py`, `config.py`, `index.py` - CRUD schemas
- `query.py` - RAG query, chat, similarity search schemas
- `evaluation.py`, `job.py` - Evaluation and job monitoring schemas

**8. FastAPI Routes** (`apps/api/app/api/`)
- `health.py` - Health, readiness, liveness checks
- `datasets.py` - Dataset CRUD operations
- `documents.py` - Document upload, parsing, management
- `configs.py` - RAG configuration management with clone support
- `indexes.py` - Index creation and building
- `queries.py` - RAG queries, chat, similarity search
- `evaluations.py` - Evaluation sets and runs with comparison
- `jobs.py` - Job monitoring and cancellation
- `deps.py` - FastAPI dependency injection

**9. Main Application** (`apps/api/app/main.py`)
- FastAPI app with CORS, lifespan management, exception handlers
- OpenAPI documentation at `/docs` and `/redoc`

### Current Work In Progress

We were in **plan mode** designing the **frontend application**:
- User requested: React + Vite + Tailwind + shadcn/ui
- Scope: Full-featured dashboard with all backend features
- Status: Backend API exploration completed, frontend architecture design started but not finished

### Next Steps (Priority Order)

1. **Complete Frontend Architecture Design**
   - Finalize project structure (pages, components, API client)
   - Define state management approach (React Query / Zustand)
   - Create component hierarchy for all dashboard features

2. **Implement Frontend Application**
   - Set up React + Vite + Tailwind + shadcn/ui project in `apps/web/`
   - Create type-safe API client matching all backend endpoints
   - Build core pages: Datasets, Documents, Configs, Indexes, Queries, Evaluations, Jobs

3. **Integration Testing & Docker Setup**
   - Update `docker-compose.yml` to include frontend service
   - Test full workflow: upload → parse → index → query → evaluate
   - Verify job progress tracking and real-time updates