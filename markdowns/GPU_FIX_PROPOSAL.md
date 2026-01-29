# GPU Acceleration Fix - ONNX Runtime CUDA Support

**Date**: 2026-01-29
**Status**: ⚠️ CRITICAL ISSUE - System running 5-10x slower than expected
**Impact**: OCR takes 14-21 minutes per document instead of 2-4 minutes

---

## Executive Summary

The DeepDoc parser is **not using GPU acceleration** despite running in a CUDA-enabled container with an RTX 3060 GPU. ONNX Runtime is falling back to CPU, causing severe performance degradation.

**Current Performance:**
- Document 1 (49 pages): 21.5 minutes (before table processing crash)
- Document 2 (29 pages): 14.5 minutes (successful parse)

**Expected Performance with GPU:**
- Document 1: ~4-5 minutes
- Document 2: ~2-3 minutes

**Performance Loss:** **5-10x slower than GPU-accelerated parsing**

---

## Root Cause Analysis

### Investigation Results

**GPU Status:**
```bash
$ docker exec rag-parser nvidia-smi
GPU: NVIDIA GeForce RTX 3060 (6144MB)
CUDA Version: 13.1 (driver)
Container CUDA: 12.1.0
Status: GPU available but unused (0% utilization)
```

**ONNX Runtime Status:**
```python
>>> import onnxruntime as ort
>>> ort.__version__
'1.23.2'
>>> ort.get_available_providers()
['AzureExecutionProvider', 'CPUExecutionProvider']
```

**Problem: CUDAExecutionProvider is NOT available!**

**Warning in Logs:**
```
UserWarning: Specified provider 'CUDAExecutionProvider' not in available provider names.
Available providers: 'AzureExecutionProvider, CPUExecutionProvider'
```

### Installed Packages

```bash
$ docker exec rag-parser pip list | grep -E "onnx|cuda|torch"
onnxruntime              1.23.2  ← CPU version
onnxruntime-gpu          1.23.2  ← GPU version
torch                    2.10.0
cuda-bindings            12.9.4
nvidia-cuda-cupti-cu12   12.8.90
nvidia-cuda-nvrtc-cu12   12.8.93
nvidia-cuda-runtime-cu12 12.8.90
```

**CRITICAL ISSUE:** Both `onnxruntime` AND `onnxruntime-gpu` are installed!

### Root Cause

**File:** `services/parser/pyproject.toml`

```toml
dependencies = [
    # ... other deps ...
    "onnxruntime>=1.17.0",  # ← Line 29: CPU version in main deps
]

[project.optional-dependencies]
gpu = [
    "torch>=2.0.0",
    "onnxruntime-gpu>=1.17.0",  # ← Line 45: GPU version in extras
]
```

**The Problem:**
1. Line 29 installs `onnxruntime` (CPU version) as a main dependency
2. Line 45 installs `onnxruntime-gpu` when using `[gpu]` extra
3. Both packages get installed simultaneously
4. **When both are present, the CPU version takes precedence**
5. CUDA provider never gets registered

**Dockerfile confirms GPU installation:**
```dockerfile
# Line 41 of services/parser/Dockerfile.gpu
RUN pip3 install --no-cache-dir -e /app/services/parser[gpu]
```

This installs BOTH onnxruntime AND onnxruntime-gpu, causing the conflict.

---

## Solution Options

### Option 1: Fix Package Dependencies (RECOMMENDED - Fastest)

**Complexity:** Low
**Time:** 15-30 minutes
**Impact:** Fixes root cause permanently

**Changes Required:**

**File:** `services/parser/pyproject.toml`

```toml
dependencies = [
    # ... other deps (remove onnxruntime from here) ...
    # "onnxruntime>=1.17.0",  # ← REMOVE THIS LINE
    "huggingface-hub>=0.20.0",
    # ... rest of deps ...
]

[project.optional-dependencies]
cpu = [
    "onnxruntime>=1.17.0",  # ← ADD: CPU-only installation
]
gpu = [
    "torch>=2.0.0",
    "onnxruntime-gpu>=1.17.0",  # ← Keep GPU version
]
```

