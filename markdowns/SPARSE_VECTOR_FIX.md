# Sparse Vector Format Fix - 2026-01-29

## Problem

**Error**: `Wrong input: Conversion between sparse and regular vectors failed`

When trying to create an index after fixing the text cleaning issue, Qdrant rejected the sparse vectors with a format conversion error.

---

## Root Cause Analysis

### Investigation

Checked LlamaIndex's `QdrantVectorStore` signature:

```python
sparse_doc_fn: Optional[Callable[[List[str]], Tuple[List[List[int]], List[List[float]]]]]
sparse_query_fn: Optional[Callable[[List[str]], Tuple[List[List[int]], List[List[float]]]]]
```

**Key Finding**: The sparse functions MUST **always** return batch format, even for single strings:
- Input: `List[str]` (always a list)
- Output: `Tuple[List[List[int]], List[List[float]]]` (always batch format)

### The Bug

Our original `_default_sparse_fn` had conditional return types:

```python
def _default_sparse_fn(text: str | list[str]):
    # ...
    if isinstance(text, list):
        # Return batch format: (List[List[int]], List[List[float]])
        return batch_indices, batch_values
    else:
        # BUG: Return single format: (List[int], List[float])
        return indices, values
```

**Problem**: When LlamaIndex passed a single string, the function returned `(List[int], List[float])`, but Qdrant expected `(List[List[int]], List[List[float]])`. This format mismatch caused the conversion error.

---

## The Fix

Modified `_default_sparse_fn` to **always** return batch format:

```python
@staticmethod
def _default_sparse_fn(text: str | list[str]) -> tuple[list[list[int]], list[list[float]]]:
    """
    IMPORTANT: LlamaIndex's QdrantVectorStore expects this function to ALWAYS
    return batch format: (List[List[int]], List[List[float]]), even for single strings.
    """
    from collections import Counter
    import re

    def process_single_text(single_text: str) -> tuple[list[int], list[float]]:
        """Process a single text string into sparse vector."""
        if not isinstance(single_text, str):
            single_text = str(single_text) if single_text else ""

        tokens = re.findall(r"\w+", single_text.lower())
        if not tokens:
            return [], []

        term_counts = Counter(tokens)
        indices = []
        values = []

        for term, count in term_counts.items():
            idx = hash(term) % 30000
            indices.append(idx)
            values.append(float(count) / len(tokens))

        return indices, values

    # Convert single string to list for uniform processing
    texts_to_process = text if isinstance(text, list) else [text]

    # Process all texts
    batch_indices = []
    batch_values = []
    for single_text in texts_to_process:
        indices, values = process_single_text(single_text)
        batch_indices.append(indices)
        batch_values.append(values)

    # ALWAYS return batch format
    return batch_indices, batch_values
```

**Key Changes**:
1. Always convert single string to list: `text if isinstance(text, list) else [text]`
2. Always process as batch and return batch format
3. Return type explicitly specified as `tuple[list[list[int]], list[list[float]]]`
4. Added clear documentation explaining the requirement

---

## Testing

After fix:
1. Rebuilt backend container: `docker compose build backend`
2. Restarted backend: `docker compose up -d backend`
3. Backend started successfully with health check passing

The index creation should now work correctly with proper sparse vector format.

---

## Related Files

**Modified**:
- `apps/api/app/services/vector_store/qdrant.py` (lines 177-246)

**Documentation**:
- `markdowns/VECTOR_ISSUE_EXPLAINED.md` - Background on sparse vectors
- `markdowns/SESSION_STATE.md` - Complete session state

---

## Why This Matters

### Hybrid Search

Sparse vectors enable hybrid search in Qdrant:
- **Dense vectors** (embeddings): Semantic similarity matching
- **Sparse vectors** (BM25-style): Keyword/exact term matching
- **Hybrid**: Combines both using Reciprocal Rank Fusion (RRF) for better retrieval quality

Without sparse vectors, the system can only do semantic search (dense only), missing the benefits of keyword matching.

### Format Requirements

The format `(List[List[int]], List[List[float]])` allows:
- Batch processing: multiple documents in one call
- Efficient serialization to Qdrant's internal format
- Consistent API regardless of batch size

---

## Lessons Learned

1. **Always check LlamaIndex signatures**: Integration libraries have specific format requirements
2. **Batch format is standard**: Many ML/vector libraries expect batch format even for single items
3. **Type hints matter**: Explicit return types catch format mismatches early
4. **Testing both paths**: Test both single and batch inputs to catch conditional logic bugs

---

**Status**: Fixed and deployed. Ready for index creation testing.
