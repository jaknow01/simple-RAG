"""
Evaluation Service for measuring retrieval quality.

Computes retrieval metrics:
- Recall@k: Proportion of relevant documents retrieved
- HitRate@k: Proportion of queries with at least one relevant doc
- MRR: Mean Reciprocal Rank
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from apps.api.app.domain.config import RAGConfig
from apps.api.app.domain.evaluation import (
    EvaluationMetrics,
    EvaluationQuestion,
    EvaluationSet,
)
from .query_service import QueryService, RetrievalResult

logger = logging.getLogger(__name__)


@dataclass
class QuestionResult:
    """Result for a single evaluation question."""

    question: str
    expected_sources: list[str]
    retrieved_sources: list[str]
    retrieved_scores: list[float]
    is_hit: bool  # At least one relevant doc retrieved
    recall: float  # Proportion of relevant docs retrieved
    reciprocal_rank: float  # 1/rank of first relevant doc (0 if none)
    latency_ms: float

    # Answer quality fields (only set when expected_answer is provided)
    generated_answer: str | None = None
    expected_answer: str | None = None
    answer_similarity: float | None = None  # Cosine similarity (0-1)


@dataclass
class EvaluationRunResult:
    """Complete results of an evaluation run."""

    evaluation_set_id: UUID
    index_id: UUID
    metrics: EvaluationMetrics
    question_results: list[QuestionResult]
    config_snapshot: dict[str, Any]
    total_questions: int
    successful_questions: int


class EvaluationService:
    """
    Service for evaluating retrieval quality.

    Runs evaluation sets against indexes and computes metrics.
    """

    def __init__(self):
        self.query_service = QueryService()

    async def run_evaluation(
        self,
        evaluation_set: EvaluationSet,
        index_id: UUID,
        config: RAGConfig,
        k_values: list[int] | None = None,
        progress_callback: Callable[[float, str], None] | None = None,
    ) -> EvaluationRunResult:
        """
        Run an evaluation set against an index.

        Args:
            evaluation_set: Set of questions with expected sources
            index_id: Index to evaluate
            config: RAG configuration
            k_values: K values for metrics (default: [3, 5, 10])
            progress_callback: Optional progress callback (pct, message)

        Returns:
            EvaluationRunResult with metrics and per-question results
        """
        if k_values is None:
            k_values = [3, 5, 10]

        max_k = max(k_values)
        questions = evaluation_set.questions

        if not questions:
            raise ValueError("Evaluation set has no questions")

        logger.info(
            f"Running evaluation: {len(questions)} questions, "
            f"k_values={k_values}"
        )

        def report(pct: int, msg: str) -> None:
            if progress_callback:
                progress_callback(pct, msg)

        report(0, f"Starting evaluation with {len(questions)} questions")

        # Override config to retrieve max_k documents
        eval_config = config.model_copy(deep=True)
        eval_config.retrieval.top_k = max_k

        # Run each question
        question_results: list[QuestionResult] = []
        total_latency = 0.0

        for i, question in enumerate(questions):
            pct = int((i / len(questions)) * 90)  # 0-90%
            report(pct, f"Evaluating question {i+1}/{len(questions)}")

            try:
                result = await self._evaluate_question(
                    question=question,
                    index_id=index_id,
                    config=eval_config,
                    max_k=max_k,
                )
                question_results.append(result)
                total_latency += result.latency_ms
            except Exception as e:
                logger.error(f"Failed to evaluate question: {e}")
                # Add failed result
                question_results.append(
                    QuestionResult(
                        question=question.question,
                        expected_sources=question.expected_sources,
                        retrieved_sources=[],
                        retrieved_scores=[],
                        is_hit=False,
                        recall=0.0,
                        reciprocal_rank=0.0,
                        latency_ms=0.0,
                        generated_answer=None,
                        expected_answer=question.expected_answer,
                        answer_similarity=None,
                    )
                )

        report(90, "Computing metrics")

        # Compute aggregate metrics
        metrics = self._compute_metrics(question_results, k_values)
        metrics.avg_latency_ms = total_latency / len(questions) if questions else 0
        metrics.total_queries = len(questions)

        report(100, "Evaluation complete")

        return EvaluationRunResult(
            evaluation_set_id=evaluation_set.id,
            index_id=index_id,
            metrics=metrics,
            question_results=question_results,
            config_snapshot=config.model_dump(),
            total_questions=len(questions),
            successful_questions=sum(1 for r in question_results if r.retrieved_sources),
        )

    async def _evaluate_question(
        self,
        question: EvaluationQuestion,
        index_id: UUID,
        config: RAGConfig,
        max_k: int,
    ) -> QuestionResult:
        """
        Evaluate a single question.

        Args:
            question: Question with expected sources
            index_id: Index to query
            config: RAG configuration
            max_k: Maximum k to retrieve

        Returns:
            QuestionResult with metrics
        """
        start_time = time.time()

        # Retrieve documents
        result = await self.query_service.retrieve_only(
            index_id=index_id,
            query=question.question,
            config=config,
            top_k=max_k,
        )

        # Always generate answer to show in results
        generated_answer = None
        answer_similarity = None

        try:
            # Generate answer using the retrieved nodes
            generated_answer = await self.query_service._generate_answer(
                query=question.question,
                nodes=result.nodes,
                config=config,
            )

            # Compute similarity only if expected_answer is provided
            if question.expected_answer:
                answer_similarity = await self._compute_answer_similarity(
                    generated_answer,
                    question.expected_answer,
                    config.embedding,
                )
        except Exception as e:
            logger.error(f"Failed to generate/compare answer: {e}")
            # Continue with retrieval metrics even if answer generation fails

        latency_ms = (time.time() - start_time) * 1000

        # Extract retrieved sources
        retrieved_sources = []
        retrieved_scores = []

        # DEBUG: Log first node metadata
        if result.nodes:
            first_node_metadata = result.nodes[0].node.metadata
            logger.info(f"DEBUG: First node metadata keys: {list(first_node_metadata.keys())}")
            logger.info(f"DEBUG: First node metadata: {first_node_metadata}")

        for node in result.nodes:
            # Try to get source identifier from metadata
            source = self._extract_source_id(node.node.metadata)
            retrieved_sources.append(source)
            retrieved_scores.append(node.score or 0.0)

        # Compute metrics for this question
        expected_set = set(question.expected_sources)
        retrieved_set = set(retrieved_sources)

        # DEBUG: Log source comparison for first few questions
        logger.info(f"DEBUG: Question: {question.question[:50]}...")
        logger.info(f"DEBUG: Expected sources: {list(expected_set)[:3]}")
        logger.info(f"DEBUG: Retrieved sources: {list(retrieved_set)[:3]}")
        logger.info(f"DEBUG: Intersection: {list(expected_set & retrieved_set)}")

        # Hit: at least one expected source in retrieved
        is_hit = bool(expected_set & retrieved_set)

        # Recall: proportion of expected sources retrieved
        if expected_set:
            recall = len(expected_set & retrieved_set) / len(expected_set)
        else:
            recall = 1.0 if not retrieved_sources else 0.0

        # Reciprocal Rank: 1/rank of first relevant doc
        reciprocal_rank = 0.0
        for rank, source in enumerate(retrieved_sources, 1):
            if source in expected_set:
                reciprocal_rank = 1.0 / rank
                break

        return QuestionResult(
            question=question.question,
            expected_sources=question.expected_sources,
            retrieved_sources=retrieved_sources,
            retrieved_scores=retrieved_scores,
            is_hit=is_hit,
            recall=recall,
            reciprocal_rank=reciprocal_rank,
            latency_ms=latency_ms,
            generated_answer=generated_answer,
            expected_answer=question.expected_answer,
            answer_similarity=answer_similarity,
        )

    def _extract_source_id(self, metadata: dict[str, Any]) -> str:
        """
        Extract source identifier from node metadata.

        Tries common metadata fields for source identification.
        Prioritizes human-readable filenames over UUIDs.
        """
        # Try common source fields - prioritize filenames over UUIDs
        for field in ["source", "filename", "file_name", "document_id", "doc_id"]:
            if field in metadata:
                return str(metadata[field])

        # Fallback to node_id or hash
        return metadata.get("node_id", str(hash(str(metadata))))

    async def _compute_answer_similarity(
        self,
        generated: str,
        expected: str,
        embedding_config: Any,
    ) -> float:
        """
        Compute cosine similarity between generated and expected answers.

        Args:
            generated: Generated answer text
            expected: Expected answer text
            embedding_config: Embedding configuration

        Returns:
            Cosine similarity score (0.0 to 1.0)
        """
        try:
            from sklearn.metrics.pairwise import cosine_similarity
            import numpy as np
            from apps.api.app.services.llm.embeddings import get_embedding_model

            # Get embedding model from config
            embed_model = get_embedding_model(embedding_config)

            # Generate embeddings
            generated_emb = embed_model.get_text_embedding(generated)
            expected_emb = embed_model.get_text_embedding(expected)

            # Compute cosine similarity
            similarity = cosine_similarity(
                [np.array(generated_emb)],
                [np.array(expected_emb)]
            )[0][0]

            return float(similarity)
        except Exception as e:
            logger.error(f"Error computing answer similarity: {e}")
            return 0.0

    def _compute_metrics(
        self,
        results: list[QuestionResult],
        k_values: list[int],
    ) -> EvaluationMetrics:
        """
        Compute aggregate metrics from question results.

        Args:
            results: List of per-question results
            k_values: K values to compute metrics for

        Returns:
            EvaluationMetrics with computed values
        """
        if not results:
            return EvaluationMetrics()

        metrics = EvaluationMetrics()

        # Compute metrics at each k
        for k in k_values:
            recall_at_k = self._compute_recall_at_k(results, k)
            hit_rate_at_k = self._compute_hit_rate_at_k(results, k)

            # Set the appropriate metric field
            if k == 3:
                metrics.recall_at_3 = recall_at_k
                metrics.hit_rate_at_3 = hit_rate_at_k
            elif k == 5:
                metrics.recall_at_5 = recall_at_k
                metrics.hit_rate_at_5 = hit_rate_at_k
            elif k == 10:
                metrics.recall_at_10 = recall_at_k
                metrics.hit_rate_at_10 = hit_rate_at_k

        # Compute MRR
        metrics.mrr = self._compute_mrr(results)

        # Compute answer similarity metrics
        similarities = [
            r.answer_similarity
            for r in results
            if r.answer_similarity is not None
        ]

        if similarities:
            metrics.avg_answer_similarity = sum(similarities) / len(similarities)
            metrics.min_answer_similarity = min(similarities)
            metrics.max_answer_similarity = max(similarities)
            metrics.questions_with_answers = len(similarities)

        return metrics

    def _compute_recall_at_k(
        self,
        results: list[QuestionResult],
        k: int,
    ) -> float:
        """Compute Recall@k across all questions."""
        total_recall = 0.0

        for result in results:
            expected_set = set(result.expected_sources)
            if not expected_set:
                continue

            # Consider only top-k retrieved
            retrieved_at_k = set(result.retrieved_sources[:k])
            recall = len(expected_set & retrieved_at_k) / len(expected_set)
            total_recall += recall

        return total_recall / len(results) if results else 0.0

    def _compute_hit_rate_at_k(
        self,
        results: list[QuestionResult],
        k: int,
    ) -> float:
        """Compute HitRate@k (proportion of queries with at least one hit)."""
        hits = 0

        for result in results:
            expected_set = set(result.expected_sources)
            retrieved_at_k = set(result.retrieved_sources[:k])

            if expected_set & retrieved_at_k:
                hits += 1

        return hits / len(results) if results else 0.0

    def _compute_mrr(self, results: list[QuestionResult]) -> float:
        """Compute Mean Reciprocal Rank."""
        total_rr = sum(r.reciprocal_rank for r in results)
        return total_rr / len(results) if results else 0.0

    async def compare_indexes(
        self,
        evaluation_set: EvaluationSet,
        index_ids: list[UUID],
        configs: list[RAGConfig],
        k_values: list[int] | None = None,
    ) -> dict[str, EvaluationRunResult]:
        """
        Compare multiple indexes on the same evaluation set.

        Args:
            evaluation_set: Evaluation set to use
            index_ids: List of index IDs to compare
            configs: Corresponding configs for each index
            k_values: K values for metrics

        Returns:
            Dictionary mapping index_id to EvaluationRunResult
        """
        if len(index_ids) != len(configs):
            raise ValueError("Number of indexes must match number of configs")

        results = {}

        for index_id, config in zip(index_ids, configs):
            logger.info(f"Evaluating index {index_id}")
            result = await self.run_evaluation(
                evaluation_set=evaluation_set,
                index_id=index_id,
                config=config,
                k_values=k_values,
            )
            results[str(index_id)] = result

        return results