**File:** `services/parser/Dockerfile` (CPU version - if it exists)

```dockerfile
# Change line 41 from:
RUN pip3 install --no-cache-dir -e /app/services/parser
# To:
RUN pip3 install --no-cache-dir -e /app/services/parser[cpu]
```

**File:** `services/parser/Dockerfile.gpu` (already correct)

```dockerfile
# Line 41 already has [gpu] - no change needed
RUN pip3 install --no-cache-dir -e /app/services/parser[gpu]
```

**Testing:**
```bash
# Rebuild and restart parser
docker-compose build parser
docker-compose up -d parser

# Verify CUDA provider is available
docker exec rag-parser python -c "import onnxruntime as ort; print(ort.get_available_providers())"
# Expected: ['CUDAExecutionProvider', 'CPUExecutionProvider']

# Check that only onnxruntime-gpu is installed
docker exec rag-parser pip list | grep onnxruntime
# Expected: onnxruntime-gpu only
```

**Expected Results:**
- CUDAExecutionProvider available
- Only one onnxruntime package installed
- GPU utilization during parsing (check with nvidia-smi)
- 5-10x faster parsing (2-4 minutes instead of 14-21 minutes)

---

### Option 2: Manual Package Fix (Quick Workaround)

**Complexity:** Very Low
**Time:** 5 minutes
**Impact:** Temporary fix, not permanent

**Steps:**
```bash
# Uninstall both packages
docker exec rag-parser pip uninstall -y onnxruntime onnxruntime-gpu

# Install only GPU version
docker exec rag-parser pip install onnxruntime-gpu==1.17.0

# Restart parser
docker restart rag-parser

# Verify
docker exec rag-parser python -c "import onnxruntime as ort; print(ort.get_available_providers())"
```

**Pros:**
- Immediate fix
- Tests if GPU works before rebuilding

**Cons:**
- Temporary - lost on container restart/rebuild
- Not committed to source code
- Need to remember to apply after every rebuild

---

### Option 3: Alternative ONNX Runtime Version

**Complexity:** Medium
**Time:** 30-60 minutes
**Impact:** May improve compatibility

If Option 1 doesn't work, try different onnxruntime-gpu versions:

**Compatible Versions for CUDA 12.x:**
```toml
[project.optional-dependencies]
gpu = [
    "torch>=2.0.0",
    "onnxruntime-gpu==1.17.0",  # Try this version first
    # OR
    # "onnxruntime-gpu==1.16.3",  # More stable with CUDA 12.1
]
```

**Why:** ONNX Runtime 1.23.2 might have issues with CUDA 12.1. Version 1.17.0 is known to work well with CUDA 12.x.

---

### Option 4: Use TensorRT Execution Provider (Advanced)

**Complexity:** High
**Time:** 2-4 hours
**Impact:** Best performance (20-30% faster than CUDA)

**Requirements:**
```dockerfile
# In Dockerfile.gpu, add TensorRT installation
RUN apt-get update && apt-get install -y tensorrt
```

```toml
[project.optional-dependencies]
gpu = [
    "torch>=2.0.0",
    "onnxruntime-gpu>=1.17.0",
    "nvidia-tensorrt",
]
```

**Pros:**
- Even faster than CUDA provider
- Better memory efficiency

**Cons:**
- Complex setup
- More dependencies
- Overkill for current needs

---

## Recommended Implementation Plan

### Step 1: Apply Option 2 (Immediate Test)

Test the quick workaround to verify GPU acceleration works:

```bash
docker exec rag-parser pip uninstall -y onnxruntime onnxruntime-gpu
docker exec rag-parser pip install onnxruntime-gpu==1.17.0
docker restart rag-parser

# Verify
docker exec rag-parser python -c "import onnxruntime as ort; print('Providers:', ort.get_available_providers())"
```

**Expected Output:**
```python
Providers: ['CUDAExecutionProvider', 'CPUExecutionProvider']
```

### Step 2: Test Performance

Parse a small document to verify speed improvement:

