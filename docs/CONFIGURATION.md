# Configuration Guide

Complete guide to configuring the RAG Experimentation Platform.

## Table of Contents

1. [Environment Variables](#environment-variables)
2. [Chunking Strategies](#chunking-strategies)
3. [Embedding Models](#embedding-models)
4. [Retrieval Modes](#retrieval-modes)
5. [LLM Providers](#llm-providers)
6. [Parser Configuration](#parser-configuration)
7. [Performance Tuning](#performance-tuning)

---

## Environment Variables

Configuration is managed through environment variables in `.env` file.

### Application Settings

```bash
# Application
APP_NAME="RAG Experimentation Platform"
DEBUG=false
ENVIRONMENT=development  # development, staging, production
```

### Database Configuration

```bash
# PostgreSQL Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=raguser
POSTGRES_PASSWORD=ragpassword
POSTGRES_DB=ragdb
```

### Vector Store Configuration

```bash
# Qdrant Vector Store
QDRANT_HOST=localhost
QDRANT_HTTP_PORT=6333
QDRANT_GRPC_PORT=6334
QDRANT_API_KEY=  # Optional, for cloud deployments
```

### Parser Configuration

```bash
# Document Parser
USE_PARSER_SERVICE=false  # false: built-in readers, true: DeepDoc service
PARSER_HOST=parser
PARSER_PORT=8000
PARSER_SERVICE_TIMEOUT=1800  # 30 minutes for OCR-heavy docs

# Parser Device (when USE_PARSER_SERVICE=true)
DEVICE=cpu  # cpu, cuda:0, cuda:1
PARALLEL_DEVICES=0  # Number of GPUs (0 for CPU)
HF_ENDPOINT=https://huggingface.co
```

### API Keys

```bash
# LLM Provider API Keys
OPENAI_API_KEY=your-openai-api-key
GOOGLE_API_KEY=your-google-api-key
ANTHROPIC_API_KEY=your-anthropic-api-key
COHERE_API_KEY=your-cohere-api-key
HF_TOKEN=your-huggingface-token  # Optional, for private models
```

### Default Providers

```bash
# Embedding Provider
DEFAULT_EMBEDDING_PROVIDER=openai  # openai, google, huggingface, local
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small

# LLM Provider
DEFAULT_LLM_PROVIDER=openai  # openai, google, anthropic, local
DEFAULT_LLM_MODEL=gpt-4o-mini
```

### RAG Defaults

```bash
# Default RAG Parameters
DEFAULT_CHUNK_SIZE=1000
DEFAULT_CHUNK_OVERLAP=100
DEFAULT_TOP_K=5
```

### Storage Configuration

```bash
# Storage Paths
DATA_DIR=data
UPLOADS_DIR=data/uploads
```

---

## Chunking Strategies

Chunking determines how documents are split into retrievable pieces.

### Token-based Chunking (Default)

**Best for:** Most use cases, consistent chunk sizes

**Configuration:**
```json
{
  "strategy": "token",
  "chunk_size": 1000,
  "chunk_overlap": 100
}
```

**Parameters:**
- `chunk_size` (100-8000) - Number of tokens per chunk
- `chunk_overlap` (0-1000) - Overlap between chunks to preserve context

**Recommended Settings:**

| Use Case | chunk_size | chunk_overlap | Rationale |
|----------|------------|---------------|-----------|
| Technical docs | 1000 | 100 | Balance detail and context |
| Short Q&A | 500 | 50 | Precise answers |
| Long-form articles | 1500 | 200 | Preserve narrative flow |
| Code documentation | 800 | 100 | Keep functions together |

**Trade-offs:**
- Larger chunks: More context, fewer results to rank
- Smaller chunks: More precise, risk losing context
- More overlap: Better context preservation, more redundancy

### Sentence-based Chunking

**Best for:** Preserving semantic boundaries

**Configuration:**
```json
{
  "strategy": "sentence",
  "chunk_size": 1000,
  "chunk_overlap": 100,
  "sentences_per_chunk": 5
}
```

**Parameters:**
- `sentences_per_chunk` (1-50) - Target sentences per chunk
- Still uses `chunk_size` as max token limit

**When to Use:**
- Content where sentence boundaries are important
- Legal documents, scientific papers
- When you want natural breaking points

### Semantic Chunking

**Best for:** Topically coherent chunks

**Configuration:**
```json
{
  "strategy": "semantic",
  "chunk_size": 1000,
  "chunk_overlap": 100,
  "breakpoint_threshold": 0.8
}
```

**Parameters:**
- `breakpoint_threshold` (0.0-1.0) - Similarity threshold for splitting
  - Higher values: Larger, more coherent chunks
  - Lower values: Smaller, more granular chunks

**When to Use:**
- Long documents with distinct topics
- Research papers with multiple sections
- Manuals with different procedures

**Trade-offs:**
- Slower to compute (requires embeddings)
- Variable chunk sizes
- Better semantic coherence

### Fixed Character Chunking

**Best for:** Simple use cases, testing

**Configuration:**
```json
{
  "strategy": "fixed",
  "chunk_size": 1000,
  "chunk_overlap": 100
}
```

**Note:** Uses characters instead of tokens. Less accurate but faster.

---

## Embedding Models

Embeddings convert text into vector representations for similarity search.

### OpenAI Embeddings (Default)

**Best for:** Production, proven quality

**Configuration:**
```json
{
  "provider": "openai",
  "model_name": "text-embedding-3-small",
  "batch_size": 100
}
```

**Available Models:**

| Model | Dimensions | Cost | Best For |
|-------|------------|------|----------|
| text-embedding-3-small | 1536 | $0.02/1M tokens | General use, cost-effective |
| text-embedding-3-large | 3072 | $0.13/1M tokens | Maximum quality |
| text-embedding-ada-002 | 1536 | $0.10/1M tokens | Legacy, still good |

**Recommendations:**
- Start with `text-embedding-3-small` for development
- Use `text-embedding-3-large` if recall is critical
- `ada-002` for compatibility with existing indexes

**Environment:**
```bash
DEFAULT_EMBEDDING_PROVIDER=openai
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_API_KEY=sk-...
```

### Google Gemini Embeddings

**Best for:** Cost-conscious deployments, development

**Configuration:**
```json
{
  "provider": "google",
  "model_name": "models/text-embedding-004",
  "batch_size": 100
}
```

**Advantages:**
- Free tier: 1M tokens/month
- 20% cheaper than OpenAI
- Comparable quality to OpenAI small model

**Available Models:**
- `models/text-embedding-004` - Latest, 768 dimensions
- `models/embedding-001` - Legacy

**Environment:**
```bash
DEFAULT_EMBEDDING_PROVIDER=google
DEFAULT_EMBEDDING_MODEL=models/text-embedding-004
GOOGLE_API_KEY=...
```

### HuggingFace Embeddings

**Best for:** Privacy, no API costs, local deployment

**Configuration:**
```json
{
  "provider": "huggingface",
  "model_name": "BAAI/bge-base-en-v1.5",
  "batch_size": 32
}
```

**Popular Models:**

| Model | Dimensions | Size | Performance |
|-------|------------|------|-------------|
| BAAI/bge-base-en-v1.5 | 768 | 438MB | Best balance |
| BAAI/bge-large-en-v1.5 | 1024 | 1.34GB | Highest quality |
| BAAI/bge-small-en-v1.5 | 384 | 134MB | Fastest, limited quality |
| sentence-transformers/all-MiniLM-L6-v2 | 384 | 90MB | Very fast |

**Recommendations:**
- Development: `all-MiniLM-L6-v2` (fast downloads, decent quality)
- Production: `bge-base-en-v1.5` (best balance)
- High quality: `bge-large-en-v1.5` (if you have RAM/VRAM)

**Environment:**
```bash
DEFAULT_EMBEDDING_PROVIDER=huggingface
DEFAULT_EMBEDDING_MODEL=BAAI/bge-base-en-v1.5
HF_TOKEN=hf_...  # Optional, for private models
```

**Trade-offs:**
- No API costs
- Slower first run (downloads model)
- Requires local compute resources
- Privacy: data never leaves your infrastructure

### Batch Size Tuning

```json
{
  "batch_size": 100
}
```

**Recommendations:**
- API providers (OpenAI, Google): 100-200
- Local HuggingFace: 16-32 (GPU) or 8-16 (CPU)
- Larger batches: Faster processing, more memory
- Smaller batches: More stable, less memory

---

## Retrieval Modes

Retrieval determines how chunks are found for a query.

### Hybrid Retrieval (Recommended)

**Best for:** Most use cases, balanced precision and recall

**Configuration:**
```json
{
  "mode": "hybrid",
  "top_k": 5,
  "alpha": 0.5,
  "enable_rerank": false
}
```

**How it Works:**
1. Dense search: Vector similarity (semantic matching)
2. Sparse search: BM25 keyword matching
3. Fusion: Combines results using Reciprocal Rank Fusion (RRF)

**Parameters:**
- `alpha` (0.0-1.0) - Balance between dense and sparse
  - `1.0` - Pure dense (semantic only)
  - `0.5` - Balanced (default)
  - `0.0` - Pure sparse (keyword only)

**Alpha Tuning:**

| alpha | Use Case | Example |
|-------|----------|---------|
| 0.8-1.0 | Semantic queries | "What is the purpose of RAG?" |
| 0.5-0.7 | Balanced | "RAG benefits and use cases" |
| 0.0-0.3 | Keyword search | "RAG definition terminology" |

**When to Use:**
- Default choice for most applications
- When queries mix semantic and keyword patterns
- Technical documentation with jargon
- When you want robust retrieval

### Dense Retrieval Only

**Best for:** Purely semantic queries

**Configuration:**
```json
{
  "mode": "dense",
  "top_k": 5
}
```

**When to Use:**
- Natural language questions
- Conceptual queries
- When exact keyword matching isn't important
- Multilingual content (embeddings are language-agnostic)

**Limitations:**
- Misses exact matches if semantically dissimilar
- Struggles with rare terms, acronyms
- No keyword-based fallback

### Sparse Retrieval Only (BM25)

**Best for:** Keyword and exact match queries

**Configuration:**
```json
{
  "mode": "sparse",
  "top_k": 5
}
```

**When to Use:**
- Keyword search requirements
- Legal/compliance (exact term matching)
- Code search (function names, variables)
- When semantic understanding isn't needed

**Limitations:**
- No semantic understanding
- Misses synonyms and paraphrases
- Sensitive to query phrasing

### Top-K Configuration

```json
{
  "top_k": 5
}
```

**Recommendations:**

| Use Case | top_k | Rationale |
|----------|-------|-----------|
| Chat/Q&A | 3-5 | Focused, concise answers |
| Research | 10-20 | Comprehensive coverage |
| Evaluation | 1,3,5,10 | Multiple k values for metrics |
| Production | 5 | Good balance |

**Trade-offs:**
- Higher top_k: More comprehensive, slower, more LLM tokens
- Lower top_k: Faster, more focused, risk missing context

### Reranking

**Configuration:**
```json
{
  "enable_rerank": true,
  "rerank_model": "BAAI/bge-reranker-base",
  "rerank_top_n": 3
}
```

**How it Works:**
1. Initial retrieval: Get top_k chunks (e.g., 10)
2. Reranking: Use specialized model to rerank
3. Final selection: Return top rerank_top_n (e.g., 3)

**When to Use:**
- When recall is critical
- Complex queries requiring deep understanding
- When you can afford extra latency

**Recommendations:**
- Set `top_k` higher (10-20) for initial retrieval
- Set `rerank_top_n` lower (3-5) for final selection
- Use for production if quality > speed

**Trade-offs:**
- Better quality (typically +5-10% recall)
- Slower (adds 100-300ms per query)
- More compute resources

---

## LLM Providers

LLMs generate answers from retrieved chunks.

### OpenAI (Default)

**Configuration:**
```json
{
  "provider": "openai",
  "model_name": "gpt-4o-mini",
  "temperature": 0.1,
  "max_tokens": 1024
}
```

**Available Models:**

| Model | Context | Cost (Input/Output) | Best For |
|-------|---------|---------------------|----------|
| gpt-4o-mini | 128k | $0.150/$0.600 per 1M tokens | Development, fast iteration |
| gpt-4o | 128k | $2.50/$10.00 per 1M tokens | Production, highest quality |
| gpt-4-turbo | 128k | $10.00/$30.00 per 1M tokens | Maximum quality |
| gpt-3.5-turbo | 16k | $0.50/$1.50 per 1M tokens | Legacy, cost-sensitive |

**Recommendations:**
- Development: `gpt-4o-mini`
- Production: `gpt-4o` (best quality/cost balance)
- Maximum quality: `gpt-4-turbo`

### Google Gemini

**Configuration:**
```json
{
  "provider": "google",
  "model_name": "gemini-1.5-flash",
  "temperature": 0.1,
  "max_tokens": 1024
}
```

**Available Models:**

| Model | Context | Cost | Best For |
|-------|---------|------|----------|
| gemini-1.5-flash | 1M | $0.075/$0.30 per 1M tokens | Fast, cost-effective |
| gemini-1.5-pro | 2M | $1.25/$5.00 per 1M tokens | Long context, quality |
| gemini-2.0-flash-exp | 1M | Free (experimental) | Testing, development |

**Advantages:**
- Free tier available
- Very large context windows (1-2M tokens)
- Cheaper than OpenAI

### Anthropic Claude

**Configuration:**
```json
{
  "provider": "anthropic",
  "model_name": "claude-3-5-sonnet-20241022",
  "temperature": 0.1,
  "max_tokens": 1024
}
```

**Available Models:**

| Model | Context | Cost | Best For |
|-------|---------|------|----------|
| claude-3-5-sonnet | 200k | $3.00/$15.00 per 1M tokens | Best quality |
| claude-3-5-haiku | 200k | $0.80/$4.00 per 1M tokens | Fast, cost-effective |
| claude-3-opus | 200k | $15.00/$75.00 per 1M tokens | Maximum quality |

**Advantages:**
- Excellent at long-context understanding
- Strong citation and reasoning
- Good for complex queries

### Temperature Configuration

```json
{
  "temperature": 0.1
}
```

**Recommendations:**

| Use Case | Temperature | Behavior |
|----------|-------------|----------|
| Factual Q&A | 0.0-0.2 | Deterministic, consistent |
| Chat | 0.3-0.5 | Slight variation, natural |
| Creative tasks | 0.7-1.0 | More random, creative |

**For RAG:**
- Use low temperature (0.0-0.2)
- Ensures answers stick to retrieved context
- Minimizes hallucinations

### Max Tokens

```json
{
  "max_tokens": 1024
}
```

**Recommendations:**

| Use Case | max_tokens |
|----------|------------|
| Short Q&A | 256-512 |
| Detailed answers | 1024-2048 |
| Long-form content | 2048-4096 |
| Summaries | 512-1024 |

**Note:** Higher max_tokens = higher costs and latency

---

## Parser Configuration

The platform supports two document parsing modes.

### Built-in Readers (Default)

**Configuration:**
```bash
USE_PARSER_SERVICE=false
```

**Capabilities:**
- PDF: Basic text extraction (pypdf)
- DOCX: Full support
- HTML, Markdown: Full support
- CSV, JSON: Full support
- TXT: Full support

**Limitations:**
- No OCR for scanned PDFs
- No table structure preservation
- Basic PDF layout handling

**When to Use:**
- Clean, text-based PDFs
- Development and testing
- Simple document collections
- When deployment simplicity is important

**Deployment:**
```bash
docker compose up
```

### Parser Service with DeepDoc

**Configuration:**
```bash
USE_PARSER_SERVICE=true
PARSER_HOST=parser
PARSER_PORT=8000
PARSER_SERVICE_TIMEOUT=1800
```

**Capabilities:**
- Advanced OCR (Vision models)
- Table structure extraction
- Layout preservation
- Multi-column handling
- Chart/image detection
- GPU acceleration

**When to Use:**
- Scanned PDFs
- Complex layouts (tables, multi-column)
- High-accuracy requirements
- Production environments

**Deployment:**
```bash
# CPU-only (slower)
docker compose --profile parser up

# With GPU (4-7x faster)
# See docker-compose.gpu.yml
```

**GPU Configuration:**
```bash
DEVICE=cuda:0  # First GPU
PARALLEL_DEVICES=1  # Number of GPUs
```

**Performance:**
- CPU: ~30-60 seconds per page with OCR
- GPU: ~5-10 seconds per page with OCR
- Text-only PDFs: ~1-2 seconds per page (both)

**Resource Requirements:**

| Mode | RAM | VRAM | Disk |
|------|-----|------|------|
| CPU | 8GB | - | 2GB |
| GPU | 8GB | 6GB+ | 2GB |

---

## Performance Tuning

### Indexing Performance

**Batch Embedding Size:**
```json
{
  "embedding": {
    "batch_size": 100  // API providers
    "batch_size": 32   // Local models
  }
}
```

**Trade-offs:**
- Larger batches: Faster, more memory
- Smaller batches: Stable, less memory

**Recommendations:**
- OpenAI: 100-200
- HuggingFace GPU: 32-64
- HuggingFace CPU: 8-16

### Query Performance

**Top-K Tuning:**
- Lower top_k: Faster retrieval and generation
- Higher top_k: Better recall, slower

**Reranking:**
- Disable for speed (<100ms)
- Enable for quality (+100-300ms)

**Hybrid vs Dense:**
- Dense only: Fastest (~20-40ms)
- Hybrid: Balanced (~40-80ms)
- Hybrid + rerank: Highest quality (~150-400ms)

### Vector Store Optimization

**Qdrant Configuration:**
```yaml
# docker-compose.yml
qdrant:
  environment:
    QDRANT__SERVICE__GRPC_PORT: 6334
    # Use gRPC for better performance
```

**In code:**
```bash
QDRANT_PREFER_GRPC=true  # In .env
```

**Performance Tips:**
- gRPC is faster than HTTP for large retrievals
- Keep Qdrant close to API (same network)
- Consider SSD for vector storage

### Database Optimization

**Connection Pooling:**
PostgreSQL connection pool is automatically managed by SQLAlchemy.

**For heavy workloads:**
- Increase connection pool size in code
- Use read replicas for query-heavy workloads
- Regular VACUUM and ANALYZE

### Parser Performance

**For CPU Parser:**
```bash
# Reduce OCR batch size if OOM
OCR_BATCH_SIZE=2  # Default: 4
```

**For GPU Parser:**
```bash
# Enable CPU fallback for stability
ENABLE_CPU_FALLBACK=true
CPU_FALLBACK_THRESHOLD=3
```

**Tips:**
- Parse documents before building indexes
- Use async processing for large batches
- Monitor parser memory usage

### Cost Optimization

**Embedding Costs:**
1. Use smaller models (text-embedding-3-small)
2. Consider Google (cheaper) or HuggingFace (free)
3. Avoid re-indexing if possible

**LLM Costs:**
1. Use mini models for development
2. Reduce max_tokens where possible
3. Cache common queries
4. Use retrieval-only for testing

**Cost Comparison (1M tokens):**

| Operation | OpenAI | Google | HuggingFace |
|-----------|--------|--------|-------------|
| Embedding | $0.02 | $0.016 | $0 |
| Generation (mini) | $0.15/$0.60 | $0.075/$0.30 | $0 |

### Memory Optimization

**Indexing:**
- Process documents in batches
- Use async processing
- Monitor container memory

**Querying:**
- Limit top_k
- Disable reranking if not needed
- Use connection pooling

**Parser:**
- Reduce OCR_BATCH_SIZE for low-memory systems
- Enable CPU_FALLBACK
- Use built-in readers for simple PDFs

---

## Configuration Examples

### Fast Development Setup

```json
{
  "chunking": {
    "strategy": "token",
    "chunk_size": 500,
    "chunk_overlap": 50
  },
  "embedding": {
    "provider": "huggingface",
    "model_name": "sentence-transformers/all-MiniLM-L6-v2",
    "batch_size": 32
  },
  "retrieval": {
    "mode": "dense",
    "top_k": 3
  },
  "llm": {
    "provider": "openai",
    "model_name": "gpt-4o-mini",
    "temperature": 0.1,
    "max_tokens": 512
  }
}
```

### High-Quality Production

```json
{
  "chunking": {
    "strategy": "semantic",
    "chunk_size": 1000,
    "chunk_overlap": 100,
    "breakpoint_threshold": 0.8
  },
  "embedding": {
    "provider": "openai",
    "model_name": "text-embedding-3-large",
    "batch_size": 100
  },
  "retrieval": {
    "mode": "hybrid",
    "top_k": 10,
    "alpha": 0.6,
    "enable_rerank": true,
    "rerank_model": "BAAI/bge-reranker-base",
    "rerank_top_n": 5
  },
  "llm": {
    "provider": "openai",
    "model_name": "gpt-4o",
    "temperature": 0.1,
    "max_tokens": 2048
  }
}
```

### Cost-Optimized Setup

```json
{
  "chunking": {
    "strategy": "token",
    "chunk_size": 800,
    "chunk_overlap": 80
  },
  "embedding": {
    "provider": "google",
    "model_name": "models/text-embedding-004",
    "batch_size": 100
  },
  "retrieval": {
    "mode": "hybrid",
    "top_k": 5,
    "alpha": 0.5
  },
  "llm": {
    "provider": "google",
    "model_name": "gemini-1.5-flash",
    "temperature": 0.1,
    "max_tokens": 1024
  }
}
```

### Privacy-First (Local Only)

```json
{
  "chunking": {
    "strategy": "token",
    "chunk_size": 1000,
    "chunk_overlap": 100
  },
  "embedding": {
    "provider": "huggingface",
    "model_name": "BAAI/bge-base-en-v1.5",
    "batch_size": 16
  },
  "retrieval": {
    "mode": "hybrid",
    "top_k": 5,
    "alpha": 0.5
  },
  "llm": {
    "provider": "local",
    "model_name": "llama-3-8b",
    "temperature": 0.1,
    "max_tokens": 1024
  }
}
```

Note: Local LLM support requires additional setup (Ollama, vLLM, etc.)
