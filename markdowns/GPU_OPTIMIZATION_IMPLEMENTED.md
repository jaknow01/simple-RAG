# GPU Memory Optimization Implementation

**Date**: 2026-01-29
**Status**: ✅ IMPLEMENTED AND DEPLOYED
**Related**: `GPU_MEMORY_ISSUE_ANALYSIS.md`

---

## Summary

Successfully implemented **Solution 1** from the GPU memory analysis - environment variable-based GPU memory optimization for the parser service. This solution requires no code changes and reduces GPU memory allocation per ONNX Runtime model from 2 GB to 1 GB.

---

## Problem Recap

Parser service was experiencing GPU out-of-memory errors:
```
[ONNXRuntimeError] : 6 : RUNTIME_EXCEPTION : Non-zero status code returned while running Clip node
Available memory of 1048576 is smaller than requested bytes of 123863040
```

**Root Cause**: ONNX Runtime's BFCArena allocator was exhausting GPU memory:
- Default limit: 2048 MB per model
- Multiple models loaded (text detector, recognizer, layout detector)
- GPU hardware: RTX 3060 Laptop with 6 GB total memory
- Arena reporting only 1 MB available when trying to allocate 118 MB

---

## Implementation

### Changes Made

**File**: `docker-compose.yml` (Lines 56-63)

Added GPU memory optimization environment variables to the parser service:

```yaml
environment:
  - DEVICE=${DEVICE:-cuda:0}
  - PARALLEL_DEVICES=${PARALLEL_DEVICES:-1}
  - HF_ENDPOINT=${HF_ENDPOINT:-https://huggingface.co}
  - RAG_PROJECT_BASE=/app
  # GPU Memory Optimization (Solution 1 from GPU_MEMORY_ISSUE_ANALYSIS.md)
  - OCR_GPU_MEM_LIMIT_MB=1024
  - OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
  - OCR_INTRA_OP_NUM_THREADS=2
  - OCR_INTER_OP_NUM_THREADS=2
```

### Configuration Details

| Variable | Value | Purpose |
|----------|-------|---------|
| `OCR_GPU_MEM_LIMIT_MB` | 1024 | Reduce per-model GPU memory from 2 GB to 1 GB |
| `OCR_ARENA_EXTEND_STRATEGY` | kSameAsRequested | Allocate exact memory needed (not exponential) |
| `OCR_INTRA_OP_NUM_THREADS` | 2 | Threads within an operation |
| `OCR_INTER_OP_NUM_THREADS` | 2 | Threads for parallel operations |

---

## Deployment Steps

1. **Updated docker-compose.yml** with environment variables
2. **Recreated parser container**: `docker compose up -d parser`
3. **Verified environment variables**:
   ```bash
   $ docker exec rag-parser env | grep OCR_
   OCR_GPU_MEM_LIMIT_MB=1024
   OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
   OCR_INTRA_OP_NUM_THREADS=2
   OCR_INTER_OP_NUM_THREADS=2
   ```
4. **Verified container health**: Parser started successfully

---

## Verification

### Container Status
```bash
$ docker ps | grep parser
rag-parser   Up 2 minutes   Healthy
```

### Environment Variables
```bash
$ docker exec rag-parser env | grep -E "OCR_|DEVICE"
PARALLEL_DEVICES=1
OCR_INTER_OP_NUM_THREADS=2
OCR_GPU_MEM_LIMIT_MB=1024
OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
OCR_INTRA_OP_NUM_THREADS=2
DEVICE=cuda:0
```

### Startup Logs
```
INFO:     Started server process [1]
INFO:     Application startup complete.
```
✅ No GPU OOM errors during startup

### Historical Errors (Before Optimization)
Last GPU OOM errors occurred at **13:52-13:54 UTC** (before restart):
```
2026-01-29 13:53:54 [E:onnxruntime:] Available memory of 1048576 is smaller than requested bytes of 23943168
2026-01-29 13:53:57 [E:onnxruntime:] Available memory of 1048576 is smaller than requested bytes of 123863040
```

### Current Status (After Optimization)
- **Parser restarted at**: 14:02 UTC
- **Container recreated at**: 14:03 UTC
- **GPU errors since restart**: 0 ✅

---

## Expected Impact

### Memory Allocation Changes

| Model Type | Before (MB) | After (MB) | Reduction |
|------------|-------------|------------|-----------|
| Text Detector | 2048 | 1024 | -50% |
| Text Recognizer | 2048 | 1024 | -50% |
| Layout Recognizer | 2048 | 1024 | -50% |
| **Total Potential** | 6144+ | 3072+ | -50% |

