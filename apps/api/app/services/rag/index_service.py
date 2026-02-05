"""
Index Service for building and managing RAG indexes.

Handles the complete index building pipeline:
1. Load documents from dataset
2. Parse unstructured documents via parser-service
3. Chunk documents using configured strategy
4. Generate embeddings
5. Store in vector database
"""

import asyncio
import logging
from pathlib import Path
from typing import Any, Callable
from uuid import UUID

from llama_index.core import Document, StorageContext, VectorStoreIndex
from llama_index.core.schema import BaseNode

from apps.api.app.core.config import get_settings
from apps.api.app.domain.config import RAGConfig
from apps.api.app.domain.document import DocumentType
from apps.api.app.domain.index import Index, IndexStatus
from apps.api.app.services.llm import get_embedding_model, get_node_parser
from apps.api.app.services.readers import get_reader_for_document
from apps.api.app.services.vector_store import (
    VectorStoreConfig,
    VectorStoreFactory,
    VectorStoreType,
    create_vector_store_config,
)

logger = logging.getLogger(__name__)


class IndexService:
    """
    Service for building and managing RAG indexes.

    Coordinates document loading, parsing, chunking, embedding,
    and vector store operations.
    """

    def __init__(self):
        self.settings = get_settings()

    async def build_index(
        self,
        index_id: UUID,
        dataset_id: UUID,
        config: RAGConfig,
        documents_info: list[dict[str, Any]],
        progress_callback: Callable[[int, str], None] | None = None,
    ) -> tuple[int, int]:
        """
        Build an index from documents.

        Args:
            index_id: Unique index identifier
            dataset_id: Dataset containing documents
            config: RAG configuration for the index
            documents_info: List of document metadata dicts with paths
            progress_callback: Optional callback for progress updates (progress%, message)

        Returns:
            Tuple of (chunk_count, vector_dimension)
        """
        collection_name = f"idx_{str(index_id).replace('-', '_')}"

        # Report progress
        def report(pct: int, msg: str) -> None:
            if progress_callback:
                progress_callback(pct, msg)
            logger.info(f"Index {index_id}: {pct}% - {msg}")

        report(0, "Starting index build")

        # 1. Set up embedding model
        report(5, "Initializing embedding model")
        embed_model = get_embedding_model(config.embedding)

        # Get dimension from the model itself if not specified
        if config.embedding.dimensions:
            vector_dimension = config.embedding.dimensions
        else:
            # Try to get dimension from the embedding model
            # Most LlamaIndex embedding models expose this
            if hasattr(embed_model, 'embed_dim'):
                vector_dimension = embed_model.embed_dim
            elif hasattr(embed_model, 'dimension'):
                vector_dimension = embed_model.dimension
            else:
                # Fallback: get dimension by embedding a test string
                logger.warning("Embedding model doesn't expose dimension, testing with sample text")
                test_embedding = embed_model.get_text_embedding("test")
                vector_dimension = len(test_embedding)

        # 2. Create vector store collection
        report(10, "Creating vector store collection")
        # Note: mode is a string after deserialization from JSON
        mode_value = config.retrieval.mode if isinstance(config.retrieval.mode, str) else config.retrieval.mode.value
        vs_config = create_vector_store_config(
            collection_name=collection_name,
            vector_size=vector_dimension,
            enable_hybrid=(mode_value == "hybrid"),
        )
        await VectorStoreFactory.create_collection(vs_config, recreate=True)

        # 3. Get vector store
        vector_store = VectorStoreFactory.get_vector_store(vs_config)

        # 4. Create storage context
        storage_context = StorageContext.from_defaults(vector_store=vector_store)

        # 5. Load and parse documents
        report(15, f"Loading {len(documents_info)} documents")
        all_nodes: list[BaseNode] = []

        total_docs = len(documents_info)
        for i, doc_info in enumerate(documents_info):
            doc_progress = 15 + int((i / total_docs) * 60)  # 15% to 75%
            report(doc_progress, f"Processing document {i+1}/{total_docs}")

            try:
                nodes = await self._process_document(
                    doc_info=doc_info,
                    config=config,
                )
                # Filter out nodes with empty text
                valid_nodes = [
                    node for node in nodes
                    if hasattr(node, 'text') and node.text and node.text.strip()
                ]
                if len(nodes) != len(valid_nodes):
                    logger.warning(
                        f"Filtered out {len(nodes) - len(valid_nodes)} empty nodes "
                        f"from document {doc_info.get('filename', 'unknown')}"
                    )
                all_nodes.extend(valid_nodes)
            except Exception as e:
                logger.error(f"Failed to process document: {e}")
                # Continue with other documents
                continue

        if not all_nodes:
            raise ValueError("No nodes generated from documents")

        report(75, f"Generated {len(all_nodes)} chunks")

        # DEBUG: Log first few nodes to verify text content
        if all_nodes:
            logger.info(f"DEBUG: First node text length: {len(all_nodes[0].text) if hasattr(all_nodes[0], 'text') else 'NO TEXT ATTR'}")
            if hasattr(all_nodes[0], 'text'):
                logger.info(f"DEBUG: First node text preview: {all_nodes[0].text[:200]}")

        # Final validation: ensure all nodes have non-empty text
        invalid_nodes = [
            i for i, node in enumerate(all_nodes)
            if not hasattr(node, 'text') or not node.text or not node.text.strip()
        ]
        if invalid_nodes:
            logger.error(
                f"Found {len(invalid_nodes)} invalid nodes at indices: {invalid_nodes[:10]}"
            )
            # DEBUG: Show what these invalid nodes contain
            for idx in invalid_nodes[:3]:
                node = all_nodes[idx]
                logger.error(f"DEBUG: Invalid node {idx}: has_text={hasattr(node, 'text')}, "
                           f"text={repr(node.text[:50]) if hasattr(node, 'text') else 'N/A'}")
            raise ValueError(
                f"Cannot build index: {len(invalid_nodes)} nodes have empty text. "
                "This would result in invalid embeddings."
            )

        # 6. Build index
        report(80, "Building vector index")

        # DEBUG: Check nodes BEFORE passing to VectorStoreIndex
        logger.info(f"DEBUG: BEFORE VectorStoreIndex - checking {len(all_nodes)} nodes...")
        sample_node = all_nodes[0] if all_nodes else None
        if sample_node:
            has_embedding_before = hasattr(sample_node, 'embedding') and sample_node.embedding is not None
            embedding_dim_before = len(sample_node.embedding) if has_embedding_before else 0
            logger.info(f"DEBUG: BEFORE - First node has_embedding={has_embedding_before}, embedding_dim={embedding_dim_before}")
            if has_embedding_before and embedding_dim_before > 0:
                logger.info(f"DEBUG: BEFORE - First 5 values: {sample_node.embedding[:5]}")
            else:
                logger.warning(f"DEBUG: BEFORE - Node has NO embedding! node type: {type(sample_node)}")

        index = VectorStoreIndex(
            nodes=all_nodes,
            storage_context=storage_context,
            embed_model=embed_model,
            show_progress=True,
        )

        # DEBUG: Check if embeddings were attached to nodes AFTER VectorStoreIndex
        logger.info(f"DEBUG: AFTER VectorStoreIndex creation, checking nodes...")
        sample_node = all_nodes[0] if all_nodes else None
        if sample_node:
            has_embedding = hasattr(sample_node, 'embedding') and sample_node.embedding is not None
            embedding_dim = len(sample_node.embedding) if has_embedding else 0
            logger.info(f"DEBUG: AFTER - First node has_embedding={has_embedding}, embedding_dim={embedding_dim}")
            if has_embedding and embedding_dim > 0:
                logger.info(f"DEBUG: AFTER - First 5 values of embedding: {sample_node.embedding[:5]}")

        report(95, "Finalizing index")

        # Get actual chunk count
        chunk_count = len(all_nodes)

        report(100, f"Index built with {chunk_count} chunks")

        return chunk_count, vector_dimension

    async def _process_document(
        self,
        doc_info: dict[str, Any],
        config: RAGConfig,
    ) -> list[BaseNode]:
        """
        Process a single document into nodes.

        Args:
            doc_info: Document metadata including path and type
            config: RAG configuration

        Returns:
            List of nodes from the document
        """
        from apps.api.app.services.readers import ParsedContentReader

        file_path = doc_info.get("storage_path")
        parsed_content_path = doc_info.get("parsed_content_path")
        doc_type_str = doc_info.get("document_type", "unknown")
        doc_id = doc_info.get("id", "unknown")

        # Parse document type
        try:
            doc_type = DocumentType(doc_type_str)
        except ValueError:
            doc_type = DocumentType.UNKNOWN

        # Load documents
        extra_info = {
            "document_id": doc_id,
            "source": doc_info.get("filename", file_path),
        }

        # Check if we have pre-parsed content
        if parsed_content_path and Path(parsed_content_path).exists():
            logger.info(f"Loading pre-parsed content for document {doc_id}")
            reader = ParsedContentReader()
            documents = reader.load_data(parsed_content_path, extra_info=extra_info)
        else:
            # Get appropriate reader and parse document
            logger.info(f"Parsing document {doc_id} (no cached content)")

            # Ensure factory is initialized before getting reader
            from apps.api.app.services.readers.factory import DocumentReaderFactory
            await DocumentReaderFactory._ensure_initialized()

            reader = await get_reader_for_document(
                doc_type,
                chunk_size=config.chunking.chunk_size,
                chunk_overlap=config.chunking.chunk_overlap,
            )

            # Check if it's a structured data type that we handle locally
            if doc_type in (DocumentType.CSV, DocumentType.JSON):
                documents = reader.load_data(file_path, extra_info=extra_info)
            else:
                # Use async loading for parser-service documents
                if hasattr(reader, "aload_data"):
                    documents = await reader.aload_data(file_path, extra_info=extra_info)
                else:
                    # Run sync in thread pool
                    loop = asyncio.get_event_loop()
                    documents = await loop.run_in_executor(
                        None,
                        lambda: reader.load_data(file_path, extra_info=extra_info),
                    )

        # Get node parser
        node_parser = get_node_parser(config.chunking)

        # Parse documents to nodes
        nodes = node_parser.get_nodes_from_documents(documents)

        return nodes

    async def delete_index(self, index_id: UUID) -> None:
        """
        Delete an index and its vector store collection.

        Args:
            index_id: Index identifier
        """
        collection_name = f"idx_{str(index_id).replace('-', '_')}"

        vs_config = VectorStoreConfig(
            store_type=VectorStoreType.QDRANT,
            collection_name=collection_name,
        )

        await VectorStoreFactory.delete_collection(vs_config)
        logger.info(f"Deleted index collection: {collection_name}")

    async def get_index_stats(self, index_id: UUID) -> dict[str, Any]:
        """
        Get statistics for an index.

        Args:
            index_id: Index identifier

        Returns:
            Dictionary with index statistics
        """
        collection_name = f"idx_{str(index_id).replace('-', '_')}"

        vs_config = VectorStoreConfig(
            store_type=VectorStoreType.QDRANT,
            collection_name=collection_name,
        )

        return await VectorStoreFactory.get_collection_stats(vs_config)

    def load_index(
        self,
        index_id: UUID,
        config: RAGConfig,
    ) -> VectorStoreIndex:
        """
        Load an existing index for querying.

        Args:
            index_id: Index identifier
            config: RAG configuration

        Returns:
            VectorStoreIndex instance
        """
        collection_name = f"idx_{str(index_id).replace('-', '_')}"

        # Get embedding model
        embed_model = get_embedding_model(config.embedding)

        # Get dimension from the model itself if not specified
        if config.embedding.dimensions:
            vector_dimension = config.embedding.dimensions
        else:
            if hasattr(embed_model, 'embed_dim'):
                vector_dimension = embed_model.embed_dim
            elif hasattr(embed_model, 'dimension'):
                vector_dimension = embed_model.dimension
            else:
                test_embedding = embed_model.get_text_embedding("test")
                vector_dimension = len(test_embedding)

        # Get vector store
        mode_value = config.retrieval.mode if isinstance(config.retrieval.mode, str) else config.retrieval.mode.value
        vs_config = create_vector_store_config(
            collection_name=collection_name,
            vector_size=vector_dimension,
            enable_hybrid=(mode_value == "hybrid"),
        )
        vector_store = VectorStoreFactory.get_vector_store(vs_config)

        # Load index from vector store
        index = VectorStoreIndex.from_vector_store(
            vector_store=vector_store,
            embed_model=embed_model,
        )

        return index
