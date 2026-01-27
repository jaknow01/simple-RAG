"""Initial database schema

Revision ID: 001
Revises:
Create Date: 2024-01-27

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Datasets table
    op.create_table(
        "datasets",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("document_count", sa.Integer(), nullable=False, default=0),
        sa.Column("total_size_bytes", sa.Integer(), nullable=False, default=0),
        sa.Column("tags", postgresql.JSON(), nullable=False, default=[]),
        sa.Column("metadata", postgresql.JSON(), nullable=False, default={}),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_datasets_name", "datasets", ["name"])

    # Documents table
    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("filename", sa.String(512), nullable=False),
        sa.Column("document_type", sa.String(50), nullable=False, default="unknown"),
        sa.Column("mime_type", sa.String(255), nullable=True),
        sa.Column("content_hash", sa.String(128), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_path", sa.String(1024), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("parsed_content_path", sa.String(1024), nullable=True),
        sa.Column("metadata", postgresql.JSON(), nullable=False, default={}),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_documents_dataset_id", "documents", ["dataset_id"])
    op.create_index("ix_documents_content_hash", "documents", ["content_hash"])

    # RAG Configs table
    op.create_table(
        "rag_configs",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("chunking_config", postgresql.JSON(), nullable=False),
        sa.Column("embedding_config", postgresql.JSON(), nullable=False),
        sa.Column("retrieval_config", postgresql.JSON(), nullable=False),
        sa.Column("llm_config", postgresql.JSON(), nullable=False),
        sa.Column("is_mutable", sa.Boolean(), nullable=False, default=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_rag_configs_name", "rag_configs", ["name"])

    # Indexes table
    op.create_table(
        "indexes",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("config_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("config_snapshot", postgresql.JSON(), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("chunk_count", sa.Integer(), nullable=False, default=0),
        sa.Column("vector_dimension", sa.Integer(), nullable=True),
        sa.Column("collection_name", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["config_id"], ["rag_configs.id"]),
    )
    op.create_index("ix_indexes_dataset_id", "indexes", ["dataset_id"])
    op.create_index("ix_indexes_collection_name", "indexes", ["collection_name"], unique=True)

    # Jobs table
    op.create_table(
        "jobs",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("job_type", sa.String(50), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, default="pending"),
        sa.Column("target_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("target_type", sa.String(50), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("progress", sa.Integer(), nullable=False, default=0),
        sa.Column("progress_message", sa.String(512), nullable=True),
        sa.Column("result", postgresql.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("error_traceback", sa.Text(), nullable=True),
        sa.Column("parameters", postgresql.JSON(), nullable=False, default={}),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_jobs_status", "jobs", ["status"])
    op.create_index("ix_jobs_target", "jobs", ["target_id", "target_type"])

    # Evaluation Sets table
    op.create_table(
        "evaluation_sets",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("questions", postgresql.JSON(), nullable=False, default=[]),
        sa.Column("metadata", postgresql.JSON(), nullable=False, default={}),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["dataset_id"], ["datasets.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_evaluation_sets_dataset_id", "evaluation_sets", ["dataset_id"])

    # Evaluation Runs table
    op.create_table(
        "evaluation_runs",
        sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("evaluation_set_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("index_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("metrics", postgresql.JSON(), nullable=False, default={}),
        sa.Column("detailed_results", postgresql.JSON(), nullable=False, default=[]),
        sa.Column("index_config_snapshot", postgresql.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["evaluation_set_id"], ["evaluation_sets.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["index_id"], ["indexes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"]),
    )
    op.create_index("ix_evaluation_runs_index_id", "evaluation_runs", ["index_id"])
    op.create_index(
        "ix_evaluation_runs_evaluation_set_id", "evaluation_runs", ["evaluation_set_id"]
    )


def downgrade() -> None:
    op.drop_table("evaluation_runs")
    op.drop_table("evaluation_sets")
    op.drop_table("jobs")
    op.drop_table("indexes")
    op.drop_table("rag_configs")
    op.drop_table("documents")
    op.drop_table("datasets")
