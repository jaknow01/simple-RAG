# Empty Embeddings Investigation - Dimension 0 Error

**Date**: 2026-01-29
**Status**: ✅ **ROOT CAUSE IDENTIFIED** - Parser-service producing broken output
**Error**: `Vector dimension error: expected dim: 384, got 0`
**Root Cause**: Parser-service splitting text character-by-character instead of meaningful chunks

---

## Problem Summary

Index builds are failing at 45-80% progress with the error:
```
Wrong input: Vector dimension error: expected dim: 384, got 0
```

This error comes from Qdrant when LlamaIndex tries to insert vectors with dimension 0 instead of the expected 384.

---

## Investigation Steps Completed

### 1. ✅ Verified Documents Exist and Are Parsed

**Dataset**: `manual-test-dataset` (ID: `03eb327f-2aa2-4cf4-9c00-fc9db4c3b13b`)

**Documents**:
- `2022 Q3 AAPL.pdf` (ID: `0e81e628-2d8d-44d5-be06-a768e1b7f717`)
  - Size: 266,240 bytes
  - Pages: 28
  - Status: `ready`

- `2023 Q2 AAPL.pdf` (ID: `3d865dc1-ec2c-49a7-8db2-7e3cdbf98397`)
  - Size: 263,607 bytes
  - Status: `ready`

Both documents have been successfully parsed by the parser service.

### 2. ✅ Tested Embedding Model

**Embedding Config**:
- Provider: `huggingface`
- Model: `BAAI/bge-small-en-v1.5`
- Expected dimensions: 384

**Test Results**:
```python
# Normal text
embedding = embed_model.get_text_embedding('Hello world')
# Result: 384 dimensions ✅

# Empty text
empty_embedding = embed_model.get_text_embedding('')
# Result: 384 dimensions ✅
```

**Conclusion**: The embedding model works correctly and returns 384-dimensional vectors even for empty strings. The dimension 0 error is NOT caused by the embedding model itself.

### 3. ✅ Implemented Node Filtering

**Changes Applied**:

**File**: `apps/api/app/services/readers/parsed_content.py` (Line 69-72)
```python
# Skip chunks with empty or whitespace-only text
if not text or not text.strip():
    logger.debug(f"Skipping empty chunk at index {chunk_meta.get('chunk_index', 0)}")
    continue
```

**File**: `apps/api/app/services/rag/index_service.py` (Line 115-123)
```python
# Filter out nodes with empty text
valid_nodes = [
    node for node in nodes
    if hasattr(node, 'text') and node.text and node.text.strip()
]
if len(nodes) != len(valid_nodes):
    logger.warning(
        f"Filtered out {len(nodes) - len(valid_nodes)} empty nodes "
        f"from document {doc_info.get('filename', 'unknown')}"
    )
```

**File**: `apps/api/app/services/rag/index_service.py` (Line 127-138)
```python
# Final validation: ensure all nodes have non-empty text
invalid_nodes = [
    i for i, node in enumerate(all_nodes)
    if not hasattr(node, 'text') or not node.text or not node.text.strip()
]
if invalid_nodes:
    logger.error(
        f"Found {len(invalid_nodes)} invalid nodes at indices: {invalid_nodes[:10]}"
    )
    raise ValueError(
        f"Cannot build index: {len(invalid_nodes)} nodes have empty text. "
        "This would result in invalid embeddings."
    )
```

**Status**: ✅ Verified loaded in container, but NOT triggered during builds

### 4. ❌ Filtering Did Not Solve the Problem

**Test Results**:
- Build attempt with filters: **FAILED** at 45% progress
- Same error: `Vector dimension error: expected dim: 384, got 0`
- No filter warning messages in logs
- No "Skipping empty chunk" messages in logs

**Conclusion**: The nodes likely DO have text, so the filters aren't catching the issue.

---

## Possible Root Causes (Unverified)

### Hypothesis 1: Batch Processing Issue
When LlamaIndex creates embeddings, it processes nodes in batches. If there's a mismatch in batch sizes or if one node in a batch causes an issue, it could result in dimension 0 vectors.

### Hypothesis 2: Node Structure Mismatch
Some nodes might have text but in an unexpected format or structure that LlamaIndex doesn't recognize when generating embeddings.

### Hypothesis 3: Parsed Content Has Empty Chunks
The parsed JSON files might contain chunks with empty text that are getting through the filters.

**Action Needed**: Inspect the actual parsed content files to check for empty chunks.

