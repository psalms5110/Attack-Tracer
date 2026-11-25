# Stabilization Phase 01 — Scenario B workflow replay refinement

2026-11-26 KST / Detection & Correlation / #123 exact head `614ba60c0b9cdd89379849dd3222f89c1163b9c8`.
Baseline CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667766533), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667766703), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667766684) completed/success. main `3d7b2fe` is its ancestor (28 ahead, 0 behind). No Kali or Lab connection required.

## Code review findings and scope

Reviewed scenario_b_runner, replay, diagnostics, prediction, workflow, storage and persistence. The offline orchestration creates or replays a report, then public diagnostics and evaluation independently replay the same report again. Within one synchronous build_run_package invocation, with identical unmodified inputs, that duplication is unnecessary. Independent public entrypoints must still replay; storage and DB transaction/readback verification must not be relaxed.

Other review items for later measurement: repeated producer graph/storage regeneration; repeated schema loading; full-file JSONL materialization; repeated CLI input-reading logic; storage/replay equality contracts differ (Python object equality versus canonical JSON equality). These are review observations, not measured bottlenecks or confirmed exploitable defects. Do not change them without separate regression evidence and performance baseline.

## Narrow change

Split diagnosis and opportunity matching into internal post-verification helpers. The public APIs still call verify_reviewed_report and reject missing or altered receipts. The orchestration calls the helpers only after its own replay returns a verified receipt, preserving canonical report/receipt, diagnostic and evaluation contracts. No verification flag, public bypass option, global cache, storage/persistence change or rule/threshold change. Synchronous caller must not mutate inputs concurrently; existing Python dict/list inputs are not immutable. Internal helpers are not trust boundaries against arbitrary Python code execution.

| Workflow mode | Previous full analyze_reviewed_run calls | New expected calls |
| --- | ---: | ---: |
| Initial | 3 | 2 |
| Preserved baseline replay | 2 | 1 |
| Preserved baseline + labels | 3 | 1 |

Counts derived from source call graph. They count top-level complete report analyses only, not nested gate/graph computations, and are not elapsed-time or memory measurements. Initial retains independent regeneration; previous-package replay always recomputes current inputs against the preserved report and receipt. Internal diagnostic gate computation and evaluation prediction matching still run. Public standalone diagnosis/evaluation each retain one full replay.

## Regression and next steps

Three additional workflow tests execute real analysis through wrapped call counters, compare output to independently replayed standalone modules, and assert failed replay cannot reach post-verification helpers. Existing tests for partial candidates, reversed inputs, tampering, label mismatch, private output, PostgreSQL and browser E2E remain. New CI pending. No local execution or benchmark claimed.

Next phase: establish bounded synthetic benchmark with fixed dataset composition, warmups, repeats, environment, time distribution and optional peak memory; start small before scaling. Avoid treating synthetic timing as production throughput or actual detection accuracy. Further optimization only after baseline. Team approval, real Lab and main merge still pending.
