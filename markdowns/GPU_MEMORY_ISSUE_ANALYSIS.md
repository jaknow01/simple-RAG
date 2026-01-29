# GPU Memory Exhaustion Analysis & Solutions

**Date**: 2026-01-29
**Issue**: Parser failing with ONNX Runtime GPU out-of-memory errors
**Status**: ✅ ROOT CAUSE IDENTIFIED - Solutions proposed

---

## Problem Summary

Parser service crashes during PDF processing with:
```
[ONNXRuntimeError] : 6 : RUNTIME_EXCEPTION : Non-zero status code returned while running Clip node
Available memory of 1048576 is smaller than requested bytes of 123863040
```

**Translation**: Only **1 MB available** when trying to allocate **118 MB** for OCR processing.

---

## Root Cause Analysis

### GPU Hardware
```
GPU: NVIDIA GeForce RTX 3060 Laptop GPU
Total Memory: 6144 MB (6 GB)
Currently Used: 2945 MB
Currently Free: 2863 MB (system level)
```

### The Problem

**ONNX Runtime Memory Arena Exhaustion**:
1. ONNX Runtime uses a **BFCArena** (Best Fit with Coalescing) memory allocator
2. Default limit per model: **2048 MB** (2 GB)
3. Multiple models loaded: Text detector, Text recognizer, Layout recognizer, etc.
4. Each model gets its own 2 GB arena = **potential 6+ GB usage**
5. With only 6 GB total GPU memory, this causes **conflicts and fragmentation**

**Batch Processing**:
- OCR text recognizer processes **16 images per batch** (hardcoded)
- Large/complex PDFs can have **100+ text boxes per page**
- Each box image must be loaded into GPU memory for batch processing
- With multiple models loaded, batch processing exhausts available memory

### Error Location

**File**: `/app/deepdoc/vision/ocr.py:403`
```python
def __call__(self, img_list):
    batch_num = self.rec_batch_num  # = 16
    for beg_img_no in range(0, img_num, batch_num):
        # Process batch of 16 images
        outputs = self.predictor.run(None, input_dict, self.run_options)
```

**File**: `/app/deepdoc/parser/pdf_parser.py:585`
```python
# Passes ALL text boxes from a page to OCR
texts = self.ocr.recognize_batch([b["box_image"] for b in boxes_to_reg], device_id)
```

---

## Available Configuration Options

### 1. GPU Memory Limit per Model

**Environment Variable**: `OCR_GPU_MEM_LIMIT_MB`
- **Default**: `2048` (2 GB)
- **Location**: `/home/mim/ragflow/deepdoc/vision/ocr.py:110`
- **Effect**: Limits how much GPU memory each ONNX Runtime model can use

### 2. Memory Arena Extension Strategy

**Environment Variable**: `OCR_ARENA_EXTEND_STRATEGY`
- **Default**: `kNextPowerOfTwo`
- **Options**:
  - `kNextPowerOfTwo`: Doubles arena size each time (can waste memory)
  - `kSameAsRequested`: Allocates exactly what's needed (better for limited memory)
- **Location**: `/home/mim/ragflow/deepdoc/vision/ocr.py:111`

### 3. Thread Control

**Environment Variables**:
- `OCR_INTRA_OP_NUM_THREADS`: Default `2` - Threads within an operation
- `OCR_INTER_OP_NUM_THREADS`: Default `2` - Threads for parallel ops
- **Location**: `/home/mim/ragflow/deepdoc/vision/ocr.py:104-105`

### 4. Batch Size (Not Configurable - Code Change Needed)

**Current**: Hardcoded to `16` in `/home/mim/ragflow/deepdoc/vision/ocr.py:142`
```python
class TextRecognizer:
    def __init__(self, model_dir, device_id: int | None = None):
        self.rec_batch_num = 16  # ← Hardcoded
```

---

## Proposed Solutions

### Solution 1: Reduce GPU Memory Limit (RECOMMENDED - No Code Changes)

**Rationale**: With multiple models loaded (detector, recognizer, layout), the default 2 GB per model is too high. Reducing to 1 GB per model allows more models to coexist.

**Implementation**:
```yaml
# docker-compose.yml - Add to parser environment
environment:
  - DEVICE=${DEVICE:-cuda:0}
  - PARALLEL_DEVICES=${PARALLEL_DEVICES:-1}
  - OCR_GPU_MEM_LIMIT_MB=1024  # 1 GB per model (down from 2 GB)
  - OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested  # Better memory efficiency
```

**Expected Result**:
- Each model uses max 1 GB instead of 2 GB
- More headroom for batch processing
- Reduced fragmentation with kSameAsRequested strategy

---

### Solution 2: Make Batch Size Configurable (BETTER - Requires Code Change)

**Rationale**: Allowing smaller batch sizes (e.g., 8 or 4 instead of 16) reduces peak memory usage during batch processing.

