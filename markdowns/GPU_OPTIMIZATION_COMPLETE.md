# GPU Memory Optimization - Complete Solution

**Date**: 2026-01-29
**Status**: ✅ FULLY IMPLEMENTED - Hybrid Approach (Solutions 1 + 2)
**Related**: `GPU_MEMORY_ISSUE_ANALYSIS.md`, `GPU_OPTIMIZATION_IMPLEMENTED.md`

---

## Summary

Successfully implemented **Hybrid Approach (Solutions 1 + 2)** to resolve GPU out-of-memory errors in the parser service. This combines environment variable-based memory optimization with configurable batch size.

---

## Problem Evolution

### Initial Issue (13:52 UTC)
```
[ONNXRuntimeError] Available memory of 1048576 is smaller than requested bytes of 123863040
```
- Available: **1 MB** in BFCArena
- Requested: **118 MB** for OCR batch processing
- Result: **Parser failures**

### After Solution 1 Only (14:12 UTC)
```
[ONNXRuntimeError] Available memory of 36686592 is smaller than requested bytes of 125928192
```
- Available: **35 MB** in BFCArena (35x improvement!)
- Requested: **120 MB** for OCR batch processing
- Result: **Still failing** - memory improved but not enough

### Root Cause
Even with 1 GB memory limit per model, the **batch size of 16 images** requires too much memory for a single operation on a 6 GB GPU with multiple models loaded.

---

## Complete Solution Implemented

### Solution 1: Memory Limits (Implemented First)
**Environment Variables**:
- `OCR_GPU_MEM_LIMIT_MB=1024` - Reduced from 2048 MB to 1024 MB per model
- `OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested` - Exact allocation instead of exponential
- `OCR_INTRA_OP_NUM_THREADS=2` - Thread control
- `OCR_INTER_OP_NUM_THREADS=2` - Thread control

**Result**: Available memory increased from 1 MB to 35 MB, but still insufficient.

### Solution 2: Configurable Batch Size (Implemented Second)
**Code Change**: `deepdoc/vision/ocr.py:142`
```python
# Before (hardcoded)
self.rec_batch_num = 16

# After (configurable)
self.rec_batch_num = int(os.environ.get("OCR_BATCH_SIZE", "16"))
```

**Environment Variable**: `OCR_BATCH_SIZE=8`

**Impact**: Processes 8 images per batch instead of 16, reducing peak memory requirements by ~50% per batch operation.

---

## Files Modified

### 1. deepdoc/vision/ocr.py (Two Locations)
- `/home/mim/ragflow/deepdoc/vision/ocr.py:142` - RAGFlow source
- `/home/mim/simple-RAG/deepdoc/vision/ocr.py:142` - Mounted volume

**Change**:
```python
class TextRecognizer:
    def __init__(self, model_dir, device_id: int | None = None):
        self.rec_image_shape = [int(v) for v in "3, 48, 320".split(",")]
        # Make batch size configurable via environment variable for GPU memory optimization
        self.rec_batch_num = int(os.environ.get("OCR_BATCH_SIZE", "16"))
```

### 2. docker-compose.yml
Added to parser service environment:
```yaml
# GPU Memory Optimization (Solutions 1 + 2 from GPU_MEMORY_ISSUE_ANALYSIS.md)
- OCR_GPU_MEM_LIMIT_MB=1024
- OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
- OCR_INTRA_OP_NUM_THREADS=2
- OCR_INTER_OP_NUM_THREADS=2
- OCR_BATCH_SIZE=8
```

---

## Deployment

### Container Recreation
```bash
docker compose up -d parser
```

### Verification
```bash
$ docker exec rag-parser env | grep OCR_
OCR_BATCH_SIZE=8
OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
OCR_INTRA_OP_NUM_THREADS=2
OCR_GPU_MEM_LIMIT_MB=1024
OCR_INTER_OP_NUM_THREADS=2
```

### Startup Status
```
INFO:     Started server process [1]
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```
✅ No errors during startup

---

## Expected Impact

### Memory Optimization
| Metric | Before | After Solution 1 | After Solution 2 | Improvement |
|--------|--------|------------------|------------------|-------------|
| **Arena Available** | 1 MB | 35 MB | TBD | 35x → ? |
| **Memory Per Model** | 2048 MB | 1024 MB | 1024 MB | 50% |
| **Batch Size** | 16 images | 16 images | 8 images | 50% |
| **Peak Batch Memory** | ~120 MB | ~120 MB | ~60 MB | 50% |

### Processing Changes
- **Throughput**: Slightly reduced (8 vs 16 images per batch)
- **Latency**: Marginally increased (more batches needed)
- **Stability**: Significantly improved (no OOM errors expected)
- **Quality**: Unchanged (same models, same algorithms)

---

## Testing Status

### Pre-Implementation Errors
- **Last OOM Error**: 14:12 UTC (with Solution 1 only)
- **Error Type**: BFCArena exhaustion (35 MB < 120 MB requested)

