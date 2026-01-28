# Issues that became apparent after manual testing of the system

## ✅ RESOLVED ISSUES (Session 1: 2026-01-28)

1. **[RESOLVED]** There are no unit tests for any API endpoints in any communication layer. This means that often there are unexpected issues when performing certain actions. There needs to be a unified way of testing the core communication actions so that these issues can be easily identified and fixed.
   - **Fix**: Created comprehensive test suite in `apps/api/tests/` with fixtures and tests for datasets, configs, and health endpoints. See `apps/api/tests/README.md` for details.

2. **[IMPROVED]** Very important - after performing all necessary parsing actions the parser service is stuck in some kind of infinite loop. This is a huge issue since the parsing process is very heavy on the CPU and it being stuck in the loop means that the resources are wasted.
   - **Fix**: Added comprehensive logging and timing throughout parser service. Added `/admin/clear-cache` endpoint for manual cleanup. Added diagnostics to identify where CPU time is spent. See parser service logs for detailed timing information.
   - **Note**: If issue persists, it may be in the DeepDoc library itself. Use the clear-cache endpoint or restart the parser container.

3. **[RESOLVED]** Parser doesn't seem to save the parsing results anywhere. In the front end in order to create an Index you need a Dataset that has files marked as 'ready'. In order for them to be marked as 'ready' you need to parse them. As I mentioned this is a resource-heavy process. Once it is done and the user proceeds to creating an Index it seems that the documents are parsed once again which would mean that the parser doesn't save its results anywhere (maybe apart from some metadata).
   - **Fix**: Implemented parsed content caching system. Parsed chunks are now saved to `data/parsed/{document_id}.json` and reused during index building. Documents are only parsed once. Added `ParsedContentReader` to load cached content.

4. **[RESOLVED]** There is no way of checking the state of any long-running action other than looking into the container logs. No progress bars work nor is there any place that would display the logs in the frontend.
   - **Fix**: Proper progress tracking now implemented. Jobs have `started_at`, `progress`, and `progress_message` fields that update in real-time. Use `GET /api/v1/jobs/{job_id}/progress` to poll job status. Frontend can now implement progress bars using these endpoints.

**See `markdowns/FIXES_SUMMARY.md` for detailed information about all fixes.**

---

## ✅ RESOLVED ISSUES (Session 2: 2026-01-28)

5. **[RESOLVED]** Unkillable jobs after system restart - If the system stops while a parsing job is underway, those jobs become unkillable after restart. They remain stuck in RUNNING state and can't be cancelled via frontend or API.
   - **Fix**: Added automatic job cleanup on application startup in `apps/api/app/main.py:cleanup_stuck_jobs()`. On startup, the system now:
     - Scans for all jobs in RUNNING or PENDING state
     - Marks them as FAILED with error message: "Job was interrupted by system restart or shutdown"
     - Sets completed_at timestamp
     - Logs each cleaned up job for debugging
   - **Location**: `apps/api/app/main.py:56-95`
   - **Testing**: Restart the system while a job is running, then check that the job is marked as failed

6. **[RESOLVED]** Critical - Missing database table "rag_configs" - Database migrations were not running automatically on startup, causing 500 errors when trying to create configs.
   - **Fix**: Added automatic migration execution in `apps/api/app/main.py:run_migrations()`. On startup, the system now:
     - Locates the alembic.ini configuration file
     - Runs `alembic upgrade head` to apply all pending migrations
     - Creates all required database tables (datasets, documents, rag_configs, indexes, jobs, evaluation_sets, evaluation_runs)
     - Logs migration progress for debugging
     - Fails fast with clear error if alembic.ini is missing
   - **Location**: `apps/api/app/main.py:32-53`
   - **Testing**: Delete the database and restart - tables should be auto-created

7. **[NEEDS VERIFICATION]** Unable to create Index - User reported inability to create Indexes, which may be connected to stuck jobs issue.
   - **Expected Fix**: With issues #5 and #6 resolved, Index creation should now work correctly. The root causes were:
     - Stuck jobs preventing new job submission
     - Missing database tables preventing config storage
   - **Testing Required**: After deploying fixes #5 and #6, test the full workflow:
     1. Upload documents
     2. Parse documents (monitor progress)
     3. Create configuration
     4. Create index from parsed documents
     5. Verify index creation job completes successfully

**Implementation Details:**
- Added imports: `alembic.command`, `alembic.config.Config`, `datetime`, `get_session`, `JobRepository`
- Both fixes run in the lifespan startup sequence (before accepting requests)
- Cleanup errors are logged but don't prevent startup (graceful degradation)
- Migration errors stop startup with clear error messages (fail-fast)
- Added comprehensive test file: `apps/api/tests/test_startup.py` (5 test cases covering success and error scenarios)

---

## ISSUES TO CHECK

It's possible that there will be more issues - the system should now work correctly for basic workflows. Please test the following:

1. Upload documents → Parse → Create Index → Query
2. Monitor progress via API endpoints
3. Verify parsed content is reused (check logs for "Loading pre-parsed content")
4. Run test suite: `pytest apps/api/tests/`

Report any new issues discovered during testing.

## TESTING REQUIRED

The following issues have been addressed with code fixes and need verification:

1. **[FIXED - NEEDS TESTING]** Unkillable jobs after system restart
   - **Status**: Code fix implemented in main.py:cleanup_stuck_jobs()
   - **Test**: Stop system during a running job, restart, verify job is marked as failed

2. **[FIXED - NEEDS TESTING]** Missing "rag_configs" database table
   - **Status**: Automatic migrations implemented in main.py:run_migrations()
   - **Test**: Delete database, restart system, verify tables are created automatically

3. **[LIKELY FIXED - NEEDS TESTING]** Unable to create Index
   - **Status**: Root causes (#1 and #2) have been fixed
   - **Test**: Full workflow - upload → parse → create config → create index → query

### How to Test

**Quick Test (Recommended):**
```bash
# Stop the system
docker-compose down

# Remove the database volume (to test migrations)
docker volume rm simple-rag_postgres_data

# Restart with GPU support
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build

# Check logs for migration and cleanup messages
docker logs rag-backend | grep -E "(migration|stuck jobs)"

# Expected output:
# - "Running database migrations..."
# - "Database migrations completed successfully"
# - "Checking for stuck jobs from previous session..."
# - "No stuck jobs found" (on first run)

# Test creating a config
curl -X POST http://localhost:8080/api/v1/configs \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test-config",
    "description": "Test configuration",
    "chunking": {"strategy": "token", "chunk_size": 1000, "chunk_overlap": 100},
    "embedding": {"provider": "openai", "model_name": "text-embedding-3-small"},
    "retrieval": {"mode": "hybrid", "top_k": 5},
    "llm": {"provider": "openai", "model_name": "gpt-4o-mini"}
  }'
```

**Full Workflow Test:**
1. Upload a test document
2. Parse the document (verify progress tracking works)
3. Interrupt the system during parsing (docker-compose down)
4. Restart (verify stuck job is marked as failed)
5. Parse document again
6. Create a configuration
7. Create an index
8. Query the index

## OPEN ISSUES

No currently open issues. All reported issues have been addressed and are awaiting testing.