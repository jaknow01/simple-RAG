"""
Reader for loading pre-parsed document content.

This reader loads documents that have already been parsed by the parser-service
and cached to disk, avoiding expensive re-parsing.
"""

import json
import logging
from pathlib import Path
from typing import Any, List

from llama_index.core import Document
from llama_index.core.readers.base import BaseReader

logger = logging.getLogger(__name__)


class ParsedContentReader(BaseReader):
    """
    Reader for loading pre-parsed document content from disk.

    This reader is used when documents have already been parsed
    and their chunks saved to disk, avoiding the need to re-parse
    through the parser-service.
    """

    def load_data(
        self,
        file_path: str | Path,
        extra_info: dict[str, Any] | None = None,
    ) -> List[Document]:
        """
        Load pre-parsed content from a JSON file.

        Args:
            file_path: Path to the parsed content JSON file
            extra_info: Additional metadata to include in documents

        Returns:
            List of LlamaIndex Document objects
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Parsed content file not found: {file_path}")

        # Load parsed content
        with open(file_path, "r", encoding="utf-8") as f:
            parsed_data = json.load(f)

        # Extract chunks
        chunks = parsed_data.get("chunks", [])
        if not chunks:
            logger.warning(f"No chunks found in parsed content: {file_path}")
            return []

        # Convert to Document objects
        documents = []
        base_metadata = extra_info or {}
        # Only set source if not already provided in extra_info
        # extra_info["source"] contains the original filename without UUID prefix
        if "source" not in base_metadata:
            base_metadata["source"] = parsed_data.get("filename", "unknown")
        base_metadata["document_id"] = parsed_data.get("document_id", "unknown")
        base_metadata["page_count"] = parsed_data.get("page_count", 0)
        base_metadata["loaded_from_cache"] = True

        for chunk in chunks:
            text = chunk.get("text", "")
            chunk_meta = chunk.get("metadata", {})

            # Skip chunks with empty or whitespace-only text
            if not text or not text.strip():
                logger.debug(f"Skipping empty chunk at index {chunk_meta.get('chunk_index', 0)}")
                continue

            metadata = {
                **base_metadata,
                "chunk_index": chunk_meta.get("chunk_index", 0),
                "chunk_type": chunk_meta.get("chunk_type", "text"),
                "token_count": chunk_meta.get("token_count", 0),
            }

            if chunk_meta.get("page_number") is not None:
                metadata["page_number"] = chunk_meta["page_number"]

            if chunk_meta.get("position") is not None:
                metadata["position"] = chunk_meta["position"]

            doc = Document(
                text=text,
                metadata=metadata,
                id_=f"{base_metadata['document_id']}_chunk_{chunk_meta.get('chunk_index', 0)}",
            )
            documents.append(doc)

        logger.info(
            f"Loaded {len(documents)} documents from cached parsed content: {file_path}"
        )

        return documents


def save_parsed_content(
    parsed_result: Any,
    output_path: str | Path,
) -> None:
    """
    Save parsed content to disk for future reuse.

    Args:
        parsed_result: ParseResult object from parser adapter
        output_path: Path where to save the parsed content JSON
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Convert ParseResult to JSON-serializable format
    data = {
        "document_id": parsed_result.document_id,
        "success": parsed_result.success,
        "filename": parsed_result.metadata.get("filename", "unknown"),
        "page_count": parsed_result.page_count,
        "total_chunks": parsed_result.total_chunks,
        "chunks": [
            {
                "text": chunk.text,
                "metadata": {
                    "page_number": chunk.metadata.page_number,
                    "chunk_index": chunk.metadata.chunk_index,
                    "chunk_type": chunk.metadata.chunk_type,
                    "position": chunk.metadata.position,
                    "token_count": chunk.metadata.token_count,
                },
            }
            for chunk in parsed_result.chunks
        ],
        "metadata": parsed_result.metadata,
    }

    # Save to JSON
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    logger.info(f"Saved parsed content to: {output_path}")
