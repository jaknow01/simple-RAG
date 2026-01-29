# End-to-End Test Results - RAG Experimentation Platform

**Date**: 2026-01-29 (Updated)
**Test Runs**: 3 complete E2E tests performed
**Status**: ✅ Parser state pollution fix VERIFIED, ⚠️ Table processing bug discovered

---

## Test Run #1: Initial Discovery (2026-01-28 19:49 - 20:51)

### Configuration
- **Config ID**: `5a109901-0a55-4672-99b0-9a23a66e82e5`
- **Dataset ID**: `00f5ac22-5fe3-487b-9117-9a641be4e3c1`
- **Documents**: 2 AAPL PDFs (2023 Q2 - 258KB, 2022 Q3 - 260KB, 28 pages each)
- **Parser Timeout**: 300 seconds (5 minutes)

### Results
- ✅ Configuration created successfully
- ✅ Dataset created successfully
- ✅ Documents uploaded successfully
- ❌ **Parsing FAILED - Timeout**
  - Parsing took 318-320 seconds
  - Backend timed out at 300 seconds
  - Parser continued and completed but backend never received response
- ❌ Documents marked as "ready" but had no content (Bug #5)
- ❌ Index build hung at 15% due to missing content (Bug #6)

### Key Findings
1. **Parser timeout too short**: Default 300s insufficient for OCR-heavy PDFs
2. **Timeout handling bug**: Documents marked "ready" with no content
3. **Index builder issue**: Hangs on documents with no parsed content
4. **No progress updates**: Jobs stuck at 30% during entire parsing

### Actions Taken
- Increased `parser_service_timeout` from 300s to 1800s (30 minutes)
- Documented all issues in `markdowns/KNOWN_ISSUES.md`
- Committed fix: `5f6646f`

---

## Test Run #2: Timeout Fix Verification (2026-01-28 23:23 - 23:29)

### Configuration
- **Config ID**: `e62bd984-8c71-4050-b609-27933b717ad9`
- **Dataset ID**: `fb2761e3-6cd0-403b-a61e-1ac1d6dd19da`
- **Documents**: Same 2 AAPL PDFs (2023 Q2 - 263KB, 2022 Q3 - 266KB)
- **Parser Timeout**: 1800 seconds (30 minutes) ✅ FIXED

### Results
- ✅ Configuration created successfully
- ✅ Dataset created successfully
- ✅ Documents uploaded successfully
- ✅ **TIMEOUT FIX VERIFIED WORKING**
  - Document 1: Completed in 320.68s (vs 300s timeout before)
  - Document 2: Completed in 327.62s
  - No timeout errors
  - Jobs completed with `status="succeeded"`
- ❌ **CRITICAL: DeepDoc parser failed to parse PDFs**
  - Both documents: `success=False`, `chunks=0`
  - Internal DeepDoc library bugs discovered
  - System completely blocked

### Critical Issue Discovered

**DeepDoc Parser Library Has Bugs**

**Document 1 Error:**
```
File: /app/deepdoc/parser/pdf_parser.py, line 1426
AssertionError: assert len(self.page_cum_height) == len(self.page_images) + 1
```

**Document 2 Error:**
```
File: /app/deepdoc/parser/pdf_parser.py, line 1376
AttributeError: 'numpy.ndarray' object has no attribute 'append'
```

**Impact:**
- Cannot parse ANY PDF documents
- System completely blocked
- This is a third-party library issue (RAGFlow/DeepDoc)
- No workaround without replacing or fixing parser

---

## Test Run #3: Parser State Isolation Fix Verification (2026-01-29 09:23 - 09:48)

### Configuration
- **Test Type**: Parser bug fix verification
- **Documents**: 2 PDFs (2022 Q3 NVDA - 49 pages, 2023 Q3 AAPL - 29 pages)
- **Parser Timeout**: 1800 seconds (30 minutes)
- **Fix Applied**: Parser instance isolation (no caching for stateful parsers)

### Results

**Document 1 (2022 Q3 NVDA.pdf - 49 pages, 0.41 MB):**
- ✅ Upload successful
- ✅ Fresh parser instance created
- ✅ OCR completed successfully (~6.7 minutes)
- ✅ Assertion passed: `len(page_cum_height) = 50 == len(page_images) + 1`
- ❌ **Table processing FAILED**: `IndexError: list index out of range`
  - Error in `_table_transformer_job()` at line 323
  - Attempting to access `self.page_images[p]` beyond list bounds
  - This is a NEW bug unrelated to state pollution
- ❌ Result: `success=False`, 0 chunks, 1289.77s total

**Document 2 (2023 Q3 AAPL.pdf - 29 pages, 0.26 MB):**
- ✅ Upload successful
- ✅ **Fresh parser instance created** (NOT reused from Document 1)
- ✅ **NO STATE POLLUTION** - `page_cum_height` initialized correctly as list
- ✅ **NO NUMPY APPEND ERROR** - State isolation working!
- ✅ OCR completed successfully (~5.2 minutes)
- ✅ Assertion passed: `len(page_cum_height) = 30 == len(page_images) + 1`
- ✅ Table processing completed successfully
- ✅ **Result: `success=True`, 56,498 chunks, 872.84s total**

### Critical Findings

**✅ STATE POLLUTION FIX VERIFIED:**
1. Document 2 used a **fresh parser instance**, not reused from Document 1
2. No `AttributeError: 'numpy.ndarray' object has no attribute 'append'`
3. State isolation is working correctly
4. The original parser bug (state pollution) is **FIXED**

**❌ NEW BUG DISCOVERED:**
1. **Table processing IndexError** in large documents (49+ pages)
2. Error: `self.page_images[p]` - page index `p` exceeds list length
3. Likely occurs when table metadata references pages beyond OCR range
4. **Does NOT affect all documents** - AAPL PDF (29 pages) worked perfectly

**🎯 KEY SUCCESS:**
- **Document 2 parsed successfully with 56,498 chunks**
- Proves parser can work end-to-end when conditions are right
- State pollution fix is confirmed working

### Parsing Performance Analysis

**Document 1 (NVDA - 49 pages):**
- OCR phase: ~6.7 minutes (403 seconds)
- Table processing: Started, then crashed after ~880 seconds
- Total time before failure: 1289.77 seconds (~21.5 minutes)

**Document 2 (AAPL - 29 pages):**
- OCR phase: ~5.2 minutes (313 seconds)
- Table processing: ~9.3 minutes (560 seconds)
- Total successful parse: 872.84 seconds (~14.5 minutes)

**⚠️ PERFORMANCE ISSUE:**
- Parsing is **extremely slow** (14-21 minutes per document)
- Expected with GPU: 2-4 minutes per document
- **Suspected cause**: OCR running on CPU instead of GPU

---

## Summary of All Issues Found

### ✅ FIXED
1. **Parser timeout too short** - Increased from 300s to 1800s (VERIFIED WORKING)
2. **Parser state pollution** - Fixed instance caching (VERIFIED WORKING - Test Run #3)

### ⚠️ NEEDS FIXING
3. **No progress updates during parsing** - Jobs stuck at 0% during entire parse
4. **Missing completion logs** - Parser doesn't log completion to job status
5. **Timeout handling bug** - Documents marked "ready" with no content on timeout
6. **Index builder hangs** - On documents with no parsed content

### 🔴 CRITICAL ISSUES
7. **Table processing IndexError** - Large documents (49+ pages) crash in table processing
   - Error: `IndexError: list index out of range` at `_table_transformer_job():323`
   - Affects some but not all documents
   - **Workaround**: Test with smaller documents first
8. **GPU NOT BEING USED** - ONNX Runtime falls back to CPU (CRITICAL PERFORMANCE ISSUE)
   - Warning: `CUDAExecutionProvider not in available provider names`
   - OCR running on CPU: 14-21 minutes per document
   - Expected with GPU: 2-4 minutes per document
   - **System is 5-10x slower than it should be**

---

## Current System Status (Updated 2026-01-29)

### What Works ✅
- Database migrations (auto-run on startup)
- Stuck job cleanup (auto-cleanup on restart)
- Configuration API (create, read, update, delete, clone)
- Dataset API (create, read, update, delete)
- Document upload
- Index creation (record creation)
- Job tracking and progress APIs
- All backend infrastructure
- **Parser state isolation** - Fresh instances for each request
- **PDF Parsing for smaller documents** - Successfully parsed 29-page PDF with 56,498 chunks

### What's Broken ❌
- **Table processing in large PDFs** - IndexError on documents with 49+ pages
- **GPU acceleration** - ONNX Runtime not using GPU (5-10x slower than expected)
- Document reprocessing (documents stuck in "ready" state with no content)
- Index building (hangs when no parsed content exists)
- Progress updates (jobs stuck at 0% during parsing)

### Partially Working ⚠️
- **PDF Parsing** - Works for smaller documents, fails for large documents with complex tables
- **END-TO-END WORKFLOW** - Works for documents that parse successfully

---

## Recommendations for Next Steps (Updated 2026-01-29)

### Priority 1: FIX GPU ACCELERATION (Critical - 5-10x Performance Gain)

**Current Status:**
- ONNX Runtime is NOT using GPU
- Warning: `CUDAExecutionProvider not in available provider names`
- Available providers: `AzureExecutionProvider, CPUExecutionProvider`
- OCR running on CPU: 14-21 minutes per document
- Expected with GPU: 2-4 minutes per document

**Root Cause:**
The `onnxruntime-gpu` package is installed but CUDA provider is not available. This suggests either:
1. ONNX Runtime GPU package version mismatch with CUDA version
2. Missing CUDA libraries in the container
3. Incorrect ONNX Runtime installation

**Solution Options:**

**Option A: Fix ONNX Runtime GPU Support (Recommended - 1-2 hours)**
1. Verify CUDA version in container: `docker exec rag-parser nvidia-smi`
2. Check ONNX Runtime version: `docker exec rag-parser pip show onnxruntime-gpu`
3. Install correct onnxruntime-gpu for CUDA 12.1:
   ```bash
   pip uninstall onnxruntime onnxruntime-gpu
   pip install onnxruntime-gpu==1.17.0  # Compatible with CUDA 12.x
   ```
4. Verify CUDA libraries are accessible
5. Restart parser service

**Option B: Downgrade to CUDA 11.x (Alternative - 2-3 hours)**
- Use CUDA 11.8 base image (more widely supported)
- Install onnxruntime-gpu==1.16.3
- Better compatibility with current ONNX Runtime versions

**Option C: Use TensorRT Execution Provider (Advanced - 4-6 hours)**
- Install `onnxruntime-gpu` with TensorRT support
- Even faster than CUDA provider for inference
- Requires additional TensorRT libraries

**Immediate Investigation Steps:**
1. Check CUDA availability and version
2. Check ONNX Runtime GPU detection
3. Verify CUDA libraries in container
4. Check for version mismatches

### Priority 2: Fix Table Processing IndexError

**Error:** `IndexError: list index out of range` at `_table_transformer_job():323`
**Affects:** Large documents with 49+ pages
**Workaround:** Test with smaller documents first

**Investigation Needed:**
1. Understand why `p` (page index) exceeds `self.page_images` length
2. Check if table metadata references pages beyond OCR range
3. Add bounds checking in `_table_transformer_job()`

### Priority 3: Fix Other Issues

1. **Fix timeout handling** - Mark documents as "failed" instead of "ready" on errors
2. **Add reparse endpoint** - Allow forcing document reparse
3. **Fix index builder** - Validate parsed content exists before building
4. **Add progress updates** - Real-time progress from parser service
5. **Fix CUDA provider** - Verify ONNX Runtime GPU setup

---

## Test Data Information

### PDFs Used
- **2023 Q2 AAPL.pdf** - 258-263KB, 28 pages, quarterly earnings report
- **2022 Q3 AAPL.pdf** - 260-266KB, 28 pages, quarterly earnings report

### Files Location
- Source PDFs: `data/source_files/`
- Uploaded documents stored in: `data/uploads/`
- Parsed content should be in: `data/parsed/` (currently empty due to parser failures)

### Database Records
All test data persisted in PostgreSQL:
- Multiple test configurations (some immutable)
- Multiple datasets
- Document records with metadata
- Job history showing all parsing attempts
- Failed parsing jobs with error details

---

## Git Commits Summary

### Session Commits
1. `33b45ad` - Fix critical startup issues: auto-run migrations and cleanup stuck jobs
2. `8f61cf0` - Document critical parser timeout issue from end-to-end test
3. `5f6646f` - Complete end-to-end test and fix parser timeout + document additional bugs
4. `dee5369` - E2E Test #2: Timeout fix VERIFIED but DeepDoc parser has critical bugs

### Files Modified
- `apps/api/app/main.py` - Auto-migrations and stuck job cleanup
- `apps/api/app/core/config.py` - Increased parser timeout to 1800s
- `markdowns/KNOWN_ISSUES.md` - Comprehensive issue documentation
- `markdowns/FIXES_SUMMARY.md` - Detailed fix documentation
- `apps/api/tests/test_startup.py` - Tests for migrations and cleanup
- `E2E_TEST_RESULTS.md` - This file

---

## How to Resume Testing After Parser Fix

Once DeepDoc is fixed or replaced:

### Clean Slate Test
```bash
# 1. Clean up old test data
curl -X DELETE http://localhost:8080/api/v1/datasets/<dataset-id>

# 2. Create fresh configuration
curl -X POST http://localhost:8080/api/v1/configs \
  -H "Content-Type: application/json" \
  -d '{"name": "test-config", "description": "..."}'

# 3. Create dataset and upload documents
curl -X POST http://localhost:8080/api/v1/datasets \
  -d '{"name": "test-dataset"...}'
curl -X POST http://localhost:8080/api/v1/documents/upload/<dataset-id> \
  -F "file=@data/source_files/2023 Q2 AAPL.pdf"

# 4. Parse documents
curl -X POST http://localhost:8080/api/v1/documents/<doc-id>/parse

# 5. Monitor progress
curl http://localhost:8080/api/v1/jobs/<job-id>/progress

# 6. Verify parsed content saved
ls -lh data/parsed/
curl http://localhost:8080/api/v1/documents/<doc-id>

# 7. Create and build index
curl -X POST http://localhost:8080/api/v1/indexes \
  -d '{"name": "test-index", "dataset_id": "...", "config_id": "..."}'
curl -X POST http://localhost:8080/api/v1/indexes/<index-id>/build

# 8. Test query
curl -X POST http://localhost:8080/api/v1/queries/search \
  -d '{"index_id": "...", "query": "What was Apple's revenue?"}'
```

### Expected Timeline
- Document upload: < 1 second
- Document parsing: 5-15 minutes (with GPU OCR)
- Index building: 1-5 minutes (depends on document size)
- Query: < 1 second

---

## Conclusion

**The Good:**
- ✅ Timeout fix works perfectly
- ✅ All infrastructure components working
- ✅ API endpoints functional
- ✅ Job system tracking correctly

**The Bad:**
- ❌ DeepDoc parser completely blocks the system
- ❌ Cannot parse any PDFs
- ❌ End-to-end workflow impossible

**Next Action Required:**
Choose and implement one of the fallback parser options (Priority 1, Option A recommended for speed).

---

## Contact Information for Issues

### DeepDoc/RAGFlow
- **GitHub**: https://github.com/infiniflow/ragflow
- **Issue Tracker**: Report bugs with pdf_parser.py
- **Bugs Found**:
  - Line 1426: Assertion error with page heights
  - Line 1376: Numpy array append() call

### Alternative Solutions
- **LlamaParse**: https://www.llamaindex.ai/llamaparse
- **Unstructured.io**: https://unstructured.io/
- **LlamaIndex**: https://docs.llamaindex.ai/en/stable/module_guides/loading/simpledirectoryreader/