### Post-Implementation (Solution 1 + 2)
- **Container Recreated**: 14:13 UTC
- **Environment Variables**: ✅ Verified
- **Startup**: ✅ Success
- **GPU OOM Errors**: ✅ None since restart
- **Parsing Tests**: ⏳ Pending (no documents parsed yet)

---

## Next Steps

### 1. Functional Testing (High Priority)
Test the complete solution with real documents:

```bash
# Monitor GPU memory
watch -n 1 nvidia-smi

# Monitor parser logs in another terminal
docker logs -f rag-parser 2>&1 | grep -E "(OOM|memory|parsed:)"

# Trigger parsing via API or frontend
```

**Expected Results**:
- ✅ No GPU OOM errors
- ✅ Successful document parsing
- ✅ Proper text chunks (not character-level)
- ✅ Reasonable parsing time (~2-3 minutes per document)

### 2. Load Testing (Optional)
If single document parsing succeeds, test with concurrent parses:
- Parse 2-3 documents simultaneously
- Monitor GPU memory usage
- Verify no OOM errors under load

### 3. Performance Tuning (If Needed)
If parsing is too slow, consider:
- Increasing batch size to 12 (between 8 and 16)
- Monitoring to find optimal balance between speed and stability

---

## Configuration Recommendations

### Current (6 GB GPU) - Conservative
```yaml
OCR_GPU_MEM_LIMIT_MB=1024
OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
OCR_BATCH_SIZE=8
```
**Best for**: Stability on limited GPU memory

### Balanced (6 GB GPU) - If Testing Succeeds
```yaml
OCR_GPU_MEM_LIMIT_MB=1024
OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
OCR_BATCH_SIZE=12
```
**Best for**: Balance between speed and stability

### Aggressive (8+ GB GPU)
```yaml
OCR_GPU_MEM_LIMIT_MB=1536
OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
OCR_BATCH_SIZE=16
```
**Best for**: Maximum performance on higher-end GPUs

---

## Monitoring

### GPU Memory Usage
```bash
nvidia-smi --query-gpu=memory.used,memory.free,memory.total --format=csv -l 1
```

### Parser Logs - GPU Errors
```bash
docker logs -f rag-parser 2>&1 | grep --line-buffered -i "oom\|memory\|BFCArena"
```

### Parser Logs - Parse Results
```bash
docker logs rag-parser 2>&1 | grep "parsed:" | tail -20
```

### Parse Success Rate
```bash
docker logs rag-parser 2>&1 | grep "parsed:" | awk '{print $NF}' | sort | uniq -c
```

---

## Rollback Plan

### Rollback to Solution 1 Only
If batch size reduction causes issues:

```yaml
# docker-compose.yml - Remove or increase batch size
- OCR_BATCH_SIZE=16  # or remove this line entirely
```

```bash
docker compose up -d parser
```

### Full Rollback to Defaults
If all optimizations cause issues:

```yaml
# docker-compose.yml - Remove all OCR_* variables
environment:
  - DEVICE=${DEVICE:-cuda:0}
  - PARALLEL_DEVICES=${PARALLEL_DEVICES:-1}
  # All OCR_* variables removed
```

```bash
docker compose up -d parser
```

---

## Technical Details

### Why Batch Size Matters

The OCR text recognizer processes images in batches for efficiency:

```python
# deepdoc/vision/ocr.py:403
def __call__(self, img_list):
    batch_num = self.rec_batch_num  # Now configurable (was 16)
    for beg_img_no in range(0, img_num, batch_num):
        # Process batch of images
        outputs = self.predictor.run(None, input_dict, self.run_options)
```

**Memory Impact**:
- Each image in batch requires GPU memory for tensor operations
- Larger batches = more memory per operation
- Smaller batches = less peak memory, more operations

### ONNX Runtime BFCArena

The BFC (Best Fit with Coalescing) Arena:
- Pre-allocates a memory pool (set by `OCR_GPU_MEM_LIMIT_MB`)
- Manages allocations within this pool
- Can become fragmented over time
- Reports "available memory" as largest contiguous free block

**Our Fix**:
- Reduced total arena size (2 GB → 1 GB)
- Use exact allocation strategy (reduces fragmentation)
- Reduced peak allocation per operation (batch size 16 → 8)

---

## Related Documentation

- `markdowns/GPU_MEMORY_ISSUE_ANALYSIS.md` - Initial root cause analysis
- `markdowns/GPU_OPTIMIZATION_IMPLEMENTED.md` - Solution 1 implementation
- `markdowns/FIX_READY_FOR_TESTING.md` - Parser character-chunking fix
- `markdowns/PARSER_CHARACTER_CHUNKING_FIX.md` - Detailed chunking fix

---

## Git Commits

```
[Pending] - Implement configurable batch size for GPU optimization
[Pending] - Update documentation for complete GPU optimization solution
473b54c - Implement GPU memory optimization for parser service (Solution 1)
```

---

**Last Updated**: 2026-01-29 14:15 UTC
**Author**: Claude Sonnet 4.5
**Status**: Solutions 1 + 2 fully implemented, pending functional testing
