"""
File utilities adapter for deepdoc compatibility.

Mirrors RAGFlow's common/file_utils.py implementation.
"""

import os
from pathlib import Path
from typing import Generator


def get_project_base_directory(*args) -> str:
    """
    Get the base directory of the project.

    Checks environment variables RAG_PROJECT_BASE and RAG_DEPLOY_BASE,
    falls back to the services/parser directory.

    Args:
        *args: Additional path components to join

    Returns:
        Project base directory path
    """
    base = os.getenv("RAG_PROJECT_BASE")
    if not base:
        base = os.getenv("RAG_DEPLOY_BASE")
    if not base:
        # Default to project root (two levels up from this file)
        base = str(Path(__file__).parent.parent.parent.parent)

    if args:
        return os.path.join(base, *args)
    return base


def traversal_files(base: str) -> Generator[str, None, None]:
    """
    Recursively traverse all files in a directory.

    Args:
        base: Base directory to start traversal

    Yields:
        Full path to each file found
    """
    for root, dirs, files in os.walk(base):
        for file in files:
            yield os.path.join(root, file)


def ensure_directory(path: str) -> str:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path to ensure exists

    Returns:
        The same path that was passed in
    """
    os.makedirs(path, exist_ok=True)
    return path