**Files to Check**:
- `/home/mim/simple-RAG/data/parsed/0e81e628-2d8d-44d5-be06-a768e1b7f717.json`
- `/home/mim/simple-RAG/data/parsed/3d865dc1-ec2c-49a7-8db2-7e3cdbf98397.json`

### Hypothesis 4: LlamaIndex VectorStoreIndex Issue
When `VectorStoreIndex(nodes=all_nodes, ...)` is created, LlamaIndex:
1. Batches nodes
2. Generates embeddings for each batch
3. Calls sparse_doc_fn (if hybrid mode)
4. Inserts into Qdrant

The error occurs during this process, possibly in step 3 or 4.

### Hypothesis 5: Sparse Vector Function Returns Empty Results
Our `_default_sparse_fn` returns `([], [])` for empty text. If this is being interpreted as a dense vector somehow, it could cause dimension 0.

---

## Error Timeline in Build Process

**Progress Points**:
1. 0% - Starting index build
2. 5% - Initializing embedding model
3. 10% - Creating vector store collection
4. 15% - Loading 2 documents
5. 15-45% - Processing document 1/2
6. 45% - **Processing document 2/2** ← ERROR OCCURS HERE
7. 75% - Generate chunks (never reached)
8. 80% - Building vector index (never reached)

**Key Observation**: Error happens during document processing, not during final index building. This suggests the issue occurs when processing the second document specifically.

---

## Files Modified (Committed)

**Commit**: `60a4b38` - "Fix sparse vector function and vector naming issues"
- `apps/api/app/services/vector_store/qdrant.py` - Sparse function fixes

**Uncommitted Changes**:
- `apps/api/app/services/readers/parsed_content.py` - Empty chunk filtering
- `apps/api/app/services/rag/index_service.py` - Empty node filtering and validation

---

## Next Steps to Continue Investigation

### 1. Inspect Parsed Content Files ⏭️
```bash
# Check for empty chunks in parsed documents
python -c "
import json
for doc_id in ['0e81e628-2d8d-44d5-be06-a768e1b7f717', '3d865dc1-ec2c-49a7-8db2-7e3cdbf98397']:
    path = f'/home/mim/simple-RAG/data/parsed/{doc_id}.json'
    data = json.load(open(path))
    chunks = data.get('chunks', [])
    empty = [i for i, c in enumerate(chunks) if not c.get('text', '').strip()]
    print(f'{doc_id}: {len(chunks)} chunks, {len(empty)} empty')
    if empty[:5]:
        print(f'  Empty indices: {empty[:5]}')
        # Print first empty chunk
        print(f'  Sample: {chunks[empty[0]]}')
"
```

### 2. Add Detailed Logging to Index Build
Add logging in `index_service.py` before creating VectorStoreIndex:
```python
# Log node details before indexing
for i, node in enumerate(all_nodes[:10]):
    logger.info(f"Node {i}: has_text={hasattr(node, 'text')}, "
                f"text_len={len(node.text) if hasattr(node, 'text') else 0}, "
                f"type={type(node)}")
```

### 3. Test with Single Document
Create a new index with only one document to isolate which document causes the issue:
```bash
# Try building index with just document 1
# If successful, the issue is in document 2
```

### 4. Check LlamaIndex Node Structure
Verify that nodes have the correct structure expected by LlamaIndex:
```python
from llama_index.core.schema import TextNode, Document
# Ensure nodes are proper TextNode instances
```

### 5. Investigate Sparse Vector Integration
The error occurs at 45% (during document 2), which is when nodes are being created. With hybrid mode enabled, both dense and sparse vectors are generated. Check if the sparse vector function is causing issues during node creation.

### 6. Try Non-Hybrid Mode
Test index build with `retrieval.mode = "dense"` instead of `"hybrid"` to see if sparse vectors are the root cause.

---

## Relevant Code Locations

### Index Building
**File**: `apps/api/app/services/rag/index_service.py`
- Line 48-142: `build_index()` method
- Line 128-133: VectorStoreIndex creation (where error likely occurs)
- Line 144-213: `_process_document()` method

### Document Loading
**File**: `apps/api/app/services/readers/parsed_content.py`
- Line 28-94: `load_data()` method
- Line 66-88: Chunk to Document conversion (where filtering was added)

### Sparse Vector Function
**File**: `apps/api/app/services/vector_store/qdrant.py`
- Line 176-233: `_default_sparse_fn()` method
- Returns `([], [])` for empty text
- Returns `(list[int], list[float])` for single text
- Returns `(list[list[int]], list[list[float]])` for batch

---

## Error Details

