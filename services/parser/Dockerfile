# Parser Service Dockerfile
# Uses DeepDoc from RAGFlow for document parsing

FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    poppler-utils \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-chi-sim \
    && rm -rf /var/lib/apt/lists/*

# Copy parser service files
COPY services/parser/pyproject.toml /app/services/parser/
COPY services/parser/common /app/services/parser/common
COPY services/parser/rag /app/services/parser/rag
COPY services/parser/app /app/services/parser/app
COPY services/parser/__init__.py /app/services/parser/

# Install Python dependencies with CPU-only ONNX Runtime
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e /app/services/parser[cpu]

# Create temp directories
RUN mkdir -p /tmp/parser/models /tmp/tiktoken_cache

# Set environment variables
ENV PYTHONPATH=/app:/app/services/parser
ENV RAG_PROJECT_BASE=/app
ENV TIKTOKEN_CACHE_DIR=/tmp/tiktoken_cache
ENV DEVICE=cpu
ENV PARALLEL_DEVICES=0

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run the service
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
