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