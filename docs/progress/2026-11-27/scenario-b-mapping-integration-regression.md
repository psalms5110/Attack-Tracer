# Stabilization Phase 07 — Mapping CLI / PostgreSQL / API / Chromium regression

2026-11-27 KST. Parent #144 `5e40f6a` both [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45994229965) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45994229998) success. New CI pending at creation.

## Test architecture

```mermaid
flowchart TD
  A[Existing synthetic browser fixtures] --> B[New isolated synthetic mapping workspace]
  B --> C[CLI prepare preview independent fixture review analyze replay plan]
  C --> D[Partial and tampered input rejection]
  D --> E[Actual PostgreSQL late duplicate binding constraint failure]
  E --> F[Compare all ten table row snapshots]
  F --> G[Explicit new insert and independent readback]
  G --> H[FastAPI list detail timeline path]
  H --> I[Chromium exact same candidate and privacy checks]
```

Reuses CI-only fixture with test-only unique source IDs/run scope; rebind process/flow hashes before preparation and review, never modifies actual witness data. Existing same-process synthetic SNAT witness fixture only, not actual kernel NAT proof. Existing browser fixtures must be present (41 Events, 12 Detections, 4 Incidents before append). Guard requires GitHub Actions + disposable loopback DB settings. No persistent services or team DB. Use same existing browser assertions with explicit mapping mode, separate private expectation file, not a separate generated graph or mocked response.

## Acceptance and security regression

| Test | Required observation |
| --- | --- |
| Complete workflow | prepare/preview/analyze/replay/plan and explicit insert/readback |
| Partial independently replayable candidate | exit 5 analyze/replay, exit 2 plan/insert |
| Tamper approval/process/flow/wrapper/RAW | exit 2 before insert |
| No insert confirmation / wrong DB | exit 2 |
| Inject duplicate private binding after actual insert | actual PostgreSQL PK failure, CLI exit 4, full rollback |
| Controlled retry after rollback verified | commit and readback, exact ten-table deltas |
| Duplicate insert and verify | reject duplicate; no row change |
| Browser | same Incident, Timeline, graph, detected IDs, observed/inferred anchors, read-only requests |
| Privacy | public list/detail/timeline/path and rendered detail exclude selected private fields/markers |

For each table T, compare multisets of all rows, including private binding:
$$
S_T^{\mathrm{rejected}}=S_T^{\mathrm{before}},\quad
S_T^{\mathrm{before}}\subseteq S_T^{\mathrm{committed}}
$$
$$
|S_T^{\mathrm{committed}}|-|S_T^{\mathrm{before}}|=N_T^{\mathrm{expected}}
$$
Not merely count equality on rollback. Complete synthetic candidate expects 8 normalized Events, 4 Detections, 7 Incident Events, 4 Incident Detections, 3 Reasons. All ten table deltas checked. Forced duplicate insertion occurs within existing transaction via test-only patch; actual SQL constraint exercised. No automatic production retry; test retries only after exact prior state equality. Existing legacy path CI remains. Public privacy checks are selected-field regression, not complete security audit, RBAC or authentication verification.

No new production modules, schema or API change. New CI pending, actual same-Run witnesses and full real Scenario B pending; direct-child actual DB/browser case not included in this phase. No team database write, AWS setting or main merge.

## CI follow-up — 2026-11-27

Exact #145 head `3717fafb734552d5d958c8ccfc1436da81435646`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600480), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600495), [PostgreSQL/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600391) completed/success. In the latter run, isolated DB/API job `140494090458` and browser job `140494411458` success; specifically `Append mapping CLI candidate and test real PostgreSQL rollback` and `Verify the same mapping-derived candidate in Chromium` both success. The bounded failure-log step was skipped. This verifies the synthetic acceptance checks above, not actual witness capture, full operational security or direct-child DB/browser integration. Earlier pending statements are historical. [Next field gates](scenario-b-witness-field-gates.md).
