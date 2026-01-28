"""
Readers for structured data sources (CSV, JSON, etc.).

Uses LlamaIndex built-in readers with custom configuration.
"""

import csv
import json
import logging
from io import StringIO
from pathlib import Path
from typing import Any, List

from llama_index.core import Document
from llama_index.core.readers.base import BaseReader

logger = logging.getLogger(__name__)


class CSVReader(BaseReader):
    """
    Reader for CSV files.

    Converts CSV rows into documents with configurable chunking.
    """

    def __init__(
        self,
        concat_rows: bool = True,
        rows_per_chunk: int = 50,
        include_header: bool = True,
    ):
        """
        Initialize CSV reader.

        Args:
            concat_rows: Whether to concatenate multiple rows into chunks
            rows_per_chunk: Number of rows per document if concat_rows is True
            include_header: Whether to include header in each chunk
        """
        self.concat_rows = concat_rows
        self.rows_per_chunk = rows_per_chunk
        self.include_header = include_header

    def load_data(
        self,
        file_path: str | Path,
        extra_info: dict[str, Any] | None = None,
    ) -> List[Document]:
        """Load data from a CSV file."""
        file_path = Path(file_path)

        with open(file_path, "r", encoding="utf-8") as f:
            return self._parse_csv(f.read(), file_path.name, extra_info)

    def load_data_from_string(
        self,
        content: str,
        filename: str = "data.csv",
        extra_info: dict[str, Any] | None = None,
    ) -> List[Document]:
        """Load data from CSV string content."""
        return self._parse_csv(content, filename, extra_info)

    def _parse_csv(
        self,
        content: str,
        filename: str,
        extra_info: dict[str, Any] | None = None,
    ) -> List[Document]:
        """Parse CSV content into documents."""
        documents = []
        base_metadata = extra_info or {}
        base_metadata["source"] = filename
        base_metadata["file_type"] = "csv"

        reader = csv.reader(StringIO(content))
        rows = list(reader)

        if not rows:
            return documents

        header = rows[0]
        data_rows = rows[1:]

        if not self.concat_rows:
            # Create one document per row
            for i, row in enumerate(data_rows):
                row_dict = dict(zip(header, row))
                text = self._row_to_text(header, row)

                doc = Document(
                    text=text,
                    metadata={
                        **base_metadata,
                        "row_index": i,
                        "row_data": row_dict,
                    },
                )
                documents.append(doc)
        else:
            # Concatenate rows into chunks
            for chunk_idx, start in enumerate(
                range(0, len(data_rows), self.rows_per_chunk)
            ):
                chunk_rows = data_rows[start : start + self.rows_per_chunk]

                lines = []
                if self.include_header:
                    lines.append(" | ".join(header))
                    lines.append("-" * 40)

                for row in chunk_rows:
                    lines.append(self._row_to_text(header, row))

                text = "\n".join(lines)

                doc = Document(
                    text=text,
                    metadata={
                        **base_metadata,
                        "chunk_index": chunk_idx,
                        "start_row": start,
                        "end_row": start + len(chunk_rows),
                    },
                )
                documents.append(doc)

        logger.info(f"Parsed CSV {filename}: {len(documents)} documents")
        return documents

    @staticmethod
    def _row_to_text(header: list[str], row: list[str]) -> str:
        """Convert a CSV row to readable text."""
        parts = []
        for h, v in zip(header, row):
            if v:
                parts.append(f"{h}: {v}")
        return " | ".join(parts)


