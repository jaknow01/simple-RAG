"""
Query Service for RAG retrieval and generation.

Implements the "stuff" approach:
1. Retrieve relevant chunks
2. Optionally rerank
3. Build context from chunks
4. Generate answer with LLM
"""

import logging
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from llama_index.core import VectorStoreIndex
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.response_synthesizers import get_response_synthesizer
from llama_index.core.schema import NodeWithScore

from apps.api.app.domain.config import RAGConfig
from apps.api.app.services.llm import get_llm
from apps.api.app.services.retrieval import (
    RetrieverFactory,
    get_reranker,
)
from .index_service import IndexService

logger = logging.getLogger(__name__)


@dataclass
class QueryResult:
    """Result of a RAG query."""

    query: str
    answer: str
    source_nodes: list[NodeWithScore]
    metadata: dict[str, Any]

    @property
    def sources(self) -> list[dict[str, Any]]:
        """Get source information for each node."""
        sources = []
        for node in self.source_nodes:
            source = {
                "text": node.node.get_content()[:500],  # Truncate for display
                "score": node.score,
                "metadata": node.node.metadata,
            }
            sources.append(source)
        return sources


@dataclass
class RetrievalResult:
    """Result of retrieval without generation."""

    query: str
    nodes: list[NodeWithScore]
    metadata: dict[str, Any]

    @property
    def chunks(self) -> list[dict[str, Any]]:
        """Get chunk information."""
        return [
            {
                "text": node.node.get_content(),
                "score": node.score,
                "node_id": node.node.node_id,
                "metadata": node.node.metadata,
            }
            for node in self.nodes
        ]


class QueryService:
    """
    Service for querying RAG indexes.

    Supports:
    - Retrieval-only queries (for evaluation)
    - Full RAG queries with answer generation
    - Configurable retrieval strategies
    - Optional reranking
    """

    def __init__(self):
        self.index_service = IndexService()

    async def query(
        self,
        index_id: UUID,
        query: str,
        config: RAGConfig,
        generate_answer: bool = True,
    ) -> QueryResult | RetrievalResult:
        """
        Query an index.

        Args:
            index_id: Index to query
            query: Query string
            config: RAG configuration
            generate_answer: Whether to generate an answer (True) or just retrieve (False)

        Returns:
            QueryResult if generate_answer, else RetrievalResult
        """
        logger.info(f"Querying index {index_id}: {query[:100]}...")

        # Load index
        index = self.index_service.load_index(index_id, config)

        # Create retriever
        retriever = RetrieverFactory.create_from_index(index, config.retrieval)

        # Retrieve nodes
        nodes = retriever.retrieve(query)
        logger.info(f"Retrieved {len(nodes)} nodes")

        # Apply reranking if configured
        if config.retrieval.enable_rerank:
            reranker = get_reranker(config.retrieval)
            if reranker:
                from llama_index.core.schema import QueryBundle
                query_bundle = QueryBundle(query_str=query)
                nodes = reranker.postprocess_nodes(nodes, query_bundle)
                logger.info(f"Reranked to {len(nodes)} nodes")

        if not generate_answer:
            # Handle mode being either string or enum
            mode_value = config.retrieval.mode if isinstance(config.retrieval.mode, str) else config.retrieval.mode.value
            return RetrievalResult(
                query=query,
                nodes=nodes,
                metadata={
                    "index_id": str(index_id),
                    "retrieval_mode": mode_value,
                    "top_k": config.retrieval.top_k,
                },
            )

        # Generate answer using "stuff" approach
        answer = await self._generate_answer(query, nodes, config)

        # Handle mode being either string or enum
        mode_value = config.retrieval.mode if isinstance(config.retrieval.mode, str) else config.retrieval.mode.value
        return QueryResult(
            query=query,
            answer=answer,
            source_nodes=nodes,
            metadata={
                "index_id": str(index_id),
                "retrieval_mode": mode_value,
                "top_k": config.retrieval.top_k,
                "model": config.llm.model_name,
            },
        )

    async def retrieve_only(
        self,
        index_id: UUID,
        query: str,
        config: RAGConfig,
        top_k: int | None = None,
    ) -> RetrievalResult:
        """
        Retrieve without generating an answer.

        Useful for evaluation and debugging.

        Args:
            index_id: Index to query
            query: Query string
            config: RAG configuration
            top_k: Override top_k from config

        Returns:
            RetrievalResult with retrieved nodes
        """
        # Override top_k if specified
        if top_k is not None:
            config = config.model_copy()
            config.retrieval.top_k = top_k

        result = await self.query(
            index_id=index_id,
            query=query,
            config=config,
            generate_answer=False,
        )

        return result  # type: ignore

    async def _generate_answer(
        self,
        query: str,
        nodes: list[NodeWithScore],
        config: RAGConfig,
    ) -> str:
        """
        Generate an answer using the "stuff" approach.

        Concatenates all retrieved chunks into context and generates
        a single response.

        Args:
            query: The user's question
            nodes: Retrieved nodes to use as context
            config: RAG configuration

        Returns:
            Generated answer string
        """
        if not nodes:
            return "I couldn't find relevant information to answer your question."

        # Get LLM
        llm = get_llm(config.llm)

        # Build context from nodes
        context_parts = []
        for i, node in enumerate(nodes, 1):
            text = node.node.get_content()
            source = node.node.metadata.get("source", "Unknown")
            context_parts.append(f"[Source {i}: {source}]\n{text}")

        context = "\n\n---\n\n".join(context_parts)

        # Build prompt (stuff approach)
        prompt = f"""Answer the following question based on the provided context.
If the context doesn't contain enough information to answer the question, say so.

Context:
{context}

Question: {query}

Answer:"""

        # Generate response
        response = await llm.acomplete(prompt)
        return response.text

    async def chat(
        self,
        index_id: UUID,
        messages: list[dict[str, str]],
        config: RAGConfig,
    ) -> QueryResult:
        """
        Chat interface with conversation history.

        Args:
            index_id: Index to query
            messages: List of message dicts with 'role' and 'content'
            config: RAG configuration

        Returns:
            QueryResult with the assistant's response
        """
        # Extract the latest user message for retrieval
        user_messages = [m for m in messages if m.get("role") == "user"]
        if not user_messages:
            raise ValueError("No user message found")

        latest_query = user_messages[-1]["content"]

        # Retrieve relevant context
        retrieval_result = await self.retrieve_only(index_id, latest_query, config)

        # Build context
        context_parts = []
        for node in retrieval_result.nodes:
            context_parts.append(node.node.get_content())
        context = "\n\n".join(context_parts)

        # Build chat messages with context
        llm = get_llm(config.llm)

        system_message = f"""You are a helpful assistant. Answer questions based on the provided context.
If the context doesn't contain enough information, say so.

Context:
{context}"""

        # Format messages for LLM
        from llama_index.core.llms import ChatMessage, MessageRole

        chat_messages = [
            ChatMessage(role=MessageRole.SYSTEM, content=system_message)
        ]

        for msg in messages:
            role = MessageRole.USER if msg["role"] == "user" else MessageRole.ASSISTANT
            chat_messages.append(ChatMessage(role=role, content=msg["content"]))

        # Generate response
        response = await llm.achat(chat_messages)

        return QueryResult(
            query=latest_query,
            answer=response.message.content,
            source_nodes=retrieval_result.nodes,
            metadata={
                "index_id": str(index_id),
                "message_count": len(messages),
            },
        )
