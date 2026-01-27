# Database persistence layer
"""Database persistence layer with async SQLAlchemy."""

from .database import Database, get_db, get_session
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
from .repository import (
    BaseRepository,
    DatasetRepository,
    DocumentRepository,
    EvaluationRunRepository,
    EvaluationSetRepository,
    IndexRepository,
    JobRepository,
    RAGConfigRepository,
)

__all__ = [
    # Database
    "Database",
    "get_db",
    "get_session",
    # Base
    "Base",
    # Models
    "DatasetModel",
    "DocumentModel",
    "EvaluationRunModel",
    "EvaluationSetModel",
    "IndexModel",
    "JobModel",
    "RAGConfigModel",
    # Repositories
    "BaseRepository",
    "DatasetRepository",
    "DocumentRepository",
    "EvaluationRunRepository",
    "EvaluationSetRepository",
    "IndexRepository",
    "JobRepository",
    "RAGConfigRepository",
]
