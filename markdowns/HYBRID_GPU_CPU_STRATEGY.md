# Hybrid GPU/CPU Processing Strategy

**Date**: 2026-01-29
**Status**: 📋 PROPOSED - Best solution identified
**User Insight**: "Start with GPU, switch to CPU only when OOM starts happening"

---

## The Problem with Current Approach

**Current**: All CPU mode
- ✅ No data loss
- ✅ Reliable
- ❌ Slow for ALL documents (10-20x slower)

**User's insight**: "Why penalize short documents? GPU works fine for them!"

**Correct!** Most documents won't hit OOM:
- Short docs (10-20 pages): GPU works perfectly, no fragmentation issues
- Medium docs (30-50 pages): GPU works for 80-90% of pages
- Long docs (100+ pages): GPU fragments eventually

---

## The Hybrid Strategy

### Smart GPU/CPU Switching

```
Document Parsing Starts
    ↓
[GPU Mode] ← Fast processing
    ↓
Process page 1 ✅ (30 MB free in arena)
Process page 2 ✅ (25 MB free)
Process page 3 ✅ (22 MB free)
...
Process page 47 ✅ (12 MB free)
Process page 48 ✅ (8 MB free)
Process page 49 ❌ OOM! (2 MB free, need 15 MB)
    ↓
[Switch to CPU Mode] ← Graceful degradation
    ↓
Reload models on CPU (takes 10 seconds)
    ↓
Retry page 49 ✅ (CPU, no memory limits)
Process page 50 ✅
Process page 51 ✅
...
Continue on CPU until document complete
    ↓
Document Complete: Pages 1-48 fast (GPU), 49-end slow (CPU)
```

### Benefits

1. **Fast for most documents**: Short docs finish in seconds (GPU)
2. **Reliable for all documents**: Long docs complete (CPU fallback)
3. **No data loss**: CPU ensures 100% extraction
4. **Efficient resource use**: GPU used when it works, CPU when needed

---

## Implementation Strategy

### Three-Tier Approach

#### Tier 1: Per-Operation Fallback (Recommended)

Catch OOM at operation level, retry with CPU:

```python
class HybridOCR:
    def __init__(self):
        self.gpu_ocr = OCR(device="cuda")
        self.cpu_ocr = None  # Lazy load
        self.oom_count = 0
        self.use_cpu = False

    def __call__(self, image):
        # If we've switched to CPU mode, stay there
        if self.use_cpu:
            return self._cpu_process(image)

        # Try GPU first
        try:
            result = self.gpu_ocr(image)
            return result
        except ONNXRuntimeError as e:
            if "memory" in str(e).lower():
                self.oom_count += 1
                logging.warning(f"GPU OOM #{self.oom_count}, falling back to CPU for this operation")

                # After 3 OOMs, permanently switch to CPU for rest of document
                if self.oom_count >= 3:
                    logging.warning("Too many GPU OOMs, switching to CPU mode for rest of document")
                    self.use_cpu = True
                    self._load_cpu_models()

                # Retry with CPU
                return self._cpu_process(image)
            raise

    def _cpu_process(self, image):
        if self.cpu_ocr is None:
            self._load_cpu_models()
        return self.cpu_ocr(image)

    def _load_cpu_models(self):
        """Lazy load CPU models only when needed"""
        logging.info("Loading OCR models on CPU...")
        self.cpu_ocr = OCR(device="cpu")
        logging.info("CPU models loaded")

    def reset(self):
        """Reset for new document"""
        self.oom_count = 0
        self.use_cpu = False
```

**Benefits**:
- Automatic per-operation fallback
- After 3 OOMs, permanently switches to CPU for that document
- Next document starts fresh with GPU

#### Tier 2: Per-Document Strategy

Smarter approach - detect document characteristics:

```python
def parse_document(pdf_path):
    # Quick analysis
    page_count = get_page_count(pdf_path)
    avg_complexity = estimate_complexity(pdf_path)

    # Decision logic
    if page_count < 30 and avg_complexity < 5:
        # Short, simple doc - use GPU
        device = "cuda"
        logging.info(f"Using GPU for short document ({page_count} pages)")
    elif page_count > 100 or avg_complexity > 8:
        # Long or complex doc - start with CPU
        device = "cpu"
        logging.info(f"Using CPU for long document ({page_count} pages)")
    else:
        # Medium doc - try GPU with fallback
        device = "cuda"
        enable_cpu_fallback = True

    return parse_with_device(pdf_path, device, enable_cpu_fallback)
```

#### Tier 3: Arena Reset Between Documents

Prevent fragmentation buildup:

```python
def parse_multiple_documents(document_list):
    for i, doc in enumerate(document_list):
        logging.info(f"Parsing document {i+1}/{len(document_list)}")

        # Parse document
        result = parse_document(doc)

        # Reset GPU arena by reloading models
        if i < len(document_list) - 1:  # Not last document
            logging.info("Reloading models to reset GPU arena...")
            reload_ocr_models()  # Fresh arena, no fragmentation
            logging.info("Models reloaded, arena reset")

        yield result
```

---

## Why Memory Doesn't Get Freed Properly

### User Question: "Why does memory linger after batch processing?"

**Answer**: Memory IS freed, but it fragments.

### Visual Explanation

```
Batch Processing Timeline:

t=0: [████████████████████████] 1000 MB free

t=1: Allocate input tensors
     [■■■■░░░░░░░░░░░░░░░░░░] 950 MB free

t=2: Allocate intermediate calculations (while input still in use)
     [■■■■▓▓▓▓▓▓░░░░░░░░░░░░] 900 MB free

t=3: Free input, allocate output
     [░░░░▓▓▓▓▓▓■■■■░░░░░░░░] 900 MB free (but fragmented!)
          └─────┘└──┘
          30 MB  20 MB blocks

t=4: Free all
     [░░░░░░░░░░░░░░░░░░░░░░] 1000 MB free?

     NO! Actually: [░░░░░░░░░░■░░░░░░░░░░░]
                             ↑
                    Some cached data or misaligned allocation
```

