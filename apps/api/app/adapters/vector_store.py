"""Qdrant vector store adapter for RAG operations."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import UnexpectedResponse

from apps.api.app.core.config import get_settings


@dataclass
class VectorDocument:
    """A document with its vector representation."""

    id: str
    text: str
    vector: list[float]
    metadata: dict[str, Any]
    sparse_vector: dict[str, Any] | None = None  # For hybrid search


@dataclass
class SearchResult:
    """A search result from the vector store."""

    id: str
    text: str
    score: float
    metadata: dict[str, Any]


class VectorStoreAdapter(ABC):
    """Abstract interface for vector store operations."""

    @abstractmethod
    async def create_collection(
        self,
        collection_name: str,
        vector_size: int,
        enable_sparse: bool = False,
    ) -> None:
        """Create a new collection."""
        pass

    @abstractmethod
    async def delete_collection(self, collection_name: str) -> None:
        """Delete a collection."""
        pass

    @abstractmethod
    async def collection_exists(self, collection_name: str) -> bool:
        """Check if a collection exists."""
        pass

    @abstractmethod
    async def upsert_documents(
        self,
        collection_name: str,
        documents: list[VectorDocument],
    ) -> int:
        """Insert or update documents in a collection."""
        pass

    @abstractmethod
    async def search(
        self,
        collection_name: str,
        query_vector: list[float],
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """Search for similar documents."""
        pass

    @abstractmethod
    async def hybrid_search(
        self,
        collection_name: str,
        dense_vector: list[float],
        sparse_vector: dict[str, Any],
        top_k: int = 5,
        alpha: float = 0.5,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """Hybrid search combining dense and sparse vectors."""
        pass

    @abstractmethod
    async def delete_by_ids(
        self, collection_name: str, ids: list[str]
    ) -> int:
        """Delete documents by their IDs."""
        pass

    @abstractmethod
    async def get_collection_info(self, collection_name: str) -> dict[str, Any]:
        """Get collection statistics and info."""
        pass


class QdrantAdapter(VectorStoreAdapter):
    """Qdrant implementation of the vector store adapter."""

    def __init__(self, client: QdrantClient | None = None) -> None:
        """Initialize the Qdrant adapter."""
        if client is not None:
            self._client = client
        else:
            settings = get_settings()
            self._client = QdrantClient(
                host=settings.qdrant_host,
                port=settings.qdrant_http_port,
                api_key=settings.qdrant_api_key,
                prefer_grpc=settings.qdrant_prefer_grpc,
            )

    @property
    def client(self) -> QdrantClient:
        """Get the Qdrant client."""
        return self._client

    async def create_collection(
        self,
        collection_name: str,
        vector_size: int,
        enable_sparse: bool = False,
    ) -> None:
        """Create a new Qdrant collection."""
        vectors_config: dict[str, models.VectorParams] = {
            "dense": models.VectorParams(
                size=vector_size,
                distance=models.Distance.COSINE,
            )
        }

        sparse_vectors_config: dict[str, models.SparseVectorParams] | None = None
        if enable_sparse:
            sparse_vectors_config = {
                "sparse": models.SparseVectorParams(
                    modifier=models.Modifier.IDF,
                )
            }

        self._client.create_collection(
            collection_name=collection_name,
            vectors_config=vectors_config,
            sparse_vectors_config=sparse_vectors_config,
        )

    async def delete_collection(self, collection_name: str) -> None:
        """Delete a Qdrant collection."""
        try:
            self._client.delete_collection(collection_name=collection_name)
        except UnexpectedResponse:
            # Collection doesn't exist, ignore
            pass

    async def collection_exists(self, collection_name: str) -> bool:
        """Check if a collection exists in Qdrant."""
        try:
            self._client.get_collection(collection_name=collection_name)
            return True
        except UnexpectedResponse:
            return False

    async def upsert_documents(
        self,
        collection_name: str,
        documents: list[VectorDocument],
    ) -> int:
        """Insert or update documents in Qdrant."""
        if not documents:
            return 0

        points = []
        for doc in documents:
            vectors: dict[str, Any] = {"dense": doc.vector}
            if doc.sparse_vector is not None:
                vectors["sparse"] = models.SparseVector(
                    indices=doc.sparse_vector.get("indices", []),
                    values=doc.sparse_vector.get("values", []),
                )

            payload = {
                "text": doc.text,
                **doc.metadata,
            }

            points.append(
                models.PointStruct(
                    id=doc.id,
                    vector=vectors,
                    payload=payload,
                )
            )

        self._client.upsert(
            collection_name=collection_name,
            points=points,
        )

        return len(points)

    async def search(
        self,
        collection_name: str,
        query_vector: list[float],
        top_k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """Search for similar documents using dense vectors."""
        query_filter = self._build_filter(filters) if filters else None

        results = self._client.search(
            collection_name=collection_name,
            query_vector=models.NamedVector(name="dense", vector=query_vector),
            limit=top_k,
            query_filter=query_filter,
            with_payload=True,
        )

        return [
            SearchResult(
                id=str(result.id),
                text=result.payload.get("text", "") if result.payload else "",
                score=result.score,
                metadata={
                    k: v
                    for k, v in (result.payload or {}).items()
                    if k != "text"
                },
            )
            for result in results
        ]

    async def hybrid_search(
        self,
        collection_name: str,
        dense_vector: list[float],
        sparse_vector: dict[str, Any],
        top_k: int = 5,
        alpha: float = 0.5,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """Hybrid search using Reciprocal Rank Fusion (RRF)."""
        query_filter = self._build_filter(filters) if filters else None

        # Perform hybrid search using Qdrant's prefetch
        results = self._client.query_points(
            collection_name=collection_name,
            prefetch=[
                models.Prefetch(
                    query=models.NamedVector(name="dense", vector=dense_vector),
                    limit=top_k * 2,
                ),
                models.Prefetch(
                    query=models.NamedSparseVector(
                        name="sparse",
                        vector=models.SparseVector(
                            indices=sparse_vector.get("indices", []),
                            values=sparse_vector.get("values", []),
                        ),
                    ),
                    limit=top_k * 2,
                ),
            ],
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            limit=top_k,
            query_filter=query_filter,
            with_payload=True,
        )

        return [
            SearchResult(
                id=str(point.id),
                text=point.payload.get("text", "") if point.payload else "",
                score=point.score if point.score is not None else 0.0,
                metadata={
                    k: v
                    for k, v in (point.payload or {}).items()
                    if k != "text"
                },
            )
            for point in results.points
        ]

    async def delete_by_ids(
        self, collection_name: str, ids: list[str]
    ) -> int:
        """Delete documents by their IDs."""
        if not ids:
            return 0

        self._client.delete(
            collection_name=collection_name,
            points_selector=models.PointIdsList(points=ids),
        )

        return len(ids)

    async def get_collection_info(self, collection_name: str) -> dict[str, Any]:
        """Get collection statistics and info."""
        try:
            info = self._client.get_collection(collection_name=collection_name)
            return {
                "name": collection_name,
                "points_count": info.points_count,
                "vectors_count": info.vectors_count,
                "indexed_vectors_count": info.indexed_vectors_count,
                "status": info.status.value if info.status else "unknown",
                "optimizer_status": (
                    info.optimizer_status.status.value
                    if info.optimizer_status and info.optimizer_status.status
                    else "unknown"
                ),
            }
        except UnexpectedResponse:
            return {"name": collection_name, "error": "Collection not found"}

    def _build_filter(
        self, filters: dict[str, Any]
    ) -> models.Filter:
        """Build a Qdrant filter from a dictionary."""
        conditions = []

        for key, value in filters.items():
            if isinstance(value, list):
                # Match any value in the list
                conditions.append(
                    models.FieldCondition(
                        key=key,
                        match=models.MatchAny(any=value),
                    )
                )
            elif isinstance(value, dict):
                # Handle range filters
                if "gte" in value or "lte" in value:
                    conditions.append(
                        models.FieldCondition(
                            key=key,
                            range=models.Range(
                                gte=value.get("gte"),
                                lte=value.get("lte"),
                            ),
                        )
                    )
            else:
                # Exact match
                conditions.append(
                    models.FieldCondition(
                        key=key,
                        match=models.MatchValue(value=value),
                    )
                )

        return models.Filter(must=conditions)


def get_vector_store() -> QdrantAdapter:
    """Get the default vector store adapter."""
    return QdrantAdapter()
