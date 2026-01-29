# Understanding the Sparse Vector Issue

**For**: Future reference and debugging
**Date**: 2026-01-29

---

## The Basics: Dense vs Sparse Vectors

### Dense Vectors (Embeddings)
Think of these as capturing the **meaning** of text:

```
Text: "Apple Inc. makes iPhones"
Dense Vector: [0.234, -0.521, 0.892, ..., 0.103]
              ↑ 1536 dimensions, all have values
```

**Properties**:
- Every dimension has a value (hence "dense")
- Size: 1536 numbers (for OpenAI embeddings)
- Captures semantic meaning
- Similar meanings → similar vectors

**Example**:
- "Apple makes phones" and "Apple produces smartphones"
- Very different words, but similar dense vectors (similar meaning)

### Sparse Vectors (Keywords)
Think of these as capturing **exact words** that appear:

```
Text: "Apple Inc. makes iPhones"
Sparse Vector: {
  indices: [42, 157, 891, 1203],    ← Which words appeared
  values:  [0.8, 0.5, 0.3, 0.9]     ← How important each word is
}
```

**Properties**:
- Only stores non-zero values (hence "sparse")
- Most dimensions are 0 (not stored)
- Good for keyword matching (like Google search)
- Based on BM25 algorithm (classic information retrieval)

**Example**:
- "Apple makes phones" contains word "Apple"
- "Apple produces smartphones" doesn't contain "Apple" (different form)
- Sparse vectors would be different (exact keyword match)

---

## Why Use Both? Hybrid Search

### Dense Search (Semantic)
```
Query: "fruit company products"
Finds: "Apple Inc. makes iPhones"  ← No exact words match!
Why: Understands "fruit company" ≈ "Apple Inc." semantically
```

### Sparse Search (Keyword)
```
Query: "Apple iPhone"
Finds: "Apple Inc. makes iPhones"  ← Exact word match!
Why: Document contains exact words "Apple" and "iPhone"
```

### Hybrid (Best of Both)
Combines both methods for better results!

---

## The Current Problem

### What Qdrant Expects

Qdrant is configured to store both types:

```json
{
  "vectors": {
    "dense": {
      "size": 1536,        ← 1536-dimensional dense vector
      "distance": "Cosine"
    }
  },
  "sparse_vectors": {
    "sparse": {
      "modifier": "idf"    ← BM25-style sparse vector
    }
  }
}
```

### What LlamaIndex Sends

When we try to insert a document:

```python
# LlamaIndex generates:
dense_vector = [0.234, -0.521, ..., 0.103]  # 1536 numbers

# And sparse vector:
sparse_vector = ???  # This is the problem!
```

### The Error

```
Wrong input: Conversion between sparse and regular vectors failed
```

**Translation**: Qdrant received sparse vector in wrong format and couldn't process it.

---

## Possible Causes

### 1. Format Mismatch

**Qdrant expects** (SparseVector format):
```python
{
  "indices": [42, 157, 891, 1203],
  "values": [0.8, 0.5, 0.3, 0.9]
}
```

**But might be receiving** (wrong format):
```python
[0, 0, 0.8, 0, ..., 0.5, ...]  # Dense format with lots of zeros
```

### 2. Indices Type

**Must be**: List of integers `[42, 157, 891]`
**Might be**: Numpy array, wrong type, or out of range

### 3. Values Type

**Must be**: List of floats `[0.8, 0.5, 0.3]`
**Might be**: Wrong precision or type

### 4. Empty Sparse Vector

**Issue**: Text has no keywords, sparse vector is empty
**Qdrant might reject**: Empty sparse vectors

---

## How Sparse Vectors Are Generated

### Our Sparse Function

File: `apps/api/app/services/vector_store/qdrant.py`

```python
def _default_sparse_fn(text):
    """Generate sparse vector from text"""
    # Uses simple BM25 tokenization
    # Should return: (indices, values)
    # indices: which words appeared
    # values: importance scores
```

### The Pipeline

```
Text → Tokenize → Count words → Calculate BM25 scores → Sparse vector
  ↓
"Apple makes iPhones"
  ↓
["apple", "makes", "iphones"]
  ↓
{apple: 1, makes: 1, iphones: 1}
  ↓
BM25 scores: {apple: 0.8, makes: 0.3, iphones: 0.9}
  ↓
Sparse vector: {indices: [42, 157, 891], values: [0.8, 0.3, 0.9]}
```

---

## Why It's Failing Now (But Worked Before)

### Theory 1: Text Format Changed
After our text cleaning fix:
- **Before**: Character-per-line: `"A\np\np\nl\ne"`
- **After**: Proper text: `"Apple"`

The sparse function might have worked with the broken format but fails with clean text!

### Theory 2: Batch Processing
- Before: Processing failed early (dimension 0 error)
- Now: Actually reaching sparse vector insertion
- Different code path being exercised

### Theory 3: LlamaIndex Update
LlamaIndex might send sparse vectors differently than we expected.

---

## How to Debug

### Step 1: Check What's Being Sent

Add logging to see the actual sparse vector:

```python
logger.info(f"Sparse vector: indices={indices}, values={values}")
```

### Step 2: Verify Format

Check the sparse function output:

```python
text = "Apple makes iPhones"
result = _default_sparse_fn(text)
print(f"Type: {type(result)}")
print(f"Value: {result}")
```

### Step 3: Test Qdrant Directly

Try inserting manually:

```python
client.upsert(
    collection_name="test",
    points=[{
        "id": 1,
        "vector": {
            "dense": [0.1, 0.2, ...],  # 1536 dims
            "sparse": {
                "indices": [1, 5, 10],
                "values": [0.5, 0.8, 0.3]
            }
        }
    }]
)
```

---

## Solutions

### Quick Fix: Disable Sparse (Temporary)

```python
# In config
enable_sparse = False
```

**Pros**: Works immediately
**Cons**: No keyword search (semantic only)

### Proper Fix: Fix Sparse Function

1. Find where format is wrong
2. Ensure correct output: `(list[int], list[float])`
3. Handle edge cases (empty text, no keywords)
4. Test with Qdrant directly

### Alternative: Different Sparse Method

Instead of BM25, use simpler method:
- TF-IDF vectors
- Simple word counts
- Pre-computed sparse embeddings

---

## Expected Flow (When Fixed)

```
User creates index
    ↓
Backend loads documents
    ↓
For each chunk:
  1. Generate dense embedding (OpenAI API)
     → [0.234, -0.521, ..., 0.103]
  2. Generate sparse vector (BM25 locally)
     → {indices: [42, 157], values: [0.8, 0.5]}
    ↓
Insert to Qdrant:
  point = {
    id: "chunk_1",
    vector: {
      dense: [0.234, ...],              ✅ Works
      sparse: {indices: [...], values: [...]}  ❌ Fails here
    },
    payload: {text: "Apple...", metadata: {...}}
  }
    ↓
Qdrant stores both vectors
    ↓
Query time: Hybrid search uses both!
```

---

## Key Takeaways

1. **Two vector types**: Dense (meaning) + Sparse (keywords)
2. **Hybrid search**: Better results than either alone
3. **Current blocker**: Sparse vector format mismatch
4. **Not critical**: Can use dense-only as workaround
5. **Investigation needed**: Check sparse function output format

---

**Status**: Understanding documented, ready to debug and fix.
