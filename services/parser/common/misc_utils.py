"""
Miscellaneous utilities adapter for deepdoc compatibility.

Mirrors RAGFlow's common/misc_utils.py implementation.
"""

import concurrent.futures
import functools
import hashlib
import os
import subprocess
import sys
import threading
from typing import Any, Callable, TypeVar
from uuid import uuid1

from .settings import THREAD_POOL_MAX_WORKERS

T = TypeVar("T")

# Global thread pool
_thread_pool: concurrent.futures.ThreadPoolExecutor | None = None
_thread_pool_lock = threading.Lock()


def get_thread_pool() -> concurrent.futures.ThreadPoolExecutor:
    """Get or create the global thread pool."""
    global _thread_pool
    if _thread_pool is None:
        with _thread_pool_lock:
            if _thread_pool is None:
                _thread_pool = concurrent.futures.ThreadPoolExecutor(
                    max_workers=THREAD_POOL_MAX_WORKERS
                )
    return _thread_pool


def get_uuid() -> str:
    """Generate a UUID string."""
    return str(uuid1())


def hash_str2int(line: str, mod: int = 10**8) -> int:
    """
    Hash a string to an integer.

    Args:
        line: String to hash
        mod: Modulo value for the result

    Returns:
        Integer hash value
    """
    return int(hashlib.md5(line.encode()).hexdigest(), 16) % mod


def convert_bytes(size_in_bytes: int) -> str:
    """
    Convert bytes to human-readable format.

    Args:
        size_in_bytes: Size in bytes

    Returns:
        Human-readable size string (e.g., "1.5 MB")
    """
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_in_bytes < 1024:
            return f"{size_in_bytes:.2f} {unit}"
        size_in_bytes /= 1024
    return f"{size_in_bytes:.2f} PB"


def once(func: Callable[..., T]) -> Callable[..., T]:
    """
    Decorator to ensure a function runs only once.

    Thread-safe implementation using a lock.
    """
    lock = threading.Lock()
    called = False
    result = None

    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> T:
        nonlocal called, result
        if called:
            return result
        with lock:
            if called:
                return result
            result = func(*args, **kwargs)
            called = True
            return result

    return wrapper


def pip_install_torch():
    """
    Install PyTorch if not already installed.

    Checks DEVICE environment variable to determine GPU support.
    """
    try:
        import torch
        return
    except ImportError:
        pass

    device = os.getenv("DEVICE", "cpu").lower()

    if device == "gpu" or device == "cuda":
        # Install with CUDA support
        subprocess.check_call([
            sys.executable, "-m", "pip", "install",
            "torch", "--quiet"
        ])
    else:
        # CPU only
        subprocess.check_call([
            sys.executable, "-m", "pip", "install",
            "torch", "--index-url",
            "https://download.pytorch.org/whl/cpu", "--quiet"
        ])


def thread_pool_exec(
    func: Callable[..., T],
    args_list: list[tuple[Any, ...]] | None = None,
    **kwargs
) -> list[T]:
    """
    Execute a function in parallel using the thread pool.

    Args:
        func: Function to execute
        args_list: List of argument tuples for each call
        **kwargs: Additional keyword arguments passed to all calls

    Returns:
        List of results from each function call
    """
    if args_list is None:
        args_list = [()]

    pool = get_thread_pool()
    futures = []

    for args in args_list:
        if isinstance(args, (list, tuple)):
            futures.append(pool.submit(func, *args, **kwargs))
        else:
            futures.append(pool.submit(func, args, **kwargs))

    results = []
    for future in futures:
        try:
            results.append(future.result())
        except Exception:
            results.append(None)

    return results
