# Single synthetic RAW-to-browser regression

2026-11-26 KST / Shared Integration & Detection / exact #120 baseline `f43de55c47dd90b94082265b3466062157cb3331`.

#120 all three CI succeeded: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749448) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749378) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749444). Current main was its ancestor (ahead 25, behind 0). This follow-up changes tests, CI and documentation only; no production function, database schema or UI design changes.

## Test sequence

Existing browser regressions run first and retain their original seed paths. Append a new independent synthetic candidate using the same RAW-format fixture and fabricated review assertions as the already tested RAW workflow. Call actual Python CLI main entrypoints for prepare, analyze, plan, insert and verify. No CLI subprocess packaging test. Use original normalized Event snapshot and preserved workflow package. Verify 10-table delta, unchanged baseline count after offline plan/readback, and original fixture still accessible. Only a guarded disposable GitHub Actions PostgreSQL target is allowed. No shared DB, automatic retry, deletion or schema change. The browser job now installs jsonschema because RAW workflow loads repository schemas.

Pass the synthetic expected Incident, Timeline and graph to Chromium in a mode-0600 file in RUNNER_TEMP; no raw logs or private binding in that file. Select by exact new Incident ID (not count alone), compare stored API details and exact graph, UTC timeline and reference IDs, UI counts and observed/inferred tags, verify three inferred links share anchors, ensure private fields/free-text are not shown and requests are GET only. No HTTP mocking. Delete the temporary expectation after browser use; no artifact upload. Temporary RAW/review/package files are cleaned up by the fixture. Prior fixtures stay available.

## Expected contract (not execution results)

- RAW input: 9 records, 8 Common Events, 1 auditd record outside projection.
- DET-001/002/003/004: 1/2/1/1; 5 Detection rows in DB.
- Complete Incident: 7 member Events, 4 member Detections, 3 Reasons; optional Nginx pair not used. Nginx Event and its Detection are still stored as independent observations.
- New total DB rows for primary entities: 41 Events, 12 Detections, 4 Incidents after previous browser seeds; graph counts derived from verified producer output, not hard-coded from the earlier optional-pair fixture.
- No real Ground Truth or actual Lab performance. Synthetic assertions do not prove causality. Exact RC follow-up CI pending; no main merge, team DB writes or official progress percentage change.

## Verification

New CI steps run in existing browser-e2e job after ci-scenario-b.mjs. The previous isolated DB/API integration job and earlier browser regressions remain unchanged. A failure must be investigated before any new RC approval; no synthetic success is asserted until new CI succeeds.
