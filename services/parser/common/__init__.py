# Common utilities adapter for deepdoc compatibility
"""Common utilities module compatible with RAGFlow's common package."""

from .file_utils import get_project_base_directory, traversal_files, ensure_directory
from .misc_utils import (
    get_uuid,
    hash_str2int,
    convert_bytes,
    once,
    pip_install_torch,
    thread_pool_exec,
)
from .settings import (
    PARALLEL_DEVICES,
    DEVICE,
    THREAD_POOL_MAX_WORKERS,
    DOC_MAXIMUM_SIZE,
    DOC_BULK_SIZE,
    EMBEDDING_BATCH_SIZE,
    HF_ENDPOINT,
    TIKTOKEN_CACHE_DIR,
    init_settings,
)
from .token_utils import num_tokens_from_string, truncate

__all__ = [
    # file_utils
    "get_project_base_directory",
    "traversal_files",
    "ensure_directory",
    # misc_utils
    "get_uuid",
    "hash_str2int",
    "convert_bytes",
    "once",
    "pip_install_torch",
    "thread_pool_exec",
    # settings
    "PARALLEL_DEVICES",
    "DEVICE",
    "THREAD_POOL_MAX_WORKERS",
    "DOC_MAXIMUM_SIZE",
    "DOC_BULK_SIZE",
    "EMBEDDING_BATCH_SIZE",
    "HF_ENDPOINT",
    "TIKTOKEN_CACHE_DIR",
    "init_settings",
    # token_utils
    "num_tokens_from_string",
    "truncate",
]
