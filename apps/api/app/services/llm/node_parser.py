"""
Node parser utilities for converting documents to nodes.

Provides a unified interface for document-to-node conversion.
"""

import logging
from typing import Any

from llama_index.core import Document
from llama_index.core.node_parser import NodeParser
from llama_index.core.schema import BaseNode, TextNode

from apps.api.app.domain.config import ChunkingConfig
from .chunkers import get_chunker

logger = logging.getLogger(__name__)


def get_node_parser(config: ChunkingConfig | None = None) -> NodeParser:
    """
    Get a node parser based on chunking configuration.

    This is an alias for get_chunker for API clarity.

    Args:
        config: Chunking configuration

    Returns:
        LlamaIndex NodeParser instance
    """
    return get_chunker(config)


def parse_documents_to_nodes(
    documents: list[Document],
    config: ChunkingConfig | None = None,
    show_progress: bool = False,
) -> list[BaseNode]:
    """
    Parse a list of documents into nodes using the specified chunking config.

    Args:
        documents: List of LlamaIndex Document objects
        config: Chunking configuration
        show_progress: Whether to show progress bar

    Returns:
        List of nodes (chunks)
    """
    if not documents:
        return []

    parser = get_node_parser(config)
    nodes = parser.get_nodes_from_documents(
        documents,
        show_progress=show_progress,
    )

    logger.info(f"Parsed {len(documents)} documents into {len(nodes)} nodes")
    return nodes


def create_text_node(
    text: str,
    metadata: dict[str, Any] | None = None,
    node_id: str | None = None,
) -> TextNode:
    """
    Create a single text node with metadata.

    Args:
        text: The text content
        metadata: Optional metadata dictionary
        node_id: Optional node ID

    Returns:
        TextNode instance
    """
    kwargs: dict[str, Any] = {
        "text": text,
    }

    if metadata:
        kwargs["metadata"] = metadata

    if node_id:
        kwargs["id_"] = node_id

    return TextNode(**kwargs)


def nodes_from_parsed_chunks(
    chunks: list[tuple[str, dict[str, Any]]],
    document_id: str,
    base_metadata: dict[str, Any] | None = None,
) -> list[TextNode]:
    """
    Convert parsed chunks (from parser-service) to LlamaIndex nodes.

    Args:
        chunks: List of (text, metadata) tuples from parser
        document_id: Document identifier for reference
        base_metadata: Base metadata to include in all nodes

    Returns:
        List of TextNode instances
    """
    nodes = []
    base_meta = base_metadata or {}

    for i, (text, chunk_meta) in enumerate(chunks):
        if not text or not text.strip():
            continue

        # Merge metadata
        metadata = {
            **base_meta,
            "document_id": document_id,
            "chunk_index": i,
        }

        # Add chunk-specific metadata
        if isinstance(chunk_meta, dict):
            metadata.update(chunk_meta)

        node = TextNode(
            text=text,
            metadata=metadata,
            id_=f"{document_id}_chunk_{i}",
        )
        nodes.append(node)

    return nodes