### After 50 Batches

```
[░■░░■░░░■░░░░■░░░░■░░■░░░░]
 ↑   ↑    ↑     ↑     ↑   ↑
Small allocated chunks (can't be freed):
- Model weights
- Cached intermediate results
- Misaligned allocations

Total free: 850 MB
Largest contiguous: 2.4 MB ← THIS is the reported "available memory"!
```

### Why BFCArena Can't Defragment

**GPU Memory Constraints**:
```
[A][free][B][free][C]
    ↓
Want: [A][B][C][free free]

Problem: Can't move B and C while:
- GPU kernels are using them
- Pointers reference their current addresses
- Other operations are in flight
```

**Solution ONNX Runtime should have but doesn't**:
```python
arena.compact()  # Pause operations, move allocations, update pointers
```

---

## Recommended Implementation

### Phase 1: Immediate (Tier 1)

Implement per-operation CPU fallback:

**File**: `deepdoc/parser/pdf_parser.py`

```python
# Around line 240-260 where OCR is called

def _ocr_with_fallback(self, img_array, angle):
    """OCR with automatic CPU fallback on GPU OOM"""
    try:
        # Try GPU first
        ocr_results = self.ocr(img_array)
        return ocr_results, "gpu"
    except Exception as e:
        if "memory" in str(e).lower() or "BFCArena" in str(e):
            # GPU OOM - fallback to CPU
            logging.warning(f"GPU OOM for angle {angle}, falling back to CPU")

            # Lazy load CPU OCR if needed
            if not hasattr(self, 'cpu_ocr'):
                logging.info("Loading CPU OCR models...")
                self.cpu_ocr = self._load_cpu_ocr()

            # Retry with CPU
            ocr_results = self.cpu_ocr(img_array)
            return ocr_results, "cpu"
        raise
```

### Phase 2: Optimization (Tier 3)

Add arena reset between documents:

**File**: `services/parser/app/parser_service.py`

```python
def parse_document(self, doc_id):
    result = self.parser(doc_path)

    # Reset GPU arena if using GPU
    if self.device == "cuda":
        logging.info("Resetting GPU arena...")
        self._reset_parser()  # Reload models, fresh arena

    return result
```

### Phase 3: Smart Strategy (Tier 2)

Add document-based decision logic:

```python
def decide_device(pdf_path):
    page_count = get_page_count(pdf_path)

    if page_count < 30:
        return "cuda"  # GPU for short docs
    elif page_count > 100:
        return "cpu"   # CPU for long docs
    else:
        return "cuda-with-fallback"  # Try GPU, fallback if needed
```

---

## Configuration

### Environment Variables

```yaml
# docker-compose.yml
environment:
  # Primary device
  - DEVICE=${DEVICE:-cuda:0}

  # Fallback settings
  - ENABLE_CPU_FALLBACK=true
  - CPU_FALLBACK_THRESHOLD=3  # Switch to CPU after N OOMs

  # Arena management
  - RESET_ARENA_BETWEEN_DOCS=true

  # GPU memory (if using GPU)
  - OCR_GPU_MEM_LIMIT_MB=2048  # More generous for hybrid approach
  - OCR_ARENA_EXTEND_STRATEGY=kSameAsRequested
  - OCR_BATCH_SIZE=8
```

### Tuning

| Document Type | Primary Device | Fallback | Memory Limit |
|---------------|----------------|----------|--------------|
| Short (<20 pages) | GPU | None | 1536 MB |
| Medium (20-50) | GPU | CPU after 3 OOM | 2048 MB |
| Long (50-100) | GPU | CPU after 1 OOM | 2048 MB |
| Very Long (>100) | CPU | None | N/A |

---

## Expected Performance

### Short Documents (10-20 pages)

- **GPU**: 30 seconds ✅
- **No OOM**: Completes entirely on GPU
- **Fallback rate**: 0%

### Medium Documents (30-50 pages)

- **GPU**: 1-2 minutes for first 80% ✅
- **CPU**: 3-5 minutes for last 20% after OOM
- **Total**: 4-7 minutes (vs 15-20 minutes pure CPU)
- **Fallback rate**: ~20%

### Long Documents (100+ pages)

- **GPU**: 2-4 minutes for first 50-70% ✅
- **CPU**: 10-15 minutes for rest after OOM
- **Total**: 12-19 minutes (vs 30-50 minutes pure CPU)
- **Fallback rate**: ~40-50%

---

## Benefits Over Pure CPU

| Metric | Pure CPU | Hybrid |
|--------|----------|--------|
| **Short docs** | 5-10 min | 30 sec ✅ |
| **Medium docs** | 15-20 min | 4-7 min ✅ |
| **Long docs** | 30-50 min | 12-19 min ✅ |
| **Data integrity** | 100% ✅ | 100% ✅ |
| **Reliability** | Always works ✅ | Always works ✅ |

**Hybrid is 2-10x faster while maintaining 100% reliability!**

---

## Next Steps

1. **Implement Tier 1**: Per-operation CPU fallback
2. **Test with documents**: Verify no data loss, measure speedup
3. **Add Tier 3**: Arena reset between documents
4. **Optimize**: Tune thresholds based on real performance data

---

**Last Updated**: 2026-01-29 14:50 UTC
**Author**: Claude Sonnet 4.5
**Status**: Recommended strategy - ready for implementation
