# Simple RAG - System Documentation

## Overview

Simple RAG is a comprehensive RAG (Retrieval-Augmented Generation) experimentation platform that enables researchers and developers to build, configure, evaluate, and compare different RAG configurations.

## What is RAG?

RAG combines information retrieval with large language models to generate accurate, grounded responses based on a knowledge base. The system:

1. **Indexes documents** - Converts documents into searchable vector embeddings
2. **Retrieves relevant context** - Finds the most relevant chunks for a query
3. **Generates answers** - Uses an LLM to synthesize responses from retrieved context

## Key Features

### 🔧 Highly Configurable
- **Multiple embedding providers** - OpenAI, Google, HuggingFace, local models
- **Multiple LLM providers** - OpenAI, Google Gemini, Anthropic Claude
- **Flexible chunking** - Token-based, sentence-based, semantic, fixed-size
- **Three retrieval modes** - Dense (vector), sparse (BM25), hybrid (combined)
- **Reranking options** - Cohere, cross-encoder, LLM-based

### 📊 Comprehensive Evaluation
- **Built-in metrics** - Recall@k, Hit Rate@k, MRR, latency
- **Answer quality** - Semantic similarity to expected answers
- **Index comparison** - Side-by-side performance comparison
- **Detailed results** - Per-question breakdown with sources

### 🎯 Production-Ready Architecture
- **Async processing** - Background jobs for indexing and evaluation
- **Scalable design** - Separate services for parsing and vector storage
- **RESTful API** - Clean FastAPI backend with OpenAPI docs
- **Modern frontend** - React with TanStack Query for optimal UX

### 🔍 Advanced Document Processing
- **Multi-format support** - PDF, DOCX, TXT, CSV, JSON, HTML, Markdown
- **OCR capabilities** - Optional DeepDoc parser for scanned documents
- **Table extraction** - Preserve structured data from documents
- **Deduplication** - Content-based hash to avoid duplicate indexing

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend (React)                      │
│  Dashboard │ Chat │ Datasets │ Configs │ Indexes │ Evals    │
└────────────────────┬────────────────────────────────────────┘
                     │ REST API
┌────────────────────▼────────────────────────────────────────┐
│                   Backend (FastAPI)                          │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ API Routes  │─▶│  Services    │─▶│ Repositories │      │
│  └─────────────┘  └──────────────┘  └──────────────┘      │
└───────────┬────────────────┬────────────────┬──────────────┘
            │                │                │
    ┌───────▼──────┐  ┌─────▼─────┐  ┌──────▼──────┐
    │  PostgreSQL  │  │  Qdrant   │  │   Parser    │
    │  (Metadata)  │  │ (Vectors) │  │  (DeepDoc)  │
    └──────────────┘  └───────────┘  └─────────────┘
```

## Quick Start

### Prerequisites
- Docker and Docker Compose
- 8GB+ RAM (16GB recommended)
- (Optional) NVIDIA GPU for OCR acceleration

### Launch the System

```bash
# Clone repository
git clone <repository-url>
cd simple-RAG

# Start all services (frontend, backend, database, vector store)
docker compose up -d

# Wait for services to be healthy (~30 seconds)
docker compose ps

# Access the application
open http://localhost:3000
```

**Note:** The parser service (DeepDoc with OCR) is optional. To enable advanced document parsing with OCR and table extraction:

```bash
# Start with parser service (requires GPU for best performance)
docker compose --profile parser up -d

