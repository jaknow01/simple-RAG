# Index Build Fixes - Sparse Vector Issues

**Date**: 2026-01-29
**Status**: ✅ Core issues fixed, 1 remaining issue identified

---

## Summary

Fixed multiple critical issues preventing index builds from completing. The sparse vector function now properly handles both single and batch inputs, and vector naming is consistent throughout the pipeline.

---

## Issues Fixed

### 1. ✅ AttributeError: 'list' object has no attribute 'lower'

**Error:**
```
AttributeError: 'list' object has no attribute 'lower'
```

**Root Cause:**
The `_default_sparse_fn()` expected a string but LlamaIndex sometimes passes a list of strings (for batch processing).

**Fix Applied:**
Added type checking to handle both cases:
- Single `str` input → process as single text
- `list[str]` input → join into single string (initial fix)

**File**: `apps/api/app/services/vector_store/qdrant.py:176-205`

---

### 2. ✅ Pydantic Validation Error for SparseVector

**Error:**
```
2 validation errors for SparseVector
indices
  Input should be a valid list [type=list_type, input_value=5512, input_type=int]
values
  Input should be a valid list [type=list_type, input_value=0.05306799336650083, input_type=float]
```

**Root Cause:**
LlamaIndex calls `sparse_doc_fn()` with a **list of strings** (one per node in batch) and expects batch results:
- Input: `list[str]` (e.g., ["text1", "text2", "text3"])
- Expected output: `(list[list[int]], list[list[float]])`
- Our function was joining all strings and returning a single sparse vector

**Fix Applied:**
Rewrote the function to handle batch processing properly:
```python
def _default_sparse_fn(text: str | list[str]):
    if isinstance(text, list):
        # Process each string separately
        batch_indices = []
        batch_values = []
        for single_text in text:
            indices, values = process_single_text(single_text)
            batch_indices.append(indices)
            batch_values.append(values)
        return batch_indices, batch_values

    # Single string
    return process_single_text(text)
```

**File**: `apps/api/app/services/vector_store/qdrant.py:176-233`

---

### 3. ✅ Vector Name Mismatch

**Error:**
```
Wrong input: Not existing vector name error: text-dense
Wrong input: Not existing vector name error: text-sparse-new
```

**Root Cause:**
- Collection created with vector names: `"dense"`, `"sparse"` (from our config defaults)
- LlamaIndex tried to use: `"text-dense"`, `"text-sparse-new"` (LlamaIndex defaults)
- Mismatch caused "vector not found" errors

**Fix Applied:**
Pass our vector names to LlamaIndex when creating the vector store:
```python
kwargs: dict[str, Any] = {
    "collection_name": config.collection_name,
    "client": self.client,
    "dense_vector_name": config.dense_vector_name,  # Added
    "sparse_vector_name": config.sparse_vector_name,  # Added
}
```

**File**: `apps/api/app/services/vector_store/qdrant.py:56-60`

---

## Remaining Issue

### ⚠️ Empty Embeddings

**Error:**
```
Wrong input: Vector dimension error: expected dim: 384, got 0
```

**Description:**
Some nodes have empty embeddings (dimension 0 instead of expected 384).

**Likely Causes:**
1. **Document parsing returned empty content** for some documents
2. **Embedding generation failed** for certain nodes
3. **Metadata-only nodes** without actual text content

**Next Steps to Debug:**
1. Check which documents have empty parsed content:
   ```bash
   curl -s "http://localhost:8080/api/v1/datasets/03eb327f-2aa2-4cf4-9c00-fc9db4c3b13b/documents" \
     | python -m json.tool \
     | grep -E "filename|status|parsed"
   ```

2. Verify parsed content exists:
   ```bash
   # Check if parsed_content_path files exist and are non-empty
   ```

3. Add logging in embedding generation to see which nodes fail

**Recommendation:**
- Filter out nodes with empty text before embedding
- Add validation to skip/warn about empty documents
- Improve error handling in index build service

---

## Test Results

### Build Progression:

**First Attempt (original code):**
- ❌ Failed at 15%: `'list' object has no attribute 'lower'`

