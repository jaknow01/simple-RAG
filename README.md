# RAG Experimentation Platform

## Overview
This project is a sophisticated environment for benchmarking and tuning RAG (Retrieval-Augmented Generation) systems. 

**Methodology:** This platform was engineered using Claude Code. It serves as a demonstration of high-level architectural design and **AI orchestration**. Rather than focusing on manual syntax, this project showcases my ability to:
* **Drive autonomous agents** to implement complex, multi-service architectures.
* **Make strategic technology choices** - trade-off analysis between various frameworks.
* **Manage system integration** at a macro level, ensuring seamless communication between containerized services.

---

## System Architecture & Design Decisions

The platform is built on a modular, microservices-oriented architecture to allow for independent scaling and swapping of RAG components.

### 1. Hybrid Intelligence Backend (LlamaIndex)
I selected **LlamaIndex** as the core engine due to its superior abstraction for complex RAG pipelines. 
* **Design Goal:** Provide granular control over the data lifecycle—from ingestion to synthesis.
* **Capability:** Allows users to toggle between different retrieval strategies (e.g., recursive retrieval, metadata filtering) to find the optimal configuration for specific datasets.

### 2. Advanced Document Intelligence (DeepDoc/RAGflow)
A critical architectural decision was integrating an OCR-based parser adapted from the **RAGflow (DeepDoc)** framework.
* **The Problem:** Standard PDF parsers often destroy the context of tables and complex layouts.
* **The Solution:** I directed the implementation of a vision-based segmentation layer. This ensures that the relationship between text and tabular data is preserved, significantly increasing the accuracy of the downstream RAG process.

### 3. Data & Communication Layer
* **API Framework:** **FastAPI** was chosen for its asynchronous performance and robust OpenAPI documentation, serving as the "glue" between the backend logic and the user interface.
* **Storage Strategy:**
    * **Postgres:** Handles structured metadata and system state.
    * **Qdrant:** A dedicated vector store selected for its high-performance similarity search and support for complex payload filtering.

---

## The "Architect-Agent" Workflow
Building this project involved a rigorous process of **AI Steering**:

1. **Schema Design:** Defining the interaction patterns between the OCR parser, the backend and the Vector Store.
2. **Context Engineering:** Providing Claude Code with the high-level constraints and specific framework documentation to ensure compatibility between LlamaIndex and DeepDoc.
3. **Iterative Refinement:** Managing the "Agentic Loop" to debug cross-container networking and dependency conflicts within the Docker ecosystem.

---

## Key Features
* **Multi-format Ingestion:** Support for SQL databases (structured) and PDFs (unstructured).
* **Granular RAG Tuning:** Interface for adjusting chunk sizes, overlap, and similarity thresholds.
* **Flexible Document Parsing:** Choose between lightweight built-in readers or advanced OCR-based parsing.
* **Fully Containerized:** All services (frontend, backend, database, vector store) run in Docker containers for easy deployment.

---

## Quick Start

### Prerequisites
- Docker and Docker Compose
- 8GB+ RAM (16GB recommended)
- API keys for embedding/LLM providers (OpenAI, Google, etc.)

### Launch the Platform

```bash
# Clone repository
git clone <repository-url>
cd simple-RAG

# Configure API keys
cp .env.example .env
nano .env  # Add your OPENAI_API_KEY or GOOGLE_API_KEY

# Start all services
docker compose up -d

# Wait for services to be healthy (~30 seconds)
docker compose ps

# Access the application
open http://localhost:3000
```

**That's it!** The platform is now running with:
- Frontend UI at http://localhost:3000
- Backend API at http://localhost:8080
- API Documentation at http://localhost:8080/docs

### Next Steps
1. Create a Dataset and upload documents
2. Create a Configuration (choose embedding model, chunking strategy, LLM)
3. Build an Index
4. Query your data in the Chat interface
5. Evaluate performance with custom test questions

For detailed documentation, see `docs/README.md`

---

## Document Parser Configuration

The platform supports two document parsing modes to balance ease of deployment with parsing quality.

### LlamaIndex Built-in Readers (Default)
Simple deployment with no external dependencies:
```bash
USE_PARSER_SERVICE=false
docker compose up
```

**Capabilities:**
- PDF: Basic text extraction (no OCR)
- DOCX, HTML, Markdown: Full support
- CSV, JSON: Full support

**Best for:** Clean PDFs, structured documents, development environments

### Parser Service with DeepDoc (Advanced)
High-quality parsing with OCR and table extraction:
```bash
USE_PARSER_SERVICE=true
docker compose --profile parser up
```

**Capabilities:**
- PDF: Advanced OCR, layout preservation, table extraction
- Vision-based segmentation for complex layouts
- GPU acceleration support (4-7x faster than CPU)

**Best for:** Scanned PDFs, documents with tables, production environments requiring high accuracy

**Note:** Requires parser service container. See `.env.example` for GPU configuration options.

---

## Embedding Provider Configuration

The platform supports multiple embedding providers, allowing you to choose based on cost, quality, and privacy requirements.

### OpenAI Embeddings (Default)
High-quality embeddings from OpenAI:
```bash
OPENAI_API_KEY=your-openai-api-key
DEFAULT_EMBEDDING_PROVIDER=openai
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small
```

**Models:** text-embedding-3-small, text-embedding-3-large, text-embedding-ada-002

**Best for:** Production environments, proven quality

### Google (Gemini) Embeddings
Cost-effective alternative with free tier:
```bash
GOOGLE_API_KEY=your-google-api-key
DEFAULT_EMBEDDING_PROVIDER=google
DEFAULT_EMBEDDING_MODEL=models/text-embedding-004
```

**Advantages:**
- Free tier: 1M tokens/month
- Lower cost: ~20% cheaper than OpenAI
- Comparable quality
- Great for development and testing

**Best for:** Cost-conscious deployments, OpenAI backup

### HuggingFace Embeddings
Free, self-hosted embeddings:
```bash
DEFAULT_EMBEDDING_PROVIDER=huggingface
DEFAULT_EMBEDDING_MODEL=BAAI/bge-base-en-v1.5
```

**Advantages:**
- Completely free (no API costs)
- Privacy (runs locally)
- No API key required

**Best for:** Development, privacy-sensitive applications, cost-free operation

**Note:** See `docs/EMBEDDING_PROVIDERS_GUIDE.md` for detailed comparison and migration guide.