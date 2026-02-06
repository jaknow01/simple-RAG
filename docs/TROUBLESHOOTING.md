# Troubleshooting Guide

Common issues and solutions for the RAG Experimentation Platform.

## Table of Contents

1. [Index Building Issues](#index-building-issues)
2. [Query Issues](#query-issues)
3. [Evaluation Issues](#evaluation-issues)
4. [Document Parsing Issues](#document-parsing-issues)
5. [Docker and Deployment Issues](#docker-and-deployment-issues)
6. [Performance Problems](#performance-problems)
7. [Reading Logs](#reading-logs)

---

## Index Building Issues

### Index Build Fails with "Embedding API Error"

**Symptoms:**
- Index status: `failed`
- Error: "OpenAI API error", "Rate limit exceeded", or "Invalid API key"

**Causes:**
1. Invalid or missing API key
2. Rate limiting
3. Network issues
4. Quota exhausted

**Solutions:**

**Check API Key:**
```bash
# Check .env file
cat .env | grep API_KEY

# Verify key is set in container
docker exec rag-backend env | grep API_KEY
```

**Test API Key:**
```bash
# OpenAI
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"

# Google
curl "https://generativelanguage.googleapis.com/v1/models?key=$GOOGLE_API_KEY"
```

**Fix Rate Limiting:**
```json
{
  "embedding": {
    "batch_size": 50  // Reduce from 100
  }
}
```

**Add Delays Between Batches:**
For heavy workloads, contact your provider about rate limits or upgrade your plan.

### Index Build Fails with "Out of Memory"

**Symptoms:**
- Container crashes during build
- Error: "Out of memory", "Killed"
- Docker logs show OOM

**Causes:**
- Large documents
- High batch_size
- Insufficient container memory
- Local embeddings using too much RAM

**Solutions:**

**Increase Container Memory:**
```yaml
# docker-compose.yml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 4G  # Increase from default
```

**Reduce Batch Size:**
```json
{
  "embedding": {
    "batch_size": 32  // Reduce from 100
  }
}
```

**Use API Embeddings Instead of Local:**
```bash
# Switch from HuggingFace to OpenAI
DEFAULT_EMBEDDING_PROVIDER=openai
```

**Process Documents in Smaller Batches:**
Upload and index fewer documents at a time.

### Index Build Stuck at "Building"

**Symptoms:**
- Index status remains "building" for hours
- Job progress not updating
- No error message

**Causes:**
- Job runner crashed
- Database connection lost
- Parser service unresponsive

**Solutions:**

**Check Job Status:**
```bash
# View recent jobs
curl http://localhost:8080/api/v1/jobs?limit=10

# Check specific job
curl http://localhost:8080/api/v1/jobs/{job_id}
```

**Check Logs:**
```bash
# Backend logs
docker logs rag-backend --tail 100 -f

# Look for errors or last progress message
```

**Restart Services:**
```bash
docker compose restart backend
```

**Clean Up Stuck Jobs:**
On startup, the system automatically marks stuck jobs as failed. If this doesn't happen:

```sql
-- Connect to database
docker exec -it rag-postgres psql -U raguser -d ragdb

-- View stuck jobs
SELECT id, job_type, status, created_at
FROM jobs
WHERE status IN ('running', 'pending')
ORDER BY created_at DESC;

-- Mark as failed (replace ID)
UPDATE jobs
SET status = 'failed',
    error_message = 'Manually failed due to timeout'
WHERE id = 'your-job-id';
```

### Sparse Vector Format Error

**Symptoms:**
- Error: "Sparse vector values must have the same length as indices"
- Build fails during hybrid indexing

**Causes:**
- Bug in sparse vector generation (fixed in recent versions)
- Qdrant collection schema mismatch

**Solutions:**

**Update to Latest Version:**
```bash
git pull origin main
docker compose build backend
docker compose up -d
```

**Delete and Rebuild Index:**
```bash
# Delete the failed index via API
curl -X DELETE http://localhost:8080/api/v1/indexes/{index_id}

# Create and build a new index
```

**Use Dense-Only as Workaround:**
```json
{
  "retrieval": {
    "mode": "dense"  // Skip sparse vectors
  }
}
```

---

## Query Issues

### No Results Returned

**Symptoms:**
- Query returns 0 chunks
- Answer is generic or says "no information found"

**Causes:**
1. Index is empty or not built
2. Embedding model mismatch
3. Query too specific
4. Vector store connection issues

**Solutions:**

**Check Index Status:**
```bash
curl http://localhost:8080/api/v1/indexes/{index_id}
# Verify: status = "ready", chunk_count > 0
```

**Verify Index Contents:**
```bash
curl http://localhost:8080/api/v1/indexes/{index_id}/stats
```

**Check Vector Store:**
```bash
# Test Qdrant connection
curl http://localhost:6333/collections

# Check collection exists
curl http://localhost:6333/collections/{collection_name}
```

**Try Broader Query:**
```bash
# Instead of: "What is the exact procedure for X?"
# Try: "procedure" or "X information"
```

**Test with Similarity Search:**
```bash
curl -X POST http://localhost:8080/api/v1/query/similarity \
  -H "Content-Type: application/json" \
  -d '{
    "index_id": "...",
    "query": "test query",
    "top_k": 10,
    "score_threshold": 0.0
  }'
```

**Check Embedding Model Consistency:**
The embedding model must match between indexing and querying. If you changed `DEFAULT_EMBEDDING_MODEL`, rebuild the index.

### Poor Quality Results

**Symptoms:**
- Retrieved chunks are irrelevant
- Wrong context provided to LLM
- Low similarity scores

**Causes:**
1. Inappropriate chunking strategy
2. Wrong retrieval mode
3. Poor embedding model
4. Need reranking

**Solutions:**

**Try Different Retrieval Modes:**
```json
// Try hybrid if using dense
{
  "retrieval": {
    "mode": "hybrid",
    "alpha": 0.6
  }
}

// Try adjusting alpha
{
  "alpha": 0.8  // More semantic
  "alpha": 0.3  // More keyword-based
}
```

**Enable Reranking:**
```json
{
  "retrieval": {
    "enable_rerank": true,
    "rerank_model": "BAAI/bge-reranker-base",
    "rerank_top_n": 5
  }
}
```

**Increase top_k:**
```json
{
  "top_k": 10  // Retrieve more candidates
}
```

**Try Better Embedding Model:**
```json
{
  "embedding": {
    "provider": "openai",
    "model_name": "text-embedding-3-large"
  }
}
```

**Adjust Chunking:**
```json
// Larger chunks for more context
{
  "chunking": {
    "chunk_size": 1500,
    "chunk_overlap": 200
  }
}

// Try semantic chunking
{
  "chunking": {
    "strategy": "semantic",
    "breakpoint_threshold": 0.8
  }
}
```

### Slow Queries

**Symptoms:**
- Queries take >5 seconds
- Timeout errors
- High latency

**Causes:**
1. Large top_k
2. Reranking enabled
3. Slow LLM
4. Network latency
5. Vector store performance

**Solutions:**

**Reduce top_k:**
```json
{
  "top_k": 3  // Instead of 10
}
```

**Disable Reranking:**
```json
{
  "enable_rerank": false
}
```

**Use Faster LLM:**
```json
{
  "llm": {
    "model_name": "gpt-4o-mini"  // Instead of gpt-4o
  }
}
```

**Check Network:**
```bash
# Test Qdrant latency
time curl http://localhost:6333/health

# Test from backend container
docker exec rag-backend curl http://qdrant:6333/health
```

**Enable gRPC for Qdrant:**
```bash
QDRANT_PREFER_GRPC=true  # In .env
```

**Check Qdrant Logs:**
```bash
docker logs rag-qdrant --tail 100
```

### LLM Returns Generic Answers

**Symptoms:**
- Answer doesn't use retrieved context
- Generic responses like "I don't have that information"
- Hallucinations

**Causes:**
1. Chunks not passed to LLM properly
2. LLM ignoring context
3. High temperature
4. Context too long or poorly formatted

**Solutions:**

**Verify Chunks Are Retrieved:**
```bash
# Use generate_answer=false to see chunks
curl -X POST http://localhost:8080/api/v1/query \
  -d '{
    "query": "...",
    "generate_answer": false
  }'
```

**Lower Temperature:**
```json
{
  "llm": {
    "temperature": 0.0  // Most deterministic
  }
}
```

**Reduce Chunk Count:**
Too many chunks can confuse the LLM.
```json
{
  "top_k": 3  // Focus on best matches
}
```

**Use Better LLM:**
```json
{
  "llm": {
    "model_name": "gpt-4o"  // Better instruction following
  }
}
```

**Check Prompt:**
The system prompt should instruct the LLM to use context. This is handled automatically, but verify logs show context is included.

---

## Evaluation Issues

### 0% Recall / All Metrics Zero

**Symptoms:**
- All evaluation metrics are 0.0
- Hit rate is 0%
- Recall is 0%

**Causes:**
1. Source name mismatch
2. No expected_sources in questions
3. Index contains different documents
4. Metadata filename mismatch

**Solutions:**

**Check Expected Sources:**
```bash
# View evaluation set
curl http://localhost:8080/api/v1/evaluations/sets/{eval_set_id}

# Verify questions have expected_sources
```

**Check Document Filenames:**
```bash
# List documents in dataset
curl http://localhost:8080/api/v1/documents/dataset/{dataset_id}

# Compare with expected_sources
```

**Common Mismatch Patterns:**
```
Expected: "document.pdf"
Actual metadata: "path/to/document.pdf"  ❌

Expected: "document.pdf"
Actual metadata: "document"  ❌

Expected: "document.pdf"
Actual metadata: "document.pdf"  ✅
```

**Fix Evaluation Set:**
Update expected_sources to match exact filenames:
```json
{
  "questions": [
    {
      "question": "...",
      "expected_sources": ["exact_filename.pdf"]
    }
  ]
}
```

**Debug Retrieval:**
```bash
# Run a sample query
curl -X POST http://localhost:8080/api/v1/query \
  -d '{
    "index_id": "...",
    "query": "sample question from eval set",
    "generate_answer": false,
    "top_k": 10
  }'

# Check metadata.filename in returned chunks
```

### Some Questions Have 0% Recall

**Symptoms:**
- Mixed results: some questions work, others don't
- Inconsistent recall across questions

**Causes:**
1. Some documents not indexed
2. Poor chunking for certain content
3. Questions too specific
4. Source documents not in dataset

**Solutions:**

**Verify All Documents Indexed:**
```bash
# Check index chunk count
curl http://localhost:8080/api/v1/indexes/{index_id}/stats

# Compare with expected document count
```

**Test Individual Questions:**
```bash
# Query each problem question manually
curl -X POST http://localhost:8080/api/v1/query/similarity \
  -d '{
    "query": "problem question text",
    "top_k": 10
  }'
```

**Check Document Parsing:**
```bash
# Verify documents parsed successfully
curl http://localhost:8080/api/v1/documents/{document_id}
# Check: status = "ready", page_count > 0
```

**Adjust top_k in Evaluation:**
```json
{
  "k_values": [1, 3, 5, 10, 20]  // Include higher k values
}
```

### Evaluation Takes Too Long

**Symptoms:**
- Evaluation runs for hours
- Timeout errors
- Job never completes

**Causes:**
1. Large evaluation set
2. Slow retrieval or generation
3. Resource constraints

**Solutions:**

**Use Async Processing:**
```json
{
  "async_processing": true  // Don't wait for completion
}
```

**Reduce Evaluation Set Size:**
Test with a smaller subset first:
```json
{
  "questions": [
    // First 10 questions only
  ]
}
```

**Disable Generation:**
Evaluation metrics only need retrieval, not generation. Check if generation is being run unnecessarily.

**Monitor Progress:**
```bash
# Check job status
curl http://localhost:8080/api/v1/jobs/{job_id}

# Watch logs
docker logs rag-backend -f | grep -i evaluation
```

---

## Document Parsing Issues

### Parser Service Unavailable

**Symptoms:**
- Error: "Parser service unavailable at http://parser:8000"
- Document status stuck at "processing"
- Connection refused errors

**Causes:**
1. Parser service not started
2. Wrong USE_PARSER_SERVICE setting
3. Network issues
4. Parser crashed

**Solutions:**

**Check Service Status:**
```bash
docker compose ps

# Should show parser service running
```

**Start Parser Service:**
```bash
# With CPU
docker compose --profile parser up -d

# With GPU
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

**Check Parser Health:**
```bash
curl http://localhost:8000/health

# From backend container
docker exec rag-backend curl http://parser:8000/health
```

**Check Logs:**
```bash
docker logs rag-parser --tail 100
```

**Disable Parser Service:**
If not needed, use built-in readers:
```bash
# .env
USE_PARSER_SERVICE=false

# Restart backend
docker compose restart backend
```

### OCR Fails with GPU Out of Memory

**Symptoms:**
- Parser crashes during OCR
- Error: "CUDA out of memory"
- GPU memory exhausted

**Causes:**
- High OCR_BATCH_SIZE
- Insufficient GPU memory
- Multiple models loaded

**Solutions:**

**Reduce Batch Size:**
```bash
# .env
OCR_BATCH_SIZE=2  # Default: 4
```

**Enable CPU Fallback:**
```bash
ENABLE_CPU_FALLBACK=true
CPU_FALLBACK_THRESHOLD=3
```

**Use Smaller GPU:**
```bash
# If you have multiple GPUs, use a specific one
DEVICE=cuda:1
```

**Switch to CPU:**
```bash
DEVICE=cpu
PARALLEL_DEVICES=0
```

**Check GPU Memory:**
```bash
# On host
nvidia-smi

# Free up memory
docker compose down
docker compose --profile parser up -d
```

### Parsing Very Slow (CPU Mode)

**Symptoms:**
- 1-2 minutes per page
- Documents take hours to parse
- High CPU usage

**Causes:**
- CPU mode with OCR is inherently slow
- Large/complex PDFs
- Limited CPU resources

**Solutions:**

**Use GPU:**
```bash
# docker-compose.gpu.yml
DEVICE=cuda:0
PARALLEL_DEVICES=1

docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

**Reduce Document Complexity:**
For simple text PDFs, use built-in readers:
```bash
USE_PARSER_SERVICE=false
```

**Parse in Batches:**
Use async processing and parse overnight:
```bash
# Parse all documents
for doc_id in $(curl http://localhost:8080/api/v1/documents/dataset/{dataset_id} | jq -r '.items[].id')
do
  curl -X POST http://localhost:8080/api/v1/documents/$doc_id/parse \
    -d '{"async_processing": true}'
done
```

**Increase CPU Resources:**
```yaml
# docker-compose.yml
services:
  parser:
    deploy:
      resources:
        limits:
          cpus: '4'  # Allocate more CPUs
```

### Parsed Content is Garbled

**Symptoms:**
- Text is scrambled or unreadable
- Tables are mangled
- Character encoding issues

**Causes:**
1. Scanned PDF requiring OCR
2. Complex PDF layout
3. Encoding issues
4. Parser version bug

**Solutions:**

**Enable Parser Service:**
```bash
USE_PARSER_SERVICE=true
docker compose --profile parser up -d
```

**Check Document Type:**
```bash
curl http://localhost:8080/api/v1/documents/{document_id}

# Check document_type and page_count
```

**Try Different Parser:**
If using parser service, try built-in (or vice versa):
```bash
USE_PARSER_SERVICE=false  # Switch mode
```

**Check Parsed Content:**
```bash
# View parsed content file
cat data/parsed/{document_id}_parsed.md
```

**Re-parse Document:**
```bash
# Delete and re-upload
curl -X DELETE http://localhost:8080/api/v1/documents/{document_id}

# Upload again
curl -X POST http://localhost:8080/api/v1/documents/upload/{dataset_id} \
  -F "file=@document.pdf"

# Parse with service
curl -X POST http://localhost:8080/api/v1/documents/{document_id}/parse
```

---

## Docker and Deployment Issues

### Services Won't Start

**Symptoms:**
- `docker compose up` fails
- Containers exit immediately
- Health checks failing

**Causes:**
1. Port conflicts
2. Missing environment variables
3. Volume permission issues
4. Resource limits

**Solutions:**

**Check Logs:**
```bash
docker compose logs

# Specific service
docker compose logs backend
docker compose logs postgres
```

**Check Port Conflicts:**
```bash
# Check if ports are in use
lsof -i :8080  # Backend
lsof -i :5432  # Postgres
lsof -i :6333  # Qdrant
lsof -i :8000  # Parser

# Change ports in .env if needed
```

**Verify Environment:**
```bash
# Check .env exists
ls -la .env

# Verify critical variables
cat .env | grep -E "(API_KEY|POSTGRES|QDRANT)"
```

**Reset Everything:**
```bash
# Stop all
docker compose down

# Remove volumes (WARNING: deletes data)
docker compose down -v

# Rebuild
docker compose build --no-cache

# Start fresh
docker compose up -d
```

**Check Resources:**
```bash
# Docker resources
docker info | grep -i memory

# Disk space
df -h
```

### Database Connection Errors

**Symptoms:**
- "Connection refused" to PostgreSQL
- "FATAL: password authentication failed"
- Backend won't start due to DB errors

**Causes:**
1. Postgres not ready
2. Wrong credentials
3. Network issues
4. Volume corruption

**Solutions:**

**Check Postgres Status:**
```bash
docker compose ps postgres

# Should be "healthy"
```

**Test Connection:**
```bash
# From host
docker exec -it rag-postgres psql -U raguser -d ragdb

# From backend
docker exec rag-backend pg_isready -h postgres -U raguser
```

**Verify Credentials:**
```bash
# Check .env
cat .env | grep POSTGRES_

# Check environment in containers
docker exec rag-postgres env | grep POSTGRES_
docker exec rag-backend env | grep POSTGRES_
```

**Reset Database:**
```bash
# Stop services
docker compose down

# Remove postgres volume
docker volume rm simple-rag_postgres_data

# Start again (migrations will run)
docker compose up -d
```

**Wait for Initialization:**
Postgres takes ~10-30 seconds to initialize. Backend will retry connections.

```bash
# Watch logs
docker logs rag-postgres -f
docker logs rag-backend -f
```

### Qdrant Connection Issues

**Symptoms:**
- "Failed to connect to Qdrant"
- Vector store errors during indexing
- Collection not found errors

**Causes:**
1. Qdrant not started
2. Wrong port configuration
3. Network issues

**Solutions:**

**Check Qdrant Status:**
```bash
docker compose ps qdrant

curl http://localhost:6333/health
```

**Test from Backend:**
```bash
docker exec rag-backend curl http://qdrant:6333/health
```

**Check Collections:**
```bash
curl http://localhost:6333/collections
```

**Reset Qdrant:**
```bash
docker compose down
docker volume rm simple-rag_qdrant_data
docker compose up -d qdrant
```

**Check Configuration:**
```bash
# In .env
QDRANT_HOST=localhost  # For external access
QDRANT_HOST=qdrant     # From backend container
```

### Permission Denied Errors

**Symptoms:**
- "Permission denied" when writing files
- Volume mount errors
- Can't create directories

**Causes:**
1. File ownership mismatch
2. Volume mount permissions
3. SELinux restrictions

**Solutions:**

**Fix Permissions:**
```bash
# From host
sudo chown -R $USER:$USER data/
chmod -R 755 data/

# Make writable
chmod -R 777 data/uploads/
chmod -R 777 data/parsed/
```

**Check Volume Mounts:**
```bash
# Inspect backend container
docker inspect rag-backend | grep -A 10 Mounts
```

**SELinux (if applicable):**
```bash
# Check if SELinux is enabled
getenforce

# Add z flag to volumes in docker-compose.yml
volumes:
  - ./data:/app/data:z
```

---

## Performance Problems

### High Memory Usage

**Symptoms:**
- Containers using >4GB RAM
- System slowdown
- OOM kills

**Causes:**
1. Large batch sizes
2. Memory leaks
3. Too many concurrent operations
4. Local embeddings loaded

**Solutions:**

**Set Memory Limits:**
```yaml
# docker-compose.yml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 1G
```

**Reduce Batch Sizes:**
```json
{
  "embedding": {
    "batch_size": 32  // Reduce from 100
  }
}
```

**Use API Embeddings:**
```bash
# Instead of local HuggingFace
DEFAULT_EMBEDDING_PROVIDER=openai
```

**Restart Services Periodically:**
```bash
# During heavy workloads
docker compose restart backend
```

**Monitor Usage:**
```bash
# Real-time monitoring
docker stats

# Specific service
docker stats rag-backend
```

### High CPU Usage

**Symptoms:**
- 100% CPU usage
- System unresponsive
- Slow operations

**Causes:**
1. CPU-based embeddings
2. CPU-based parsing with OCR
3. Concurrent operations
4. Inefficient queries

**Solutions:**

**Limit Concurrent Operations:**
Process documents/indexes one at a time.

**Use GPU for Parser:**
```bash
DEVICE=cuda:0
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d
```

**Use API Embeddings:**
```bash
DEFAULT_EMBEDDING_PROVIDER=openai  # Offload to API
```

**Set CPU Limits:**
```yaml
services:
  parser:
    deploy:
      resources:
        limits:
          cpus: '2'
```

### Slow Index Builds

**Symptoms:**
- Index takes hours to build
- Progress very slow
- High resource usage

**Causes:**
1. Large documents
2. Small batch sizes
3. Slow embeddings
4. Network latency to API

**Solutions:**

**Increase Batch Size:**
```json
{
  "embedding": {
    "batch_size": 200  // For API providers
  }
}
```

**Use Faster Embedding Model:**
```bash
# OpenAI small instead of large
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small
```

**Parse Documents First:**
Ensure all documents are parsed before building index:
```bash
# Check document status
curl http://localhost:8080/api/v1/documents/dataset/{dataset_id}

# All should be "ready", not "pending"
```

**Use Async Processing:**
```json
{
  "async_processing": true
}
```

**Monitor Progress:**
```bash
# Check job progress
curl http://localhost:8080/api/v1/jobs/{job_id}

# Watch logs
docker logs rag-backend -f | grep -i progress
```

---

## Reading Logs

### Backend Logs

```bash
# View recent logs
docker logs rag-backend --tail 100

# Follow logs
docker logs rag-backend -f

# Search for errors
docker logs rag-backend 2>&1 | grep -i error

# Search for specific operation
docker logs rag-backend 2>&1 | grep -i "index build"
```

**Key Log Patterns:**

```
# Successful startup
INFO - Starting RAG Experimentation Platform v0.1.0
INFO - Database migrations completed successfully
INFO - Parser service healthy at http://parser:8000

# Index build
INFO - Building index for dataset ...
INFO - Processed document 5 of 10
INFO - Index built: 1234 chunks, 1536 dimensions

# Errors
ERROR - Failed to embed chunk: OpenAI API error
ERROR - Parser service unavailable
WARNING - Found 3 stuck jobs, marking as failed
```

### Parser Logs

```bash
# View parser logs
docker logs rag-parser --tail 100 -f

# Check for GPU issues
docker logs rag-parser 2>&1 | grep -i cuda

# Check for OOM
docker logs rag-parser 2>&1 | grep -i "out of memory"
```

**Key Patterns:**

```
# Successful startup
INFO - Parser service starting on cuda:0
INFO - Models loaded: OCR, table recognition, layout

# Processing
INFO - Parsing document: example.pdf
INFO - Processing page 5 of 10
INFO - OCR completed in 4.2s

# Errors
ERROR - CUDA out of memory
WARNING - Falling back to CPU for batch 3
ERROR - Failed to parse page 7: ...
```

### Postgres Logs

```bash
docker logs rag-postgres --tail 100

# Watch for errors
docker logs rag-postgres 2>&1 | grep -i error
```

### Qdrant Logs

```bash
docker logs rag-qdrant --tail 100

# Check for collection operations
docker logs rag-qdrant 2>&1 | grep -i collection
```

### Accessing Database Directly

```bash
# Connect to PostgreSQL
docker exec -it rag-postgres psql -U raguser -d ragdb

# Useful queries
\dt  -- List tables

SELECT * FROM datasets;
SELECT * FROM documents WHERE status = 'failed';
SELECT * FROM indexes ORDER BY created_at DESC;
SELECT * FROM jobs WHERE status = 'running';

-- Check stuck jobs
SELECT id, job_type, status, created_at, started_at
FROM jobs
WHERE status IN ('running', 'pending')
ORDER BY created_at;
```

### Debugging API Responses

```bash
# Use verbose curl
curl -v http://localhost:8080/api/v1/health

# Save response to file
curl http://localhost:8080/api/v1/datasets > response.json

# Pretty print
curl http://localhost:8080/api/v1/datasets | jq .

# Check specific status code
curl -w "%{http_code}" http://localhost:8080/api/v1/health
```

---

## Getting Help

If issues persist:

1. **Check Documentation:**
   - API_REFERENCE.md
   - CONFIGURATION.md
   - DEPLOYMENT.md

2. **Collect Diagnostic Info:**
```bash
# System info
docker version
docker compose version
df -h
free -h

# Service status
docker compose ps

# Recent logs
docker compose logs --tail 100 > logs.txt

# Configuration
cat .env > config.txt  # Redact API keys!
```

3. **Common Quick Fixes:**
```bash
# Full reset (WARNING: loses data)
docker compose down -v
docker compose build --no-cache
docker compose up -d

# Soft reset
docker compose restart

# View everything
docker compose logs -f
```

4. **File an Issue:**
Include:
- Exact error message
- Steps to reproduce
- Logs (redact API keys)
- Configuration (redact sensitive data)
- Environment (OS, Docker version)
