# Phase 07-G3 — Detection/Incident batch page loading

2026-11-28 KST. Backend owner review candidate, based on #156 corrected performance job success. Existing detail methods retained as comparison oracle; Timeline, Path, Evidence, Event pages, persistence, schema and public API contracts unchanged.

## Design

Fetch count and ordered parent page in the repository (timestamp DESC, ID ASC as before), then fetch child memberships by page IDs with separate IN queries. Preserve DB ordering of child IDs and reasons, UTC serialization, numeric confidence conversion and existing route sanitizer/response schema. No fallback, no skipped parent rows, no Cartesian product join. Empty page returns total and no child queries. Explicit limit 1–100 and nonnegative offset. Reason IDs may exceed a bounded page size; chunk at 1000 to bound SQL bind parameters. No change to detail queries. Existing READ COMMITTED semantics are not snapshot isolation; concurrent mutation consistency not established.

```mermaid
flowchart TD
  A[Count and ordered parent page] --> B{Page empty}
  B -->|Yes| C[Empty items with total]
  B -->|No| D[Batch Event memberships]
  B -->|No Incident| E[Batch Detection memberships]
  B -->|No Incident| F[Batch Reason rows]
  F --> G[Reason Event memberships in chunks of 1000]
  D --> H[Assemble sorted references by parent ID]
  E --> H
  G --> H
  H --> I[Existing sanitization and response contract]
```

For nonempty Detection page p: original 2+2p, batch 3. Incident page with R total reasons: original 2+4p+R, batch 5+ceil(R/1000); empty pages both 2. Counts refer to SQLAlchemy cursor execution events (not transaction control, driver ping, SQL wall time). At #156 fixture scale, expected 202→3 and 226→6; not measured yet on this head. Child result size remains unbounded by parent limit; memory/large-child latency are separate review topics.

## Verification

Retain old detail methods and a test-only reference page loader using #156 count/ID/per-detail SQL. Compare exact repository output and HTTP response bytes with unchanged sanitizer and response model on the same disposable PostgreSQL, at populations 1/8/32. Page limits 1/20/100, offset3 limit7 and offset=total empty page. Assert exact cursor counts, no-store, private response guard, full ten-table snapshot unchanged. Main page20/100: 20 measured paired samples, alternate order, warmup each, P95 descriptive only. Boundary probes one sample, no P95. Existing unit and Chromium integration retained. Fake repos updated to new list_page interface, with pagination and invalid limit/offset tests. New CI and paired results pending; no concurrency, network, large-scale, migration, production or independent Lab validation. No main/shared DB/AWS changes. Backend owner approval required.