class JSONReader(BaseReader):
    """
    Reader for JSON and JSONL files.

    Handles nested JSON structures and converts to documents.
    """

    def __init__(
        self,
        is_jsonl: bool = False,
        text_fields: list[str] | None = None,
        max_depth: int = 3,
    ):
        """
        Initialize JSON reader.

        Args:
            is_jsonl: Whether the file is JSONL format
            text_fields: Specific fields to extract as text
            max_depth: Maximum depth for nested JSON flattening
        """
        self.is_jsonl = is_jsonl
        self.text_fields = text_fields
        self.max_depth = max_depth

    def load_data(
        self,
        file_path: str | Path,
        extra_info: dict[str, Any] | None = None,
    ) -> List[Document]:
        """Load data from a JSON/JSONL file."""
        file_path = Path(file_path)

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        return self.load_data_from_string(content, file_path.name, extra_info)

    def load_data_from_string(
        self,
        content: str,
        filename: str = "data.json",
        extra_info: dict[str, Any] | None = None,
    ) -> List[Document]:
        """Load data from JSON string content."""
        documents = []
        base_metadata = extra_info or {}
        base_metadata["source"] = filename

        if self.is_jsonl or filename.endswith(".jsonl"):
            # Parse JSONL (one JSON object per line)
            for i, line in enumerate(content.strip().split("\n")):
                if line.strip():
                    try:
                        obj = json.loads(line)
                        doc = self._object_to_document(
                            obj, i, {**base_metadata, "file_type": "jsonl"}
                        )
                        documents.append(doc)
                    except json.JSONDecodeError:
                        logger.warning(f"Failed to parse line {i}: {line[:50]}...")
        else:
            # Parse JSON
            try:
                data = json.loads(content)
                base_metadata["file_type"] = "json"

                if isinstance(data, list):
                    for i, obj in enumerate(data):
                        doc = self._object_to_document(obj, i, base_metadata)
                        documents.append(doc)
                else:
                    doc = self._object_to_document(data, 0, base_metadata)
                    documents.append(doc)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON: {e}")
                raise

        logger.info(f"Parsed JSON {filename}: {len(documents)} documents")
        return documents

    def _object_to_document(
        self,
        obj: dict[str, Any],
        index: int,
        base_metadata: dict[str, Any],
    ) -> Document:
        """Convert a JSON object to a Document."""
        # Extract text
        if self.text_fields:
            text_parts = []
            for field in self.text_fields:
                value = self._get_nested_value(obj, field)
                if value:
                    text_parts.append(f"{field}: {value}")
            text = "\n".join(text_parts)
        else:
            text = self._flatten_json(obj)

        metadata = {
            **base_metadata,
            "item_index": index,
        }

        return Document(text=text, metadata=metadata)

    def _get_nested_value(self, obj: dict, path: str) -> Any:
        """Get a value from nested dict using dot notation."""
        keys = path.split(".")
        value = obj
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return None
        return value

    def _flatten_json(self, obj: Any, prefix: str = "", depth: int = 0) -> str:
        """Flatten a JSON object to readable text."""
        if depth > self.max_depth:
            return str(obj)

        if isinstance(obj, dict):
            parts = []
            for key, value in obj.items():
                new_prefix = f"{prefix}.{key}" if prefix else key
                parts.append(self._flatten_json(value, new_prefix, depth + 1))
            return "\n".join(parts)
        elif isinstance(obj, list):
            parts = []
            for i, item in enumerate(obj[:10]):  # Limit list items
                parts.append(self._flatten_json(item, f"{prefix}[{i}]", depth + 1))
            if len(obj) > 10:
                parts.append(f"{prefix}: ... ({len(obj)} items total)")
            return "\n".join(parts)
        else:
            return f"{prefix}: {obj}" if prefix else str(obj)


class StructuredDataReader(BaseReader):
    """
    Generic reader that auto-detects structured data format.
    """

    def __init__(self, **kwargs: Any):
        """Initialize with optional reader-specific kwargs."""
        self.kwargs = kwargs

    def load_data(
        self,
        file_path: str | Path,
        extra_info: dict[str, Any] | None = None,
    ) -> List[Document]:
        """Load data, auto-detecting format from file extension."""
        file_path = Path(file_path)
        suffix = file_path.suffix.lower()

        if suffix == ".csv":
            reader = CSVReader(**self.kwargs)
        elif suffix == ".json":
            reader = JSONReader(**self.kwargs)
        elif suffix == ".jsonl":
            reader = JSONReader(is_jsonl=True, **self.kwargs)
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

        return reader.load_data(file_path, extra_info)