```bash
# Upload and parse a small PDF (10-15 pages)
# Expected time: 30-60 seconds (was 3-5 minutes on CPU)
```

### Step 3: Apply Option 1 (Permanent Fix)

Once verified working, apply the permanent fix:

1. Update `services/parser/pyproject.toml`:
   - Remove `onnxruntime` from main dependencies
   - Add `cpu` extra with `onnxruntime`
   - Keep `gpu` extra with `onnxruntime-gpu`

2. Rebuild container:
   ```bash
   docker-compose build parser
   docker-compose up -d parser
   ```

3. Verify again:
   ```bash
   docker exec rag-parser pip list | grep onnxruntime
   # Should show ONLY: onnxruntime-gpu

   docker exec rag-parser python -c "import onnxruntime as ort; print(ort.get_available_providers())"
   # Should show: ['CUDAExecutionProvider', 'CPUExecutionProvider']
   ```

4. Commit changes:
   ```bash
   git add services/parser/pyproject.toml services/parser/Dockerfile*
   git commit -m "Fix GPU acceleration: remove onnxruntime conflict"
   ```

---

## Verification Checklist

After applying the fix, verify:

- [ ] Only `onnxruntime-gpu` is installed (not both)
- [ ] `CUDAExecutionProvider` appears in available providers
- [ ] GPU utilization shows activity during parsing (nvidia-smi)
- [ ] Parsing time reduced by 5-10x:
  - [ ] 29-page document: ~2-3 minutes (was 14.5 min)
  - [ ] 49-page document: ~4-5 minutes (was 21.5 min)
- [ ] Parser logs show "load_model uses GPU"
- [ ] No CUDA provider warnings in logs

---

## Expected Performance Gains

**Current (CPU):**
- OCR speed: ~50-70 seconds per page
- 29-page document: 872 seconds (14.5 minutes)
- 49-page document: 1290 seconds (21.5 minutes)

**Expected (GPU):**
- OCR speed: ~5-10 seconds per page
- 29-page document: ~150-200 seconds (2.5-3.5 minutes)
- 49-page document: ~250-350 seconds (4-6 minutes)

**Performance Improvement:** **5-8x faster**

---

## Additional Optimizations

Once GPU is working, consider:

1. **Increase PARALLEL_DEVICES**
   ```dockerfile
   ENV PARALLEL_DEVICES=2  # Use 2 streams for faster multi-page processing
   ```

2. **Adjust GPU Memory Limit**
   - Current: 2GB per model
   - RTX 3060 has 6GB total
   - Could increase to 3GB per model for better batching

3. **Enable TensorRT** (if needed for even better performance)

---

## Troubleshooting

### If CUDAExecutionProvider still not available after fix:

1. **Check CUDA libraries:**
   ```bash
   docker exec rag-parser ls -la /usr/local/cuda/lib64/libcudart.so*
   ```

2. **Check LD_LIBRARY_PATH:**
   ```bash
   docker exec rag-parser echo $LD_LIBRARY_PATH
   # Should include /usr/local/cuda/lib64
   ```

3. **Add CUDA to library path** (if missing):
   ```dockerfile
   ENV LD_LIBRARY_PATH=/usr/local/cuda/lib64:${LD_LIBRARY_PATH}
   ```

4. **Try different ONNX Runtime version:**
   ```bash
   docker exec rag-parser pip install --force-reinstall onnxruntime-gpu==1.16.3
   ```

### If GPU is detected but not utilized:

1. **Check DEVICE environment variable:**
   ```bash
   docker exec rag-parser echo $DEVICE
   # Should be: cuda:0
   ```

2. **Verify CUDA is visible:**
   ```bash
   docker exec rag-parser python -c "import torch; print(torch.cuda.is_available())"
   # Should print: True
   ```

---

## References

- **ONNX Runtime GPU Docs**: https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html
- **CUDA Compatibility**: https://docs.nvidia.com/deploy/cuda-compatibility/
- **RTX 3060 Specs**: 6GB VRAM, CUDA Compute 8.6

---

**Author**: Claude Sonnet 4.5
**Last Updated**: 2026-01-29 10:10 UTC