**Implementation**:

**File**: `deepdoc/vision/ocr.py:142`
```python
class TextRecognizer:
    def __init__(self, model_dir, device_id: int | None = None):
        # Make batch size configurable via environment variable
        self.rec_batch_num = int(os.environ.get("OCR_BATCH_SIZE", "16"))
```

**Then in docker-compose.yml**:
```yaml
environment:
  - OCR_BATCH_SIZE=8  # Process 8 images per batch instead of 16
  - OCR_GPU_MEM_LIMIT_MB=1024
  - OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
```

**Expected Result**:
- Lower peak memory usage per batch
- More gradual memory allocation
- Better for GPUs with limited memory (like laptop GPUs)

---

### Solution 3: Hybrid Approach (BEST - Combines Both)

**Implementation**:

1. **Add configurable batch size** (code change)
2. **Tune GPU memory and arena settings** (environment variables)
3. **Add retry logic with smaller batches on OOM** (code change)

**Environment Variables**:
```yaml
environment:
  - OCR_BATCH_SIZE=8
  - OCR_GPU_MEM_LIMIT_MB=1024
  - OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
  - OCR_INTRA_OP_NUM_THREADS=2
  - OCR_INTER_OP_NUM_THREADS=2
```

**Code Enhancement** (optional):
```python
# In ocr.py __call__ method, add OOM retry logic
try:
    outputs = self.predictor.run(None, input_dict, self.run_options)
except onnxruntime.capi.onnxruntime_pybind11_state.RuntimeException as e:
    if "memory" in str(e).lower():
        # Retry with half the batch size
        logger.warning(f"OOM error, retrying with smaller batch")
        # Split batch and retry...
```

---

## Testing Plan

### Phase 1: Environment Variables Only (Quick Test)

1. **Update docker-compose.yml**:
   ```bash
   # Add environment variables
   vim docker-compose.yml
   ```

2. **Restart parser**:
   ```bash
   docker compose restart parser
   ```

3. **Re-parse test document**:
   ```bash
   curl -X POST "http://localhost:8080/api/v1/documents/0e81e628-2d8d-44d5-be06-a768e1b7f717/parse"
   ```

4. **Monitor logs**:
   ```bash
   docker logs -f rag-parser | grep -E "(ERROR|success=True|parsed:)"
   ```

**Expected**: Fewer OOM errors, successful parsing

### Phase 2: Add Configurable Batch Size (If Needed)

If Phase 1 doesn't fully resolve the issue:

1. **Modify DeepDoc code** to make batch size configurable
2. **Rebuild parser container**
3. **Set `OCR_BATCH_SIZE=8` or lower**
4. **Retest**

---

## Configuration Recommendations

### For 6 GB GPU (Current Hardware)

**Conservative** (Most Stable):
```yaml
OCR_GPU_MEM_LIMIT_MB=1024          # 1 GB per model
OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
OCR_BATCH_SIZE=8                   # If code change applied
```

**Balanced** (Recommended):
```yaml
OCR_GPU_MEM_LIMIT_MB=1536          # 1.5 GB per model
OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
OCR_BATCH_SIZE=12                  # If code change applied
```

**Aggressive** (Max Performance, Risk of OOM):
```yaml
OCR_GPU_MEM_LIMIT_MB=2048          # Current default
OCR_ARENA_EXTEND_STRATEGY=kNextPowerOfTwo
OCR_BATCH_SIZE=16                  # Current default
```

### For 8+ GB GPU

```yaml
OCR_GPU_MEM_LIMIT_MB=2048
OCR_ARENA_EXTEND_STRATEGY=kNextPowerOfTwo
OCR_BATCH_SIZE=16
```

---

## Monitoring Commands

### Check GPU Memory Usage
```bash
nvidia-smi --query-gpu=memory.used,memory.free --format=csv -l 1
```

### Watch Parser Logs for Errors
```bash
docker logs -f rag-parser 2>&1 | grep --line-buffered -E "(ERROR|memory|OOM|success)"
```

### Check Successful vs Failed Parses
```bash
docker logs rag-parser | grep "parsed:" | awk '{print $NF}' | sort | uniq -c
```

---

## Fallback: CPU-Only Mode

If GPU issues persist, can fall back to CPU:

```yaml
environment:
  - DEVICE=cpu
  # Remove GPU-specific env vars
```

**Trade-off**: Much slower (~10-20x) but no memory constraints.

---

## Next Steps

1. **Implement Solution 1** (environment variables only) - **RECOMMENDED FIRST**
2. Test with problematic documents
3. If issues persist, implement Solution 2 (configurable batch size)
4. Document results and optimal settings for this hardware

---

**Last Updated**: 2026-01-29 14:30 UTC
**Author**: Claude Sonnet 4.5
**Status**: Solutions identified, ready for implementation
