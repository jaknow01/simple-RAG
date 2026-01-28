"""
Reciprocal Rank Fusion (RRF) for combining retrieval results.

Implements hybrid search by fusing results from multiple retrievers.
"""

import logging
from collections import defaultdict
from typing import Any, List

from llama_index.core.retrievers import BaseRetriever
from llama_index.core.schema import NodeWithScore, QueryBundle

logger = logging.getLogger(__name__)


def reciprocal_rank_fusion(
    results_list: list[list[NodeWithScore]],
    weights: list[float] | None = None,
    k: int = 60,
) -> list[NodeWithScore]:
    """
    Combine multiple retrieval results using Reciprocal Rank Fusion.

    RRF formula: score(d) = sum(w_i / (k + rank_i(d)))

    Args:
        results_list: List of result lists from different retrievers
        weights: Optional weights for each retriever (default: equal weights)
        k: RRF constant (default: 60, as per original paper)

    Returns:
        Fused and re-ranked list of NodeWithScore
    """
    if not results_list:
        return []

    num_retrievers = len(results_list)

    # Default to equal weights
    if weights is None:
        weights = [1.0 / num_retrievers] * num_retrievers
    elif len(weights) != num_retrievers:
        raise ValueError(
            f"Number of weights ({len(weights)}) must match "
            f"number of result lists ({num_retrievers})"
        )

    # Normalize weights
    total_weight = sum(weights)
    weights = [w / total_weight for w in weights]

    # Calculate RRF scores
    rrf_scores: dict[str, float] = defaultdict(float)
    node_map: dict[str, NodeWithScore] = {}

    for retriever_idx, results in enumerate(results_list):
        weight = weights[retriever_idx]

        for rank, node_with_score in enumerate(results, start=1):
            node_id = node_with_score.node.node_id

            # RRF contribution
            rrf_scores[node_id] += weight / (k + rank)

            # Keep the node (prefer higher-scored version if duplicate)
            if node_id not in node_map:
                node_map[node_id] = node_with_score
            elif node_with_score.score > node_map[node_id].score:
                node_map[node_id] = node_with_score

    # Sort by RRF score
    sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)

    # Build final results with RRF scores
    fused_results = []
    for node_id in sorted_ids:
        original_node = node_map[node_id]
        # Create new NodeWithScore with RRF score
        fused_node = NodeWithScore(
            node=original_node.node,
            score=rrf_scores[node_id],
        )
        fused_results.append(fused_node)

    return fused_results


class RRFRetriever(BaseRetriever):
    """
    Retriever that combines multiple retrievers using RRF.

    Supports weighted fusion of dense, sparse, and other retrievers.
    """

    def __init__(
        self,
        retrievers: list[BaseRetriever],
        weights: list[float] | None = None,
        top_k: int = 10,
        rrf_k: int = 60,
    ):
        """
        Initialize RRF retriever.

        Args:
            retrievers: List of retrievers to combine
            weights: Optional weights for each retriever
            top_k: Number of final results to return
            rrf_k: RRF constant parameter
        """
        super().__init__()
        self.retrievers = retrievers
        self.weights = weights
        self.top_k = top_k
        self.rrf_k = rrf_k

    def _retrieve(self, query_bundle: QueryBundle) -> list[NodeWithScore]:
        """
        Retrieve using all retrievers and fuse with RRF.

        Args:
            query_bundle: Query to retrieve for

        Returns:
            Fused list of NodeWithScore
        """
        # Retrieve from all retrievers
        all_results = []
        for retriever in self.retrievers:
            try:
                results = retriever.retrieve(query_bundle)
                all_results.append(results)
            except Exception as e:
                logger.warning(f"Retriever failed: {e}")
                all_results.append([])

        # Fuse results
        fused = reciprocal_rank_fusion(
            all_results,
            weights=self.weights,
            k=self.rrf_k,
        )

        # Return top_k
        return fused[: self.top_k]

    async def _aretrieve(self, query_bundle: QueryBundle) -> list[NodeWithScore]:
        """Async version of retrieve."""
        # For now, just call sync version
        # Could be optimized with asyncio.gather for parallel retrieval
        return self._retrieve(query_bundle)


class WeightedRetriever(BaseRetriever):
    """
    Simple weighted combination of retrievers (linear interpolation).

    Alternative to RRF for combining results.
    """

    def __init__(
        self,
        retrievers: list[BaseRetriever],
        weights: list[float] | None = None,
        top_k: int = 10,
    ):
        """
        Initialize weighted retriever.

        Args:
            retrievers: List of retrievers to combine
            weights: Weights for each retriever (must sum to 1)
            top_k: Number of results to return
        """
        super().__init__()
        self.retrievers = retrievers
        self.top_k = top_k

        # Normalize weights
        if weights is None:
            self.weights = [1.0 / len(retrievers)] * len(retrievers)
        else:
            total = sum(weights)
            self.weights = [w / total for w in weights]

    def _retrieve(self, query_bundle: QueryBundle) -> list[NodeWithScore]:
        """Retrieve and combine with weighted scores."""
        # Collect all results with weighted scores
        score_map: dict[str, float] = defaultdict(float)
        node_map: dict[str, NodeWithScore] = {}

        for retriever, weight in zip(self.retrievers, self.weights):
            try:
                results = retriever.retrieve(query_bundle)
                for node_with_score in results:
                    node_id = node_with_score.node.node_id
                    score_map[node_id] += weight * (node_with_score.score or 0)

                    if node_id not in node_map:
                        node_map[node_id] = node_with_score
            except Exception as e:
                logger.warning(f"Retriever failed: {e}")

        # Sort by combined score
        sorted_ids = sorted(
            score_map.keys(), key=lambda x: score_map[x], reverse=True
        )

        # Build results
        results = []
        for node_id in sorted_ids[: self.top_k]:
            original = node_map[node_id]
            results.append(
                NodeWithScore(
                    node=original.node,
                    score=score_map[node_id],
                )
            )

        return results
