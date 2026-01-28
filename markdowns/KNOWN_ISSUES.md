# Issues that became apparent after manual testing of the system

## ✅ RESOLVED ISSUES (2026-01-28)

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

## OPEN ISSUES

It's possible that there will be more issues - the system should now work correctly for basic workflows. Please test the following:

1. Upload documents → Parse → Create Index → Query
2. Monitor progress via API endpoints
3. Verify parsed content is reused (check logs for "Loading pre-parsed content")
4. Run test suite: `pytest apps/api/tests/`

Report any new issues discovered during testing.