"""
Settings adapter for deepdoc compatibility.

Mirrors the essential settings from RAGFlow's common/settings.py
"""

import os

# Device and parallelism settings
PARALLEL_DEVICES = int(os.getenv("PARALLEL_DEVICES", "0"))
DEVICE = os.getenv("DEVICE", "cpu")

# Thread pool configuration
THREAD_POOL_MAX_WORKERS = int(os.getenv("THREAD_POOL_MAX_WORKERS", "32"))

# Document processing limits
DOC_MAXIMUM_SIZE = int(os.getenv("MAX_CONTENT_LENGTH", str(128 * 1024 * 1024)))  # 128MB
DOC_BULK_SIZE = int(os.getenv("DOC_BULK_SIZE", "4"))

# Embedding settings
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "16"))

# HuggingFace settings
HF_ENDPOINT = os.getenv("HF_ENDPOINT", "https://huggingface.co")

# Tiktoken cache
TIKTOKEN_CACHE_DIR = os.getenv("TIKTOKEN_CACHE_DIR", "/tmp/tiktoken_cache")


def init_settings():
    """Initialize settings - called at startup."""
    os.makedirs(TIKTOKEN_CACHE_DIR, exist_ok=True)