# Or set in .env file
echo "USE_PARSER_SERVICE=true" >> .env
docker compose --profile parser up -d
```

### Basic Workflow

1. **Create a Dataset**
   - Navigate to Datasets → New Dataset
   - Upload documents (PDF, DOCX, etc.)

2. **Create a Configuration**
   - Go to Configurations → New Configuration
   - Choose embedding model, chunking strategy, retrieval mode, LLM

3. **Build an Index**
   - Navigate to Indexes → New Index
   - Select dataset and configuration
   - Click "Build Index"

4. **Query Your Data**
   - Go to Chat page
   - Select your index
   - Ask questions!

5. **Evaluate Performance**
   - Create an Evaluation Set with test questions
   - Run evaluation against your index
   - View detailed metrics

## Documentation Structure

This documentation is organized into the following sections:

### Core Documentation
- **[ARCHITECTURE.md](./ARCHITECTURE.md)** - System architecture, components, and technology stack
- **[API_REFERENCE.md](./API_REFERENCE.md)** - Complete REST API endpoint reference
- **[DATA_FLOW.md](./DATA_FLOW.md)** - How data flows through the system
- **[CONFIGURATION.md](./CONFIGURATION.md)** - Configuration options and parameters

### Operational Guides
- **[DEPLOYMENT.md](./DEPLOYMENT.md)** - Docker setup, environment variables, and scaling
- **[TROUBLESHOOTING.md](./TROUBLESHOOTING.md)** - Common issues and solutions
- **[DEVELOPMENT.md](./DEVELOPMENT.md)** - Development setup and contribution guide

### Advanced Topics
- **[EVALUATION_GUIDE.md](./EVALUATION_GUIDE.md)** - Creating and running evaluations
- **[EMBEDDING_MODELS.md](./EMBEDDING_MODELS.md)** - Choosing and configuring embedding models
- **[RETRIEVAL_STRATEGIES.md](./RETRIEVAL_STRATEGIES.md)** - Understanding retrieval modes

## Technology Stack

### Backend
- **FastAPI** - Modern Python web framework
- **LlamaIndex** - RAG orchestration framework
- **SQLAlchemy** - Database ORM with async support
- **PostgreSQL** - Relational database for metadata
- **Qdrant** - Vector database for embeddings

### Frontend
- **React 18** - UI framework
- **TypeScript** - Type-safe development
- **TanStack Query** - Data fetching and caching
- **Tailwind CSS** - Utility-first styling
- **Radix UI** - Accessible components

### Services
- **DeepDoc** - Advanced document parsing with OCR
- **Docker Compose** - Service orchestration

## Core Concepts

### Dataset
A collection of documents that form your knowledge base. Documents can be PDFs, Word files, text files, CSVs, JSON, HTML, or Markdown.

### Configuration
A complete RAG configuration specifying:
- How to chunk documents (strategy and parameters)
- Which embedding model to use
- How to retrieve relevant chunks (dense/sparse/hybrid)
- Which LLM to use for answer generation

### Index
A built vector index combining a dataset and a configuration. Building an index:
1. Loads all documents from the dataset
2. Chunks them according to the configuration
3. Generates embeddings
4. Stores vectors in Qdrant

### Evaluation Set
A collection of test questions with expected sources. Used to measure:
- **Recall@k** - What percentage of relevant documents are retrieved?
- **Hit Rate** - Does at least one relevant document appear?
- **MRR** - How highly ranked is the first relevant document?
- **Answer Similarity** - How similar is the generated answer to the expected answer?

### Job
Background task for long-running operations:
- **Index Build** - Creating vector index
- **Document Parse** - Extracting text from documents
- **Evaluation Run** - Running evaluation metrics
- **Dataset Import** - Bulk document upload

## API Access

### Interactive Documentation
- **Swagger UI**: http://localhost:8080/docs
- **ReDoc**: http://localhost:8080/redoc

### Example API Calls

```bash
# Health check
curl http://localhost:8080/api/v1/health

# List datasets
curl http://localhost:8080/api/v1/datasets

# Query an index
curl -X POST http://localhost:8080/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "index_id": "your-index-id",
    "query": "What is the revenue growth?",
    "top_k": 5
  }'
```

## Performance Considerations

### Indexing Performance
- **Document size**: Larger documents take longer to parse and chunk
- **Embedding model**: Slower models (e.g., text-embedding-3-large) increase build time
- **Chunk count**: More chunks = more embeddings = longer build time
- **GPU acceleration**: DeepDoc parser benefits from NVIDIA GPU

### Query Performance
- **Top-k**: Retrieving more chunks takes longer
- **Reranking**: Adds latency but improves accuracy
- **LLM speed**: Generation time varies by model
- **Index size**: Larger indexes have slightly higher retrieval latency

### Optimization Tips
1. **Use smaller embedding models** for faster indexing (e.g., text-embedding-3-small)
2. **Limit top_k** to 5-10 for most queries
3. **Use faster LLMs** for development (e.g., gpt-4o-mini, gemini-2.0-flash)
4. **Enable hybrid retrieval** for better accuracy with minimal latency increase
5. **Cache parsed content** to avoid re-parsing on index rebuilds

## Common Use Cases

### Document Q&A System
Build a system that answers questions about your documents:
1. Upload company documents, manuals, or research papers
2. Create an index with appropriate chunking
3. Use the Chat interface for interactive Q&A
4. Evaluate with test questions to measure accuracy

### RAG Configuration Comparison
Find the best configuration for your use case:
1. Create multiple configurations with different settings
2. Build indexes for each configuration
3. Create an evaluation set with ground truth questions
4. Compare evaluation results to choose the best setup

### Research and Experimentation
Explore different RAG approaches:
1. Test different embedding models (OpenAI vs Google vs local)
2. Compare retrieval modes (dense vs sparse vs hybrid)
3. Evaluate chunking strategies (token vs sentence vs semantic)
4. Measure impact of reranking on accuracy

## Support and Resources

### Getting Help
- Check the [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) guide
- Review the API documentation at `/docs` endpoint
- Examine backend logs: `docker compose logs backend`
- Check job status in the Jobs page

### Contributing
See [DEVELOPMENT.md](./DEVELOPMENT.md) for:
- Development environment setup
- Code organization
- Testing guidelines
- Pull request process

## License

[Your license information]

## Next Steps

1. Read [ARCHITECTURE.md](./ARCHITECTURE.md) to understand the system design
2. Review [CONFIGURATION.md](./CONFIGURATION.md) to learn about all options
3. Follow [EVALUATION_GUIDE.md](./EVALUATION_GUIDE.md) to measure performance
4. Check [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) if you encounter issues
