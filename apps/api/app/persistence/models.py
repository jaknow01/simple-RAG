"""SQLAlchemy ORM models for database tables."""

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all ORM models."""

    pass


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime, onupdate=datetime.utcnow, nullable=True
    )


class DatasetModel(Base, TimestampMixin):
    """Dataset database model."""

    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    document_count: Mapped[int] = mapped_column(Integer, default=0)
    total_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    # Relationships
    documents: Mapped[list["DocumentModel"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    indexes: Mapped[list["IndexModel"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )
    evaluation_sets: Mapped[list["EvaluationSetModel"]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )


class DocumentModel(Base, TimestampMixin):
    """Document database model."""

    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    dataset_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    document_type: Mapped[str] = mapped_column(String(50), default="unknown")
    mime_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    storage_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsed_content_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    # Relationships
    dataset: Mapped["DatasetModel"] = relationship(back_populates="documents")


class RAGConfigModel(Base, TimestampMixin):
    """RAG Configuration database model."""

    __tablename__ = "rag_configs"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Store full config as JSON for flexibility
    chunking: Mapped[dict] = mapped_column("chunking_config", JSON, nullable=False)
    embedding: Mapped[dict] = mapped_column("embedding_config", JSON, nullable=False)
    retrieval: Mapped[dict] = mapped_column("retrieval_config", JSON, nullable=False)
    llm: Mapped[dict] = mapped_column("llm_config", JSON, nullable=False)

    is_mutable: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    indexes: Mapped[list["IndexModel"]] = relationship(back_populates="config")


class IndexModel(Base, TimestampMixin):
    """Index database model."""

    __tablename__ = "indexes"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    dataset_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    config_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("rag_configs.id"), nullable=False
    )

    # Frozen config snapshot
    config_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)

    status: Mapped[str] = mapped_column(String(50), default="pending")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    vector_dimension: Mapped[int | None] = mapped_column(Integer, nullable=True)
    collection_name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Relationships
    dataset: Mapped["DatasetModel"] = relationship(back_populates="indexes")
    config: Mapped["RAGConfigModel"] = relationship(back_populates="indexes")


class JobModel(Base, TimestampMixin):
    """Job/Run database model."""

    __tablename__ = "jobs"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    job_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending")

    target_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False)
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)

    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    progress: Mapped[int] = mapped_column(Integer, default=0)
    progress_message: Mapped[str | None] = mapped_column(String(512), nullable=True)

    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_traceback: Mapped[str | None] = mapped_column(Text, nullable=True)

    parameters: Mapped[dict] = mapped_column(JSON, default=dict)


class EvaluationSetModel(Base, TimestampMixin):
    """Evaluation Set database model."""

    __tablename__ = "evaluation_sets"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    dataset_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    questions: Mapped[list] = mapped_column(JSON, default=list)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    # Relationships
    dataset: Mapped["DatasetModel"] = relationship(back_populates="evaluation_sets")


class EvaluationRunModel(Base, TimestampMixin):
    """Evaluation Run database model."""

    __tablename__ = "evaluation_runs"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    evaluation_set_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("evaluation_sets.id", ondelete="CASCADE"),
        nullable=False,
    )
    index_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("indexes.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("jobs.id"), nullable=True
    )

    # Metrics stored as JSON
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    detailed_results: Mapped[list] = mapped_column(JSON, default=list)
    index_config_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
