"""
Qdrant vector store provider implementation.

Supports both dense and hybrid (dense + sparse) search.
"""

import logging
from typing import Any

from llama_index.core.vector_stores.types import VectorStore
from llama_index.vector_stores.qdrant import QdrantVectorStore as LlamaQdrantStore
from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import UnexpectedResponse

from apps.api.app.core.config import get_settings
from .base import VectorStoreConfig, VectorStoreProvider

logger = logging.getLogger(__name__)


class QdrantVectorStore(VectorStoreProvider):
    """Qdrant vector store provider with hybrid search support."""

    def __init__(self, client: QdrantClient | None = None):
        """
        Initialize Qdrant provider.

        Args:
            client: Optional pre-configured Qdrant client
        """
        self._client = client
        self._settings = get_settings()

    @property
    def client(self) -> QdrantClient:
        """Get or create the Qdrant client."""
        if self._client is None:
            self._client = QdrantClient(
                host=self._settings.qdrant_host,
                port=self._settings.qdrant_http_port,
                api_key=self._settings.qdrant_api_key,
                prefer_grpc=False,  # Use HTTP for better error messages
            )
        return self._client

    def get_vector_store(self, config: VectorStoreConfig) -> VectorStore:
        """
        Get a LlamaIndex Qdrant vector store instance.

        Args:
            config: Vector store configuration

        Returns:
            LlamaIndex QdrantVectorStore instance
        """
        logger.info(
            f"get_vector_store called: collection={config.collection_name}, "
            f"enable_sparse={config.enable_sparse}, "
            f"dense_vector_name={config.dense_vector_name}, "
            f"sparse_vector_name={config.sparse_vector_name}"
        )

        kwargs: dict[str, Any] = {
            "collection_name": config.collection_name,
            "client": self.client,
            "dense_vector_name": config.dense_vector_name,
            "enable_hybrid": False,  # Explicitly disable hybrid by default
            "sparse_config": None,  # Explicitly disable sparse config
            "sparse_vector_name": None,  # CRITICAL: Explicitly set to None in dense mode
        }

        # Configure for hybrid search if enabled
        if config.enable_sparse:
            kwargs["enable_hybrid"] = True
            kwargs["sparse_vector_name"] = config.sparse_vector_name
            kwargs["sparse_doc_fn"] = self._default_sparse_fn
            kwargs["sparse_query_fn"] = self._default_sparse_fn
            # Remove sparse_config=None when enabling hybrid
            kwargs.pop("sparse_config", None)

        logger.info(
            f"Creating Qdrant vector store for collection: {config.collection_name}, "
            f"kwargs keys: {list(kwargs.keys())}, enable_hybrid: {kwargs.get('enable_hybrid', 'NOT_SET')}"
        )

        # Create the vector store
        vector_store = LlamaQdrantStore(**kwargs)

        # Wrap the add method with logging using a proper wrapper approach
        from functools import wraps
        original_add = vector_store.add

        @wraps(original_add)
        def logged_add(nodes, *args, **add_kwargs):
            logger.info(f"DEBUG: add() called with {len(nodes)} nodes")
            logger.info(f"DEBUG: vector_store.dense_vector_name = {repr(vector_store.dense_vector_name)}")
            logger.info(f"DEBUG: vector_store.sparse_vector_name = {repr(vector_store.sparse_vector_name)}")
            logger.info(f"DEBUG: vector_store.enable_hybrid = {vector_store.enable_hybrid}")

            if nodes:
                first_node = nodes[0]
                embedding = first_node.get_embedding() if hasattr(first_node, 'get_embedding') else None
                logger.info(f"DEBUG: First node embedding type: {type(embedding)}, len: {len(embedding) if embedding else 0}")
                if embedding and len(embedding) > 0:
                    logger.info(f"DEBUG: First node embedding preview: {embedding[:5]}")

                    # Manually build what _build_points would create to see the structure
                    test_vector_dict = {vector_store.dense_vector_name: embedding}
                    logger.info(f"DEBUG: Test vector dict keys: {list(test_vector_dict.keys())}")
                    logger.info(f"DEBUG: Test vector dict['{vector_store.dense_vector_name}'] len: {len(test_vector_dict[vector_store.dense_vector_name])}")
                else:
                    logger.error(f"DEBUG: First node has NO or EMPTY embedding!")

            # Call original and catch the result
            try:
                result = original_add(nodes, *args, **add_kwargs)
                logger.info(f"DEBUG: add() completed successfully")
                return result
            except Exception as e:
                logger.error(f"DEBUG: add() failed with error: {type(e).__name__}: {str(e)[:200]}")
                raise

        # Use object.__setattr__ to bypass Pydantic's field validation
        object.__setattr__(vector_store, 'add', logged_add)
        return vector_store

    async def create_collection(
        self,
        config: VectorStoreConfig,
        recreate: bool = False,
    ) -> None:
        """
        Create a Qdrant collection.

        Args:
            config: Vector store configuration
            recreate: Whether to drop and recreate if exists
        """
        collection_name = config.collection_name

        # Check if exists
        exists = await self.collection_exists(config)

        if exists:
            if recreate:
                logger.info(f"Dropping existing collection: {collection_name}")
                self.client.delete_collection(collection_name)
            else:
                logger.info(f"Collection already exists: {collection_name}")
                return

        # Build vectors config
        vectors_config: dict[str, models.VectorParams] = {
            config.dense_vector_name: models.VectorParams(
                size=config.vector_size,
                distance=self._get_distance_metric(config.distance_metric),
            )
        }

        # Build sparse vectors config if enabled
        sparse_vectors_config: dict[str, models.SparseVectorParams] | None = None
        if config.enable_sparse:
            sparse_vectors_config = {
                config.sparse_vector_name: models.SparseVectorParams(
                    modifier=models.Modifier.IDF,
                )
            }

        logger.info(f"Creating Qdrant collection: {collection_name}")
        self.client.create_collection(
            collection_name=collection_name,
            vectors_config=vectors_config,
            sparse_vectors_config=sparse_vectors_config,
        )
        
        # Verify collection was created
        import asyncio
        await asyncio.sleep(0.1)  # Brief delay for Qdrant to register
        if not await self.collection_exists(config):
            raise RuntimeError(f"Failed to create collection: {collection_name}")
        
        logger.info(f"Successfully created collection: {collection_name}")

    async def delete_collection(self, config: VectorStoreConfig) -> None:
        """Delete a Qdrant collection."""
        try:
            self.client.delete_collection(config.collection_name)
            logger.info(f"Deleted collection: {config.collection_name}")
        except UnexpectedResponse:
            logger.warning(f"Collection not found: {config.collection_name}")

    async def collection_exists(self, config: VectorStoreConfig) -> bool:
        """Check if a Qdrant collection exists."""
        try:
            self.client.get_collection(config.collection_name)
            return True
        except (UnexpectedResponse, Exception):
            # Catch both HTTP and gRPC errors
            return False

    async def get_collection_stats(
        self, config: VectorStoreConfig
    ) -> dict[str, Any]:
        """Get Qdrant collection statistics."""
        try:
            info = self.client.get_collection(config.collection_name)
            return {
                "collection_name": config.collection_name,
                "points_count": info.points_count,
                "vectors_count": info.vectors_count,
                "indexed_vectors_count": info.indexed_vectors_count,
                "status": info.status.value if info.status else "unknown",
            }
        except UnexpectedResponse:
            return {
                "collection_name": config.collection_name,
                "error": "Collection not found",
            }

    def _get_distance_metric(self, metric: str) -> models.Distance:
        """Convert distance metric string to Qdrant enum."""
        mapping = {
            "cosine": models.Distance.COSINE,
            "euclidean": models.Distance.EUCLID,
            "dot_product": models.Distance.DOT,
            "dot": models.Distance.DOT,
        }
        return mapping.get(metric.lower(), models.Distance.COSINE)

    @staticmethod
    def _default_sparse_fn(text: str | list[str]) -> tuple[list[list[int]], list[list[float]]]:
        """
        Default sparse vector function using simple term frequency.

        IMPORTANT: LlamaIndex's QdrantVectorStore expects this function to ALWAYS
        return batch format: (List[List[int]], List[List[float]]), even for single strings.

        For production, consider using a proper BM25 implementation.

        Args:
            text: Either a string or list of strings to convert to sparse vector(s)

        Returns:
            ALWAYS returns batch format: (batch_indices, batch_values) where:
            - batch_indices is list[list[int]]
            - batch_values is list[list[float]]
        """
        from collections import Counter
        import re

        def process_single_text(single_text: str) -> tuple[list[int], list[float]]:
            """Process a single text string into sparse vector."""
            # Convert to string if needed
            if not isinstance(single_text, str):
                single_text = str(single_text) if single_text else ""

            # Tokenize
            tokens = re.findall(r"\w+", single_text.lower())
            if not tokens:
                logger.debug(f"No tokens found in text (length: {len(single_text)})")
                return [], []

            # Count term frequencies
            term_counts = Counter(tokens)

            # Create vocabulary mapping (hash-based for simplicity)
            # Use a dict to merge duplicate indices (hash collisions)
            index_to_value = {}

            for term, count in term_counts.items():
                # Use hash as index (bounded to reasonable range)
                idx = hash(term) % 30000
                # TF value (could be improved with TF-IDF)
                tf_value = float(count) / len(tokens)

                # If index already exists (hash collision), sum the values
                if idx in index_to_value:
                    index_to_value[idx] += tf_value
                else:
                    index_to_value[idx] = tf_value

            # Convert to sorted lists (Qdrant requires sorted indices)
            sorted_items = sorted(index_to_value.items())
            indices = [idx for idx, _ in sorted_items]
            values = [val for _, val in sorted_items]

            return indices, values

        # Convert single string to list for uniform processing
        texts_to_process = text if isinstance(text, list) else [text]

        logger.debug(f"Processing {len(texts_to_process)} text(s) for sparse vectors")

        # Process all texts
        batch_indices = []
        batch_values = []
        for i, single_text in enumerate(texts_to_process):
            indices, values = process_single_text(single_text)

            # Check for duplicates
            if len(indices) != len(set(indices)):
                logger.warning(
                    f"Sparse vector has duplicate indices! "
                    f"Total indices: {len(indices)}, Unique: {len(set(indices))}, "
                    f"Duplicates: {len(indices) - len(set(indices))}"
                )

            batch_indices.append(indices)
            batch_values.append(values)
            if i == 0:  # Log first item
                logger.debug(
                    f"First text: {len(indices)} unique terms, "
                    f"text preview: {single_text[:80] if single_text else 'EMPTY'}"
                )

        logger.debug(f"Sparse vectors generated: {len(batch_indices)} vectors in batch")
        # ALWAYS return batch format (List[List[int]], List[List[float]])
        return batch_indices, batch_values


def get_qdrant_provider(client: QdrantClient | None = None) -> QdrantVectorStore:
    """Get a Qdrant vector store provider."""
    return QdrantVectorStore(client)
