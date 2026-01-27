"""Repository pattern implementations for database access."""

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar
from uuid import UUID

from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from .models import (
    Base,
    DatasetModel,
    DocumentModel,
    EvaluationRunModel,
    EvaluationSetModel,
    IndexModel,
    JobModel,
    RAGConfigModel,
)

T = TypeVar("T", bound=Base)


class BaseRepository(ABC, Generic[T]):
    """Abstract base repository with common CRUD operations."""

    model: type[T]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, id: UUID | str) -> T | None:
        """Get an entity by ID."""
        id_str = str(id)
        result = await self.session.execute(
            select(self.model).where(self.model.id == id_str)
        )
        return result.scalar_one_or_none()

    async def get_all(
        self, skip: int = 0, limit: int = 100
    ) -> list[T]:
        """Get all entities with pagination."""
        result = await self.session.execute(
            select(self.model).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def create(self, **kwargs: Any) -> T:
        """Create a new entity."""
        # Convert UUID to string if needed
        for key, value in kwargs.items():
            if isinstance(value, UUID):
                kwargs[key] = str(value)

        entity = self.model(**kwargs)
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def update(self, id: UUID | str, **kwargs: Any) -> T | None:
        """Update an entity by ID."""
        id_str = str(id)
        # Convert UUID values to strings
        for key, value in kwargs.items():
            if isinstance(value, UUID):
                kwargs[key] = str(value)

        await self.session.execute(
            update(self.model).where(self.model.id == id_str).values(**kwargs)
        )
        return await self.get_by_id(id_str)

    async def delete(self, id: UUID | str) -> bool:
        """Delete an entity by ID."""
        id_str = str(id)
        result = await self.session.execute(
            delete(self.model).where(self.model.id == id_str)
        )
        return result.rowcount > 0

    async def exists(self, id: UUID | str) -> bool:
        """Check if an entity exists."""
        entity = await self.get_by_id(id)
        return entity is not None


class DatasetRepository(BaseRepository[DatasetModel]):
    """Repository for Dataset entities."""

    model = DatasetModel

    async def get_by_name(self, name: str) -> DatasetModel | None:
        """Get a dataset by name."""
        result = await self.session.execute(
            select(self.model).where(self.model.name == name)
        )
        return result.scalar_one_or_none()

    async def update_document_stats(
        self, dataset_id: UUID | str, doc_count: int, total_size: int
    ) -> None:
        """Update document count and total size for a dataset."""
        await self.update(
            dataset_id,
            document_count=doc_count,
            total_size_bytes=total_size,
        )


class DocumentRepository(BaseRepository[DocumentModel]):
    """Repository for Document entities."""

    model = DocumentModel

    async def get_by_dataset(
        self, dataset_id: UUID | str, skip: int = 0, limit: int = 100
    ) -> list[DocumentModel]:
        """Get all documents for a dataset."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.dataset_id == str(dataset_id))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_hash(
        self, dataset_id: UUID | str, content_hash: str
    ) -> DocumentModel | None:
        """Get a document by content hash within a dataset."""
        result = await self.session.execute(
            select(self.model).where(
                self.model.dataset_id == str(dataset_id),
                self.model.content_hash == content_hash,
            )
        )
        return result.scalar_one_or_none()

    async def count_by_dataset(self, dataset_id: UUID | str) -> int:
        """Count documents in a dataset."""
        from sqlalchemy import func

        result = await self.session.execute(
            select(func.count(self.model.id)).where(
                self.model.dataset_id == str(dataset_id)
            )
        )
        return result.scalar_one() or 0


class RAGConfigRepository(BaseRepository[RAGConfigModel]):
    """Repository for RAG Configuration entities."""

    model = RAGConfigModel

    async def get_by_name(self, name: str) -> RAGConfigModel | None:
        """Get a config by name."""
        result = await self.session.execute(
            select(self.model).where(self.model.name == name)
        )
        return result.scalar_one_or_none()

    async def mark_immutable(self, config_id: UUID | str) -> None:
        """Mark a config as immutable (used in an index)."""
        await self.update(config_id, is_mutable=False)


class IndexRepository(BaseRepository[IndexModel]):
    """Repository for Index entities."""

    model = IndexModel

    async def get_by_dataset(
        self, dataset_id: UUID | str, skip: int = 0, limit: int = 100
    ) -> list[IndexModel]:
        """Get all indexes for a dataset."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.dataset_id == str(dataset_id))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_collection_name(self, collection_name: str) -> IndexModel | None:
        """Get an index by its vector store collection name."""
        result = await self.session.execute(
            select(self.model).where(self.model.collection_name == collection_name)
        )
        return result.scalar_one_or_none()

    async def update_status(
        self,
        index_id: UUID | str,
        status: str,
        error_message: str | None = None,
        chunk_count: int | None = None,
    ) -> None:
        """Update index build status."""
        update_data: dict[str, Any] = {"status": status}
        if error_message is not None:
            update_data["error_message"] = error_message
        if chunk_count is not None:
            update_data["chunk_count"] = chunk_count
        await self.update(index_id, **update_data)


class JobRepository(BaseRepository[JobModel]):
    """Repository for Job entities."""

    model = JobModel

    async def get_by_target(
        self, target_id: UUID | str, target_type: str
    ) -> list[JobModel]:
        """Get all jobs for a target entity."""
        result = await self.session.execute(
            select(self.model).where(
                self.model.target_id == str(target_id),
                self.model.target_type == target_type,
            )
        )
        return list(result.scalars().all())

    async def get_pending_jobs(self, job_type: str | None = None) -> list[JobModel]:
        """Get all pending jobs, optionally filtered by type."""
        query = select(self.model).where(self.model.status == "pending")
        if job_type:
            query = query.where(self.model.job_type == job_type)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_running_jobs(self) -> list[JobModel]:
        """Get all currently running jobs."""
        result = await self.session.execute(
            select(self.model).where(self.model.status == "running")
        )
        return list(result.scalars().all())


class EvaluationSetRepository(BaseRepository[EvaluationSetModel]):
    """Repository for Evaluation Set entities."""

    model = EvaluationSetModel

    async def get_by_dataset(
        self, dataset_id: UUID | str, skip: int = 0, limit: int = 100
    ) -> list[EvaluationSetModel]:
        """Get all evaluation sets for a dataset."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.dataset_id == str(dataset_id))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())


class EvaluationRunRepository(BaseRepository[EvaluationRunModel]):
    """Repository for Evaluation Run entities."""

    model = EvaluationRunModel

    async def get_by_index(
        self, index_id: UUID | str, skip: int = 0, limit: int = 100
    ) -> list[EvaluationRunModel]:
        """Get all evaluation runs for an index."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.index_id == str(index_id))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_evaluation_set(
        self, eval_set_id: UUID | str, skip: int = 0, limit: int = 100
    ) -> list[EvaluationRunModel]:
        """Get all runs for an evaluation set."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.evaluation_set_id == str(eval_set_id))
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())