**Second Attempt (after fix #1):**
- ✅ Passed 15%
- ✅ Generated 98,347 chunks (75%)
- ❌ Failed at 80%: Pydantic validation error for SparseVector

**Third Attempt (after fix #2):**
- ✅ Passed sparse vector validation
- ✅ Generated 98,347 chunks (75%)
- ❌ Failed at 80%: Vector name mismatch

**Fourth Attempt (after fix #3):**
- ✅ Passed vector name validation
- ✅ Generated 98,347 chunks (75%)
- ✅ Reached 80% (Building vector index)
- ❌ Failed: Empty embeddings (dimension 0)

**Progress:** 15% → 75% → 80% → Final hurdle identified

---

## Files Modified

### apps/api/app/services/vector_store/qdrant.py

**Changes:**
1. Line 56-60: Added `dense_vector_name` and `sparse_vector_name` parameters
2. Line 176-233: Complete rewrite of `_default_sparse_fn()`
   - Added `process_single_text()` helper function
   - Handle both single and batch inputs
   - Proper type hints with Union types
   - Improved documentation

**Git Commit:** `60a4b38` - "Fix sparse vector function and vector naming issues"

---

## Code Details

### Updated Sparse Function Signature

```python
def _default_sparse_fn(
    text: str | list[str]
) -> tuple[list[int] | list[list[int]], list[float] | list[list[float]]]:
    """
    Default sparse vector function using simple term frequency.

    Args:
        text: Either a string or list of strings to convert to sparse vector(s)

    Returns:
        - If text is a string: (indices, values)
          where indices is list[int] and values is list[float]
        - If text is a list: (batch_indices, batch_values)
          where batch_indices is list[list[int]] and batch_values is list[list[float]]
    """
```

### Process Single Text Helper

```python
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
```

---

## How LlamaIndex Uses Sparse Functions

### Discovery from LlamaIndex Source

File: `/usr/local/lib/python3.13/site-packages/llama_index/vector_stores/qdrant/base.py`

**Lines 334-357:**
```python
if self.enable_hybrid and self._sparse_doc_fn is not None:
    sparse_indices, sparse_vectors = self._sparse_doc_fn(
        [
            node.get_content(metadata_mode=MetadataMode.EMBED)
            for node in node_batch
        ],
    )

for i, node in enumerate(node_batch):
    if len(sparse_vectors) > 0 and len(sparse_indices) > 0:
        vectors.append({
            sparse_vector_name: rest.SparseVector(
                indices=sparse_indices[i],
                values=sparse_vectors[i],
            ),
            self.dense_vector_name: node.get_embedding(),
        })
```

**Key Insights:**
1. Function called with **list of strings** (batch)
2. Returns **two lists**: `sparse_indices` and `sparse_vectors`
3. Iterates over results: accesses `sparse_indices[i]` and `sparse_vectors[i]`
4. Each `[i]` element must be a list (indices and values for that node)

---

## Testing Recommendations

### 1. Test with Small Dataset

Create a test with 1-2 documents that are known to parse successfully:
- Small PDFs (5-10 pages)
- Verify parsed content exists
- Check embeddings are generated

### 2. Add Validation

Before building index, verify:
```python
# Check all documents have parsed content
for doc in documents:
    if not doc.parsed_content_path or not os.path.exists(doc.parsed_content_path):
        raise ValueError(f"Document {doc.filename} has no parsed content")
```

### 3. Monitor Index Build

```bash
# Watch job progress
watch -n 2 'curl -s "http://localhost:8080/api/v1/jobs/{job_id}" | python -m json.tool | grep -E "status|progress|error"'
```

---

## Performance Impact

### Sparse Vector Processing

**Before:** Single-threaded, joined all texts
**After:** Batch processing, maintains separation

**Impact:** Neutral to slight improvement
- Same number of tokenizations
- Better memory locality for batch ops
- Proper sparse vector format

---

## Known Limitations

### Current Sparse Function

1. **Simple TF (Term Frequency)**
   - No IDF (Inverse Document Frequency)
   - Hash-based vocabulary (collisions possible)
   - Limited to 30,000 unique terms

2. **No Preprocessing**
   - No stemming/lemmatization
   - No stopword removal
   - Basic tokenization only

### Future Improvements

1. **Use Proper BM25**
   ```python
   from rank_bm25 import BM25Okapi
   # Maintain corpus statistics
   # Calculate proper BM25 scores
   ```

2. **Use FastEmbed Sparse**
   ```python
   from fastembed.sparse import SparseTextEmbedding
   model = SparseTextEmbedding()
   sparse_vectors = model.embed(texts)
   ```

3. **Add to Config**
   ```python
   sparse_method: Literal["tf", "bm25", "fastembed"] = "tf"
   ```

---

## Related Files

- `apps/api/app/services/vector_store/base.py` - VectorStoreConfig defaults
- `apps/api/app/services/rag/index_service.py` - Index building logic
- `apps/api/app/jobs/handlers.py` - handle_index_build function

---

## Next Actions

1. **Investigate Empty Embeddings**
   - Check parsed content for all documents
   - Add logging to embedding generation
   - Filter empty nodes before indexing

2. **Add Validation**
   - Pre-flight checks before index build
   - Better error messages
   - Skip documents with issues

3. **Test with Clean Dataset**
   - Create new dataset with known-good documents
   - Verify full pipeline works end-to-end
   - Document expected behavior

---

**Author**: Claude Sonnet 4.5
**Date**: 2026-01-29 12:30 UTC
**Status**: Sparse vector issues resolved, empty embedding issue identified