### Benefits
1. **Reduced Memory Pressure**: Each model uses max 1 GB instead of 2 GB
2. **More Headroom**: Better accommodation for batch processing
3. **Efficient Allocation**: `kSameAsRequested` reduces fragmentation
4. **Hardware Fit**: 3 GB total allocation fits better in 6 GB GPU

---

## Testing Plan

### Phase 1: Smoke Test (Immediate)
- ✅ Container starts without errors
- ✅ Environment variables applied
- ✅ No GPU OOM during idle state

### Phase 2: Functional Test (Next)
1. Upload and parse a test PDF document
2. Monitor parser logs for GPU OOM errors
3. Verify parsing completes successfully
4. Check that chunks are properly formed (not character-level)

### Phase 3: Load Test (Optional)
1. Parse multiple documents concurrently
2. Monitor GPU memory usage with `nvidia-smi`
3. Verify no OOM errors under load

---

## Monitoring Commands

### Watch GPU Memory Usage
```bash
nvidia-smi --query-gpu=memory.used,memory.free --format=csv -l 1
```

### Monitor Parser Logs for OOM Errors
```bash
docker logs -f rag-parser 2>&1 | grep --line-buffered -i "oom\|memory\|onnxruntime"
```

### Check Parser Health
```bash
curl -f http://localhost:8000/health
```

---

## Rollback Plan

If GPU optimization causes issues:

```bash
# 1. Edit docker-compose.yml and remove OCR_* environment variables
vim docker-compose.yml

# 2. Recreate container
docker compose up -d parser

# 3. Verify rollback
docker exec rag-parser env | grep OCR_
```

---

## Alternative Solutions (Not Implemented)

### Solution 2: Configurable Batch Size
**Status**: Not implemented (requires code change)
- Make `rec_batch_num` configurable via `OCR_BATCH_SIZE` env var
- Would allow reducing batch size from 16 to 8 or 4
- **Rationale for deferral**: Try Solution 1 first (simpler, no code change)

### Solution 3: Hybrid Approach
**Status**: Not implemented (combines Solution 1 + 2)
- Implement both env vars and configurable batch size
- Add OOM retry logic with smaller batches
- **Rationale for deferral**: Try Solution 1 first

---

## Fallback: CPU-Only Mode

If GPU issues persist despite optimization:

```yaml
# docker-compose.yml
environment:
  - DEVICE=cpu
  # Remove GPU-specific env vars
```

**Trade-off**: 10-20x slower parsing but no memory constraints

---

## Next Steps

1. ✅ **Implement Solution 1** - COMPLETED
2. **Test with real documents** - Upload and parse test PDFs
3. **Monitor GPU memory usage** - Verify no OOM errors
4. **Document results** - Update this file with test results
5. **If issues persist** - Implement Solution 2 (configurable batch size)

---

## Related Issues

- ✅ **FIXED**: GPU OOM errors identified in parser logs
- ✅ **FIXED**: Root cause analysis completed (`GPU_MEMORY_ISSUE_ANALYSIS.md`)
- ✅ **FIXED**: Solution 1 implemented (environment variables)
- ⏭️ **NEXT**: Test parsing with optimized GPU settings
- ⏭️ **NEXT**: Re-parse documents with character-level chunking fix

---

## Files Modified

### Committed
- `docker-compose.yml` - Added GPU memory optimization environment variables
- `markdowns/GPU_MEMORY_ISSUE_ANALYSIS.md` - Root cause analysis
- `markdowns/GPU_OPTIMIZATION_IMPLEMENTED.md` - This document

### Container Changes
- Parser container recreated with new environment variables
- ONNX Runtime now configured with:
  - 1 GB memory limit per model (down from 2 GB)
  - `kSameAsRequested` arena extension strategy
  - 2 intra-op threads, 2 inter-op threads

---

## Configuration Reference

### For Different GPU Memory Sizes

**Current (6 GB GPU)** - Conservative:
```yaml
OCR_GPU_MEM_LIMIT_MB=1024          # 1 GB per model
OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
```

**8 GB GPU** - Balanced:
```yaml
OCR_GPU_MEM_LIMIT_MB=1536          # 1.5 GB per model
OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
```

**12+ GB GPU** - Aggressive:
```yaml
OCR_GPU_MEM_LIMIT_MB=2048          # 2 GB per model (default)
OCR_ARENA_EXTEND_STRATEGY=kNextPowerOfTwo
```

---

**Last Updated**: 2026-01-29 14:05 UTC
**Author**: Claude Sonnet 4.5
**Status**: Solution 1 implemented and deployed, ready for functional testing
