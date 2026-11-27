# Phase 07-G2 — bounded PostgreSQL and API performance baseline

2026-11-28 KST. #155 exact head 46df0f1 Quality and PG/API/Chromium passed, including all three live RAW/mapping graph tests. Dedicated new CI service; no team DB, AWS, or production changes.

## Experiment boundary

Use PostgreSQL 16 Alpine, a new loopback CI-only database with empty public schema, environment guards, exact current_database/current_user, disposable credential, statement timeout and job timeout. Schema via existing metadata.create_all, not a migration timing test. No destructive reset. Synthetic same-process mapping fixture with unique namespace per candidate. Grow cumulative population 1, 8, 32 Incidents (8/64/256 Events and 4/32/128 Detections). All ten table deltas and earlier rows checked, independent readback after each commit. Fixture creation is outside measured calls. No real attacks or witness authentication.

```mermaid
flowchart TD
  A[Dedicated empty CI PostgreSQL] --> B[Synthetic reviewed mapping fixture]
  B --> C[Measure actual insert API including replay and commit]
  C --> D[Measure separate verify API including replay and readback]
  D --> E[Check all 10 table deltas / prior rows]
  E --> F[Warm repository reads]
  E --> G[Warm FastAPI TestClient reads]
  F --> H[20 measured calls per operation]
  G --> H
  H --> I[Exact repeat results / read-only full snapshot]
  I --> J[Aggregate timing and SQL counts]
```

## Operations

Five repository reads: Event page20, Event/Detection/Incident detail, stored Path. Thirteen API reads: Event page20/page100/offset100, Detection and Incident page20/page100, Event/Detection/Incident detail, Timeline, Attack Path, Evidence metadata. API uses actual FastAPI application and actual PostgreSQL repositories via in-process ASGI TestClient (no Uvicorn/TCP/browser latency). Count response bytes, status and no-store; check known membership/count/graph and exact repeated body. No full Evidence endpoint. Reads are serial, warm pool, one warmup and 20 samples per operation per population; no concurrent traffic. Offset100 can yield empty page at smaller populations. Repository conversion and ASGI serialization included; response JSON decoding/checks outside timing. Insert/verify include mapping replay, JSON/validation and transaction or readback, not pure SQL duration. Writes accumulate at different populations (1/7/24 samples), no write warmup, no write P95. Sample times include instrumentation.

$$
P_{95}=t_{(\lceil 0.95m\rceil)},\qquad m=20
$$

Nearest-rank P95 is descriptive (19th sorted sample), not a reliable service tail estimate or SLA. Retain raw aggregate samples/min/median/max. SQLAlchemy before_cursor_execute counts executions (executemany counts once), not SQL statements inside driver ping, transaction control, fetch or network round trips. Do not equate count with query wall time. No raw SQL, identifiers, credential, row values printed. Existing snapshot check excludes concurrent edits; database is dedicated and sequential.

## Source-level hypotheses (not measurements)

For returned page size p, Incident reason counts r_i and single Incident event count e:

$$
Q_{\rm events}=2,\quad Q_{\rm detections}=2+2p,\quad
Q_{\rm incidents}=2+\sum_{i=1}^{p}(4+r_i)
$$

$$
Q_{\rm timeline}=4+r+e,\quad Q_{\rm path}=5+r
$$

Derived from current repository and routes: count+page, per-ID detailed lookup, per-reason references. Expected application cursor counts only, subject to actual instrumentation confirmation. Investigate batch loading if measured; do not change contracts, ordering, missing reference handling or security policies in measurement PR.

New job PERF_DB_API pending. No latency threshold, production SLA, network/concurrent load, large-scale database, RSS, index tuning, or actual Lab measurement. Existing CI jobs unchanged. Backend owner review required before any production query optimization.

## Initial CI failure and guard correction — #156

Exact initial head `4a5c1d53db011e81775021a92516333dd23957e3`: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46022724716) success; [PG/API workflow](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46022724689) failure only in dedicated performance job 140586187858. Existing isolated DB/API and Chromium jobs succeeded. The performance traceback failed in response validation during warmup with `Private benchmark field in API response`; no PERF_DB_API result emitted. No latency or cursor counts are claimed.

Source-level diagnosis: the previous serialized-JSON substring check for `raw_ref` also matches the contract-approved `has_raw_reference` boolean in EvidenceMetadataView (and get_evidence_metadata). This is a reproducible false-positive predicate; original log does not identify operation/population, so not established that it was the sole failure. Fix benchmark only: exact recursive forbidden keys (including private binding/witness keys), continued checks of string values for field-name and synthetic witness markers, exact metadata key set and boolean types, four regression tests before benchmark, static operation/population diagnostics without payloads or IDs. No API schema or redaction policy relaxed; still a limited fixture regression, not a comprehensive disclosure audit. Re-run required. Batch loading is deferred until complete measured baseline and Backend review.