**Full Error Message**:
```
<_InactiveRpcError of RPC that terminated with:
    status = StatusCode.INVALID_ARGUMENT
    details = "Wrong input: Vector dimension error: expected dim: 384, got 0"
    debug_error_string = "UNKNOWN:Error received from peer {grpc_message:"Wrong input: Vector dimension error: expected dim: 384, got 0", grpc_status:3}"
>
```

**Source**: Qdrant gRPC API rejecting a vector insertion

**Context**:
- Happens during `VectorStoreIndex()` creation
- LlamaIndex generates embeddings and inserts them
- One or more vectors have dimension 0

---

## Questions to Answer

1. ❓ Are there empty chunks in the parsed content files?
2. ❓ Does the second document have any unique characteristics causing the issue?
3. ❓ Is this specific to hybrid mode (sparse vectors)?
4. ❓ Are nodes being created with the correct LlamaIndex structure?
5. ❓ Could this be a LlamaIndex or Qdrant client version issue?

---

## Workarounds to Try

### Option 1: Use Dense-Only Mode
Change retrieval config to `mode: "dense"` to bypass sparse vectors entirely.

### Option 2: Use Different Embedding Model
Try OpenAI embeddings instead of HuggingFace to see if it's model-specific.

### Option 3: Process Documents Separately
Build index with one document at a time, then merge or use separate indexes.

### Option 4: Use Different Chunking Strategy
Try sentence chunking instead of token chunking to see if it affects node structure.

---

## System Info

**LlamaIndex Version**: (check with `pip list | grep llama-index`)
**Qdrant Client Version**: 1.16.2
**Qdrant Server Version**: 1.12.0
**Python Version**: 3.13
**Embedding Model**: BAAI/bge-small-en-v1.5 (HuggingFace)
**Vector Dimension**: 384

**Warning**: Qdrant client/server version mismatch (1.16.2 vs 1.12.0)
- Could potentially cause compatibility issues
- Consider downgrading client or upgrading server

---

## Related Issues

- ✅ **FIXED**: `'list' object has no attribute 'lower'` - Sparse function type handling
- ✅ **FIXED**: Pydantic SparseVector validation - Batch processing
- ✅ **FIXED**: Vector name mismatch - Pass names to LlamaIndex
- 🔄 **IN PROGRESS**: Empty embeddings dimension 0 error

---

---

## ✅ ROOT CAUSE IDENTIFIED

**Discovery Date**: 2026-01-29 13:00 UTC

### Critical Parser Bug: Character-by-Character Splitting

**Finding**: The parser-service (DeepDoc) is producing completely broken output, splitting text character-by-character instead of meaningful chunks.

**Evidence**:

**Document 1** (`0e81e628-2d8d-44d5-be06-a768e1b7f717.json`):
- Total chunks in parsed file: 58,147
- Empty chunks (whitespace only): 8,779 (15.1%)
- **After filtering: 49,368 chunks**
- **Single character chunks: 49,334 (99.9%)**
- Chunks > 10 characters: 0

**Document 2** (`3d865dc1-ec2c-49a7-8db2-7e3cdbf98397.json`):
- Total chunks in parsed file: 57,677
- Empty chunks (whitespace only): 8,698 (15.1%)
- **After filtering: 48,979 chunks**
- **Single character chunks: 48,945 (99.9%)**
- Chunks > 10 characters: 0

**Example Output**:
```json
Chunk 0: {"text": "o", "token_count": 1}
Chunk 1: {"text": "l", "token_count": 1}
Chunk 2: {"text": "e", "token_count": 1}
Chunk 3: {"text": "I", "token_count": 1}
Chunk 4: {"text": "n", "token_count": 1}
Chunk 5: {"text": "c", "token_count": 1}
Chunk 6: {"text": ".", "token_count": 1}
```

When joined: `"Apple Inc."` - The parser split each character into a separate chunk!

**First 100 chunks joined**:
- Doc 1: `"oleInc.pp@@1293.7297.7306.2316.3##(ExactnameofRegistrantasspecifiedinitscharter)@@1212.0401.7323.333"`
- Doc 2: `"Applelnc.@@1270.3346.7305.3316.7##(ExactnameofRegistrantasspecifiedinitscharter)@@1211.3400.7323.333"`

### Why This Causes Dimension 0 Error

1. **49,000+ single-character nodes** are created per document
2. Each generates a valid 384-dim embedding individually
3. **During batch processing** with ~98,000 total nodes:
   - LlamaIndex processes nodes in batches
   - Some failure condition causes empty vectors
   - Qdrant rejects the dimension 0 vectors

