# Deployment Guide

Complete guide to deploying the RAG Experimentation Platform.

## Table of Contents

1. [Quick Start (Docker Compose)](#quick-start-docker-compose)
2. [Environment Configuration](#environment-configuration)
3. [Service Configuration](#service-configuration)
4. [Resource Requirements](#resource-requirements)
5. [Scaling Strategies](#scaling-strategies)
6. [Security Considerations](#security-considerations)
7. [Monitoring and Health Checks](#monitoring-and-health-checks)
8. [Backup and Recovery](#backup-and-recovery)

---

## Quick Start (Docker Compose)

### Minimal Setup (Built-in Readers)

**Best for:** Development, testing, simple PDFs

```bash
# 1. Clone repository
git clone https://github.com/yourusername/simple-RAG.git
cd simple-RAG

# 2. Copy environment file
cp .env.example .env

# 3. Configure API keys
nano .env
# Set: OPENAI_API_KEY=sk-...

# 4. Start services
docker compose up -d

# 5. Check health
curl http://localhost:8080/api/v1/health

# 6. Access the application
open http://localhost:3000
```

**Services started:**
- Frontend Web App (port 3000)
- Backend API (port 8080)
- PostgreSQL (port 5432)
- Qdrant (ports 6333, 6334)

### Full Setup (With Parser Service)

**Best for:** Production, OCR, complex PDFs

```bash
# 1-3. Same as above

# 4. Configure parser
# In .env:
USE_PARSER_SERVICE=true
DEVICE=cpu  # or cuda:0 if you have GPU

# 5. Start all services including parser
docker compose --profile parser up -d

# 6. Check health
curl http://localhost:8080/api/v1/health
curl http://localhost:8000/health  # Parser
```

### GPU Setup (For Parser)

**Requirements:**
- NVIDIA GPU with 6GB+ VRAM
- NVIDIA Docker runtime installed

```bash
# 1. Install NVIDIA Container Toolkit
# See: https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html

# 2. Configure environment
# In .env:
USE_PARSER_SERVICE=true
DEVICE=cuda:0
PARALLEL_DEVICES=1

# 3. Start with GPU support
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d

# 4. Verify GPU usage
docker exec rag-parser nvidia-smi
```

---

## Environment Configuration

### Required Variables

```bash
# Application
APP_NAME="RAG Experimentation Platform"
ENVIRONMENT=production  # development, staging, production
DEBUG=false  # NEVER true in production

# Database (CHANGE DEFAULTS!)
POSTGRES_USER=raguser
POSTGRES_PASSWORD=CHANGE_ME_STRONG_PASSWORD
POSTGRES_DB=ragdb
POSTGRES_HOST=postgres  # Docker service name
POSTGRES_PORT=5432

# Vector Store
QDRANT_HOST=qdrant  # Docker service name
QDRANT_HTTP_PORT=6333
QDRANT_GRPC_PORT=6334

# LLM API Keys (at least one required)
OPENAI_API_KEY=sk-...
# OR
GOOGLE_API_KEY=...
# OR
ANTHROPIC_API_KEY=...

# Embedding Provider
DEFAULT_EMBEDDING_PROVIDER=openai
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small

# LLM Provider
DEFAULT_LLM_PROVIDER=openai
DEFAULT_LLM_MODEL=gpt-4o-mini
```

### Optional Variables

```bash
# Parser Service
USE_PARSER_SERVICE=false  # Enable for OCR
PARSER_HOST=parser
PARSER_PORT=8000
PARSER_SERVICE_TIMEOUT=1800
DEVICE=cpu  # or cuda:0
PARALLEL_DEVICES=0

# RAG Defaults
DEFAULT_CHUNK_SIZE=1000
DEFAULT_CHUNK_OVERLAP=100
DEFAULT_TOP_K=5

# Storage
DATA_DIR=data
UPLOADS_DIR=data/uploads
```

### Generating Secure Passwords

```bash
# PostgreSQL password
openssl rand -base64 32

# API keys
# Generate through provider dashboards:
# - OpenAI: https://platform.openai.com/api-keys
# - Google: https://makersuite.google.com/app/apikey
# - Anthropic: https://console.anthropic.com/
```

---

## Service Configuration

### Frontend (React + Vite)

**Configuration in docker-compose.yml:**

```yaml
services:
  web:
    build:
      context: ./apps/web
      dockerfile: Dockerfile
    container_name: rag-web
    restart: unless-stopped
    ports:
      - "${WEB_PORT:-3000}:3000"
    depends_on:
      backend:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "wget", "--no-verbose", "--tries=1", "--spider", "http://localhost:3000/"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 10s
```

**Features:**
- Multi-stage Docker build for optimal image size
- Nginx serving production-optimized static files
- API requests automatically proxied to backend service
- Gzip compression enabled for all assets
- Cache headers configured for optimal performance

**Customizations:**

**Change Port:**
```yaml
ports:
  - "80:3000"  # Expose on host port 80
```

Or using environment variable:
```bash
# In .env file
WEB_PORT=80
```

**Nginx Configuration:**
The web service uses nginx to serve the React app and proxy API requests. The configuration is in `apps/web/nginx.conf` and includes:
- API proxy to backend service
- Static asset caching (1 year)
- Gzip compression
- Security headers
- SPA routing support (all routes serve index.html)

### Backend (FastAPI)

**Configuration in docker-compose.yml:**

```yaml
services:
  backend:
    build:
      context: .
      dockerfile: apps/api/Dockerfile
    container_name: rag-backend
    restart: unless-stopped
    ports:
      - "8080:8080"
    volumes:
      - ./data:/app/data
    environment:
      # See .env file
    depends_on:
      postgres:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/api/v1/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 60s
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 1G
```

**Customizations:**

**Change Port:**
```yaml
ports:
  - "8000:8080"  # Expose on host port 8000
```

**Mount Additional Volumes:**
```yaml
volumes:
  - ./data:/app/data
  - ./custom_config.py:/app/custom_config.py:ro
```

**Set Resource Limits:**
```yaml
deploy:
  resources:
    limits:
      cpus: '2'
      memory: 4G
```

### PostgreSQL

**Configuration:**

```yaml
postgres:
  image: postgres:16-alpine
  container_name: rag-postgres
  restart: unless-stopped
  environment:
    POSTGRES_USER: ${POSTGRES_USER}
    POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    POSTGRES_DB: ${POSTGRES_DB}
  ports:
    - "5432:5432"
  volumes:
    - postgres_data:/var/lib/postgresql/data
  healthcheck:
    test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"]
    interval: 10s
    timeout: 5s
    retries: 5
```

**Production Tuning:**

```yaml
environment:
  # Performance tuning
  POSTGRES_SHARED_BUFFERS: 256MB
  POSTGRES_EFFECTIVE_CACHE_SIZE: 1GB
  POSTGRES_WORK_MEM: 16MB
  POSTGRES_MAINTENANCE_WORK_MEM: 128MB
  POSTGRES_MAX_CONNECTIONS: 100
```

**External Database:**

To use managed PostgreSQL (AWS RDS, Google Cloud SQL):

```bash
# In .env
POSTGRES_HOST=your-rds-endpoint.amazonaws.com
POSTGRES_PORT=5432
POSTGRES_USER=raguser
POSTGRES_PASSWORD=...
POSTGRES_DB=ragdb
```

Remove postgres service from docker-compose.yml.

### Qdrant Vector Store

**Configuration:**

```yaml
qdrant:
  image: qdrant/qdrant:v1.12.0
  container_name: rag-qdrant
  restart: unless-stopped
  ports:
    - "6333:6333"  # HTTP
    - "6334:6334"  # gRPC
  volumes:
    - qdrant_data:/qdrant/storage
    - qdrant_snapshots:/qdrant/snapshots
  environment:
    QDRANT__SERVICE__GRPC_PORT: 6334
    QDRANT__LOG_LEVEL: INFO
```

**Production Tuning:**

```yaml
environment:
  QDRANT__SERVICE__GRPC_PORT: 6334
  QDRANT__LOG_LEVEL: INFO
  # Performance
  QDRANT__SERVICE__MAX_REQUEST_SIZE_MB: 32
  QDRANT__STORAGE__OPTIMIZERS__DEFAULT_SEGMENT_NUMBER: 4
  # Snapshots for backup
  QDRANT__STORAGE__SNAPSHOTS_PATH: /qdrant/snapshots
```

**Qdrant Cloud:**

To use managed Qdrant:

```bash
# In .env
QDRANT_HOST=your-cluster.qdrant.tech
QDRANT_HTTP_PORT=443
QDRANT_GRPC_PORT=6334
QDRANT_API_KEY=your-api-key
```

Remove qdrant service from docker-compose.yml.

### Parser Service (Optional)

**CPU Configuration:**

```yaml
parser:
  profiles:
    - parser
  build:
    context: .
    dockerfile: services/parser/Dockerfile.gpu
  container_name: rag-parser
  restart: unless-stopped
  ports:
    - "8000:8000"
  volumes:
    - parser_temp:/tmp/parser
    - parser_models:/tmp/parser/models
  environment:
    DEVICE: cpu
    PARALLEL_DEVICES: 0
    ENABLE_CPU_FALLBACK: "true"
    OCR_BATCH_SIZE: 4
  deploy:
    resources:
      limits:
        cpus: '4'
        memory: 8G
```

**GPU Configuration:**

```yaml
parser:
  # ... same as above ...
  environment:
    DEVICE: cuda:0
    PARALLEL_DEVICES: 1
    ENABLE_CPU_FALLBACK: "true"
    CPU_FALLBACK_THRESHOLD: 3
    OCR_BATCH_SIZE: 8
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
      limits:
        memory: 12G
```

---

## Resource Requirements

### Minimum Requirements

**Development / Testing:**

| Component | CPU | RAM | Disk | Notes |
|-----------|-----|-----|------|-------|
| Backend | 1 core | 1GB | 2GB | Without local embeddings |
| PostgreSQL | 1 core | 512MB | 10GB | Small datasets |
| Qdrant | 1 core | 512MB | 10GB | Small indexes |
| Parser (CPU) | 2 cores | 4GB | 5GB | If enabled |
| **Total** | **4 cores** | **6GB** | **27GB** | Minimal setup |

### Recommended Production

**Small-Medium Workloads (< 10k documents):**

| Component | CPU | RAM | Disk | VRAM |
|-----------|-----|-----|------|------|
| Backend | 2 cores | 2GB | 10GB | - |
| PostgreSQL | 2 cores | 2GB | 50GB | - |
| Qdrant | 2 cores | 4GB | 100GB | - |
| Parser (GPU) | 4 cores | 8GB | 10GB | 8GB |
| **Total** | **10 cores** | **16GB** | **170GB** | **8GB** |

**Large Workloads (> 10k documents):**

| Component | CPU | RAM | Disk | VRAM |
|-----------|-----|-----|------|------|
| Backend | 4 cores | 4GB | 20GB | - |
| PostgreSQL | 4 cores | 8GB | 200GB | - |
| Qdrant | 4 cores | 16GB | 500GB | - |
| Parser (GPU) | 8 cores | 16GB | 20GB | 12GB |
| **Total** | **20 cores** | **44GB** | **740GB** | **12GB** |

### Disk Space Breakdown

```
data/
├── uploads/          # Original documents (1-10GB)
├── parsed/           # Parsed content (0.5-5GB)
├── postgres_data/    # Database (varies)
└── qdrant_data/      # Vector storage (largest)

# Vector storage estimation:
# Chunks × Dimensions × 4 bytes (float32)
# Example: 100k chunks × 1536 dims × 4 = 615 MB
# Add 50% overhead for indexes
```

### Cloud Instance Types

**AWS:**

| Workload | Instance | vCPU | RAM | Cost/mo |
|----------|----------|------|-----|---------|
| Small | t3.xlarge | 4 | 16GB | ~$120 |
| Medium | c6i.2xlarge | 8 | 16GB | ~$250 |
| Large | c6i.4xlarge | 16 | 32GB | ~$500 |
| + GPU (Parser) | g4dn.xlarge | 4 | 16GB + T4 | ~$390 |

**Google Cloud:**

| Workload | Instance | vCPU | RAM | Cost/mo |
|----------|----------|------|-----|---------|
| Small | n2-standard-4 | 4 | 16GB | ~$150 |
| Medium | n2-standard-8 | 8 | 32GB | ~$300 |
| Large | n2-standard-16 | 16 | 64GB | ~$600 |
| + GPU (Parser) | n1-standard-4 + T4 | 4 | 15GB + T4 | ~$400 |

---

## Scaling Strategies

### Horizontal Scaling

**Load Balancer + Multiple Backend Instances:**

```yaml
# docker-compose.prod.yml
services:
  backend-1:
    # ... backend config ...
    container_name: rag-backend-1
    ports:
      - "8081:8080"

  backend-2:
    # ... backend config ...
    container_name: rag-backend-2
    ports:
      - "8082:8080"

  nginx:
    image: nginx:alpine
    ports:
      - "8080:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
    depends_on:
      - backend-1
      - backend-2
```

**nginx.conf:**

```nginx
upstream backend {
    server backend-1:8080;
    server backend-2:8080;
}

server {
    listen 80;

    location / {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Vertical Scaling

**Increase Container Resources:**

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '8'
          memory: 16G
        reservations:
          cpus: '4'
          memory: 8G
```

**Database Scaling:**

```yaml
postgres:
  deploy:
    resources:
      limits:
        cpus: '8'
        memory: 16G
  environment:
    POSTGRES_SHARED_BUFFERS: 4GB
    POSTGRES_EFFECTIVE_CACHE_SIZE: 12GB
    POSTGRES_MAX_CONNECTIONS: 200
```

**Vector Store Scaling:**

```yaml
qdrant:
  deploy:
    resources:
      limits:
        cpus: '8'
        memory: 32G
```

### Database Read Replicas

**For read-heavy workloads:**

```yaml
postgres-primary:
  # ... primary config ...

postgres-replica:
  image: postgres:16-alpine
  environment:
    POSTGRES_PRIMARY_HOST: postgres-primary
    # Configure streaming replication
  volumes:
    - postgres_replica_data:/var/lib/postgresql/data
```

Update backend to use replica for read queries.

### Caching Layer

**Add Redis for caching:**

```yaml
redis:
  image: redis:7-alpine
  container_name: rag-redis
  ports:
    - "6379:6379"
  volumes:
    - redis_data:/data
```

**Use cases:**
- Cache common queries
- Cache embedding results
- Session management
- Rate limiting

### Parser Scaling

**Multiple Parser Instances:**

```yaml
parser-1:
  # ... parser config ...
  container_name: rag-parser-1
  ports:
    - "8001:8000"

parser-2:
  # ... parser config ...
  container_name: rag-parser-2
  ports:
    - "8002:8000"
```

**Backend load balancing:**
Configure backend to round-robin between parser instances.

---

## Security Considerations

### Network Security

**Firewall Rules:**

```bash
# Only expose necessary ports publicly
# Backend API: 8080
# Everything else: internal only

# UFW example
ufw allow 8080/tcp
ufw enable
```

**Docker Network Isolation:**

```yaml
networks:
  frontend:
    driver: bridge
  backend:
    driver: bridge
    internal: true

services:
  backend:
    networks:
      - frontend  # Exposed
      - backend   # Internal

  postgres:
    networks:
      - backend  # Internal only
```

### API Security

**Add Authentication:**

1. **API Keys (Simple):**
```python
# In backend code
from fastapi import Header, HTTPException

async def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=401)
```

2. **JWT Tokens (Advanced):**
Integrate with Auth0, Keycloak, or custom JWT.

3. **OAuth 2.0:**
For user-based access.

**Rate Limiting:**

```python
# Using slowapi
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.get("/api/v1/query")
@limiter.limit("10/minute")
async def query(...):
    ...
```

### HTTPS/TLS

**Using Reverse Proxy (Recommended):**

```yaml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "443:443"
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - /etc/letsencrypt:/etc/letsencrypt:ro
```

**nginx.conf with SSL:**

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    location / {
        proxy_pass http://backend:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

**Let's Encrypt Certificate:**

```bash
# Using certbot
certbot certonly --standalone -d your-domain.com

# Auto-renewal
certbot renew --dry-run
```

### Data Security

**Encrypt Volumes:**

```yaml
volumes:
  postgres_data:
    driver: local
    driver_opts:
      type: none
      o: bind,encryption=aes256
      device: /encrypted/postgres
```

**Secrets Management:**

```yaml
# Use Docker secrets
secrets:
  postgres_password:
    file: ./secrets/postgres_password.txt
  openai_api_key:
    file: ./secrets/openai_api_key.txt

services:
  backend:
    secrets:
      - postgres_password
      - openai_api_key
```

**Environment Variable Security:**

```bash
# Never commit .env to git
echo ".env" >> .gitignore

# Use secrets manager in production
# AWS Secrets Manager, HashiCorp Vault, etc.
```

### Container Security

**Run as Non-Root:**

```dockerfile
# In Dockerfile
USER nobody
```

**Read-Only Filesystem:**

```yaml
services:
  backend:
    read_only: true
    tmpfs:
      - /tmp
```

**Security Scanning:**

```bash
# Scan images for vulnerabilities
docker scan rag-backend:latest

# Use Trivy
trivy image rag-backend:latest
```

---

## Monitoring and Health Checks

### Health Check Endpoints

**Backend:**
```bash
curl http://localhost:8080/api/v1/health

# Response:
{
  "status": "healthy",
  "timestamp": "2026-02-05T12:00:00Z",
  "version": "0.1.0"
}
```

**Parser:**
```bash
curl http://localhost:8000/health
```

**Qdrant:**
```bash
curl http://localhost:6333/health
```

**PostgreSQL:**
```bash
docker exec rag-postgres pg_isready -U raguser
```

### Prometheus Metrics

**Add metrics endpoint:**

```python
# In backend
from prometheus_client import Counter, Histogram, generate_latest

query_counter = Counter('rag_queries_total', 'Total queries')
query_duration = Histogram('rag_query_duration_seconds', 'Query duration')

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type="text/plain")
```

**Prometheus configuration:**

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'rag-backend'
    static_configs:
      - targets: ['backend:8080']
```

### Grafana Dashboards

**docker-compose.monitoring.yml:**

```yaml
services:
  prometheus:
    image: prom/prometheus
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    ports:
      - "9090:9090"

  grafana:
    image: grafana/grafana
    ports:
      - "3000:3000"
    volumes:
      - grafana_data:/var/lib/grafana
    environment:
      GF_SECURITY_ADMIN_PASSWORD: admin
```

### Log Aggregation

**Using Loki + Grafana:**

```yaml
loki:
  image: grafana/loki
  ports:
    - "3100:3100"
  volumes:
    - loki_data:/loki

promtail:
  image: grafana/promtail
  volumes:
    - /var/lib/docker/containers:/var/lib/docker/containers:ro
    - ./promtail-config.yml:/etc/promtail/config.yml
```

### Alerting

**Prometheus Alerts:**

```yaml
# alerts.yml
groups:
  - name: rag-alerts
    rules:
      - alert: HighErrorRate
        expr: rate(rag_errors_total[5m]) > 0.1
        for: 5m
        annotations:
          summary: "High error rate detected"

      - alert: HighMemoryUsage
        expr: container_memory_usage_bytes > 2GB
        for: 10m
        annotations:
          summary: "Container using > 2GB memory"
```

### Uptime Monitoring

**External Monitoring:**
- UptimeRobot
- Pingdom
- StatusCake

**Simple Script:**

```bash
#!/bin/bash
# healthcheck.sh

response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/api/v1/health)

if [ $response -ne 200 ]; then
    echo "Backend unhealthy: $response"
    # Send alert (email, Slack, etc.)
fi
```

**Cron Job:**
```cron
*/5 * * * * /path/to/healthcheck.sh
```

---

## Backup and Recovery

### Database Backup

**Automated Backups:**

```bash
#!/bin/bash
# backup-postgres.sh

BACKUP_DIR="/backups/postgres"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

docker exec rag-postgres pg_dump -U raguser ragdb | gzip > \
  "$BACKUP_DIR/ragdb_$TIMESTAMP.sql.gz"

# Keep only last 7 days
find $BACKUP_DIR -name "ragdb_*.sql.gz" -mtime +7 -delete
```

**Cron Schedule:**
```cron
0 2 * * * /path/to/backup-postgres.sh
```

**Restore:**

```bash
# Stop backend
docker compose stop backend

# Restore database
gunzip -c ragdb_20260205.sql.gz | \
  docker exec -i rag-postgres psql -U raguser ragdb

# Start backend
docker compose start backend
```

### Vector Store Backup

**Qdrant Snapshots:**

```bash
# Create snapshot
curl -X POST http://localhost:6333/collections/{collection_name}/snapshots

# Response: {"result": {"name": "snapshot-2026-02-05.snapshot"}}

# Download snapshot
curl http://localhost:6333/collections/{collection_name}/snapshots/snapshot-2026-02-05.snapshot \
  -o snapshot.tar

# Restore
curl -X PUT http://localhost:6333/collections/{collection_name}/snapshots/upload \
  -F 'snapshot=@snapshot.tar'
```

**Automated:**

```bash
#!/bin/bash
# backup-qdrant.sh

BACKUP_DIR="/backups/qdrant"

# Get all collections
collections=$(curl -s http://localhost:6333/collections | jq -r '.result.collections[].name')

for collection in $collections; do
    # Create snapshot
    snapshot=$(curl -s -X POST http://localhost:6333/collections/$collection/snapshots | \
      jq -r '.result.name')

    # Download
    curl -s http://localhost:6333/collections/$collection/snapshots/$snapshot \
      -o "$BACKUP_DIR/${collection}_${snapshot}"
done
```

### Volume Backup

**Backup All Volumes:**

```bash
#!/bin/bash
# backup-volumes.sh

BACKUP_DIR="/backups/volumes"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Stop services
docker compose stop

# Backup data directory
tar czf "$BACKUP_DIR/data_$TIMESTAMP.tar.gz" data/

# Backup Docker volumes
for volume in postgres_data qdrant_data; do
    docker run --rm \
      -v simple-rag_$volume:/source:ro \
      -v $BACKUP_DIR:/backup \
      alpine tar czf /backup/${volume}_$TIMESTAMP.tar.gz -C /source .
done

# Start services
docker compose start
```

### Restore Volumes

```bash
#!/bin/bash
# restore-volumes.sh

BACKUP_FILE=$1  # e.g., postgres_data_20260205.tar.gz

# Stop services
docker compose down

# Restore volume
docker run --rm \
  -v simple-rag_postgres_data:/target \
  -v /backups/volumes:/backup \
  alpine sh -c "cd /target && tar xzf /backup/$BACKUP_FILE"

# Start services
docker compose up -d
```

### Disaster Recovery Plan

1. **Regular Backups:**
   - Database: Daily at 2 AM
   - Vectors: Daily at 3 AM
   - Volumes: Weekly on Sunday at 4 AM

2. **Backup Retention:**
   - Daily: Keep 7 days
   - Weekly: Keep 4 weeks
   - Monthly: Keep 12 months

3. **Off-site Storage:**
   - Copy backups to S3/GCS
   - Encrypt before upload

4. **Recovery Time Objective (RTO):** 1 hour
5. **Recovery Point Objective (RPO):** 24 hours

**Test Restoration Quarterly:**

```bash
# Recovery test checklist
1. Restore database from backup
2. Restore vector store from snapshots
3. Verify data integrity
4. Test queries
5. Check evaluation results
```

---

## Production Checklist

Before going to production:

- [ ] Change all default passwords
- [ ] Set DEBUG=false
- [ ] Configure HTTPS/TLS
- [ ] Set up authentication
- [ ] Enable rate limiting
- [ ] Configure firewall rules
- [ ] Set resource limits
- [ ] Enable monitoring
- [ ] Set up alerts
- [ ] Configure backups
- [ ] Test disaster recovery
- [ ] Review logs configuration
- [ ] Security scan containers
- [ ] Load test API
- [ ] Document architecture
- [ ] Set up status page

---

## Useful Commands

```bash
# Start all services
docker compose up -d

# Start with parser
docker compose --profile parser up -d

# View logs
docker compose logs -f

# Stop all services
docker compose down

# Stop and remove volumes (WARNING: deletes data)
docker compose down -v

# Restart a service
docker compose restart backend

# View resource usage
docker stats

# Execute command in container
docker exec -it rag-backend bash

# View service status
docker compose ps

# Scale backend
docker compose up -d --scale backend=3

# Update images
docker compose pull
docker compose up -d

# Rebuild after code changes
docker compose build backend
docker compose up -d backend
```
