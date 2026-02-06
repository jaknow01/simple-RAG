# RAG Experimentation Platform

A comprehensive platform for building, configuring, evaluating, and comparing RAG (Retrieval-Augmented Generation) systems with support for multiple embedding providers, LLMs, and retrieval strategies.

## Quick Start

### Prerequisites
- Docker and Docker Compose
- 8GB+ RAM (16GB recommended)
- API key from OpenAI, Google, or Anthropic

### Run the System

```bash
# 1. Clone and navigate
git clone <repository-url>
cd simple-RAG

# 2. Configure API keys
cp .env.example .env
nano .env  # Add your API keys (OPENAI_API_KEY or GOOGLE_API_KEY)

# 3. Start all services
docker compose up -d

# 4. Access the application
open http://localhost:3000
```

**Services:**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8080
- API Docs: http://localhost:8080/docs

### Basic Workflow
1. Create a Dataset → Upload documents
2. Create a Configuration → Select models and parameters
3. Build an Index → Process your documents
4. Chat → Query your data
5. Evaluate → Measure performance

## Configuration

### Required Environment Variables
```bash
# In .env file
OPENAI_API_KEY=your-key-here
# OR
GOOGLE_API_KEY=your-key-here

# Optional: Use local Ollama models
OLLAMA_URL=http://localhost:11434
```

### Optional: Advanced Document Parsing (OCR)
For scanned PDFs and complex documents:
```bash
# In .env file
USE_PARSER_SERVICE=true

# Start with parser
docker compose --profile parser up -d
```

## Documentation

For detailed information, see:
- **[Full Documentation](docs/README.md)** - Complete system documentation
- **[Configuration Guide](docs/CONFIGURATION.md)** - All configuration options
- **[API Reference](docs/API_REFERENCE.md)** - REST API endpoints
- **[Troubleshooting](docs/TROUBLESHOOTING.md)** - Common issues and solutions

## Support

- Check service health: `docker compose ps`
- View logs: `docker compose logs [service-name]`
- Stop services: `docker compose down`

## Technology Stack
- **Frontend:** React + TypeScript + TanStack Query
- **Backend:** FastAPI + LlamaIndex + Python
- **Database:** PostgreSQL (metadata) + Qdrant (vectors)
- **Services:** Docker Compose