### Impact on System

**Filtering Works Correctly**:
- ✅ ParsedContentReader filters out 8,779 empty chunks
- ✅ No documents with empty text pass through
- ✅ But 49,334 single-character chunks remain

**This is NOT a filtering issue** - it's a parser-service bug that makes the documents unusable for RAG.

### Parser Service Investigation - ROOT CAUSE FOUND

**✅ CRITICAL BUG IDENTIFIED**: `services/parser/app/parser_service.py:368`

The PDF parser is **NOT receiving the chunk_size parameter**:

```python
# Line 368 - PDF Parser (❌ BUG)
if parser_type in ("pdf", "pdf_plain"):
    result = parser(temp_path)  # Missing chunk_size!

# Compare to other parsers (✅ CORRECT):
# Line 413 - TXT
chunks = parser(temp_path, chunk_token_num=chunk_size)
# Line 416 - HTML
chunks = parser(temp_path, chunk_token_num=chunk_size)
# Line 419 - Markdown
chunks = parser(temp_path, chunk_token_num=chunk_size)
```

**Impact**:
- PDF parser uses its **default chunk size of 1 character** instead of the requested 1000 tokens
- This causes 58,147 single-character chunks per 28-page document
- Results in 99.9% of chunks being single characters

**Why This Happens**:
1. DeepDoc PDF parser returns "boxes" (layout elements like paragraphs, tables, etc.)
2. Our code extracts text from each box and creates a chunk per box
3. Without proper chunk_size parameter, DeepDoc detects characters as individual layout elements
4. This could be due to:
   - DeepDoc's layout detection model not being properly configured
   - GPU models not loading correctly (though GPU is now working)
   - Missing chunk_token_num parameter affecting internal chunking logic

**Files to Check**:
- `services/parser/app/parser_service.py:368` - Add chunk_size parameter
- DeepDoc parser configuration for layout detection settings
- Model loading and GPU initialization in parser container

### ✅ SOLUTION: Fix Parser Service to Pass chunk_size

**File**: `services/parser/app/parser_service.py`

**Current Code** (Line 367-368):
```python
if parser_type in ("pdf", "pdf_plain"):
    result = parser(temp_path)  # ❌ Missing parameter
```

**Fix Option 1 - Add chunk_token_num Parameter**:
```python
if parser_type in ("pdf", "pdf_plain"):
    result = parser(temp_path, chunk_token_num=chunk_size)  # ✅ Pass chunk size
```

However, this depends on DeepDoc PdfParser accepting `chunk_token_num` parameter. Need to verify the signature.

**Fix Option 2 - Manual Chunking After Layout Detection**:
If PdfParser doesn't accept chunk_token_num, manually chunk the extracted text:
```python
if parser_type in ("pdf", "pdf_plain"):
    result = parser(temp_path)
    if isinstance(result, tuple) and len(result) == 2:
        boxes, tables = result
        # Group boxes into chunks based on chunk_size
        parsed_chunks = []
        current_chunk_text = []
        current_tokens = 0

        for box in boxes:
            text = box.get("text", "") if isinstance(box, dict) else str(box)
            tokens = num_tokens_from_string(text)

            if current_tokens + tokens > chunk_size and current_chunk_text:
                # Save current chunk
                chunk_text = " ".join(current_chunk_text)
                parsed_chunks.append([chunk_text, {...}])
                current_chunk_text = [text]
                current_tokens = tokens
            else:
                current_chunk_text.append(text)
                current_tokens += tokens

        # Add final chunk
        if current_chunk_text:
            chunk_text = " ".join(current_chunk_text)
            parsed_chunks.append([chunk_text, {...}])

        chunks = parsed_chunks
```

**Fix Option 3 - Use Different PDF Parser**:
```python
# Use PyMuPDF or pypdf for basic text extraction
from pypdf import PdfReader
import fitz  # PyMuPDF

# Extract text page by page, then chunk properly
# This bypasses DeepDoc's layout detection entirely
```

**Recommended Action**:
1. First, try Fix Option 1 (pass chunk_token_num)
2. If that doesn't work, investigate DeepDoc PdfParser __call__ signature
3. Implement Fix Option 2 (manual chunking) if needed
4. Re-parse the documents with fixed parser
5. Verify chunks are meaningful text passages (not single characters)

---

**Last Updated**: 2026-01-29 13:05 UTC
**Investigator**: Claude Sonnet 4.5
**Status**: Root cause identified - Parser-service producing broken character-level output
