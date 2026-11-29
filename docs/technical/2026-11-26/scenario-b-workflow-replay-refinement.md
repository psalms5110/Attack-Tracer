# Development Log — 2026-11-26 안정화 Phase 01: 동일 호출의 중복 replay 제거

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 안정화 Phase 01: 동일 호출의 중복 replay 제거 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #124](https://github.com/psalms5110/2026-fall-semester-capstone/pull/124) · [`0507734`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/05077348e52b5514c8cfb8f11f3d00a9767c7bc9) |
| Base | `release/scenario-b-v05-lab-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

동일 동기 호출 안에서 불필요하게 반복되는 분석 replay를 줄인다.

## 3. Work Performed

공개 replay 검증 entrypoint와 내부 동일 호출 consumer를 구분한다. canonical report/receipt 검증을 유지하며 중복 분석 호출을 줄이고 실제 wrapped call count 및 결과 동등성 회귀를 추가했다.

2026-11-26 KST / Detection & Correlation / #123 exact head `614ba60c0b9cdd89379849dd3222f89c1163b9c8`.
Baseline CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667766533), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667766703), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667766684) completed/success. main `3d7b2fe` is its ancestor (28 ahead, 0 behind). No Kali or Lab connection required.

### Code review findings and scope

Reviewed scenario_b_runner, replay, diagnostics, prediction, workflow, storage and persistence. The offline orchestration creates or replays a report, then public diagnostics and evaluation independently replay the same report again. Within one synchronous build_run_package invocation, with identical unmodified inputs, that duplication is unnecessary. Independent public entrypoints must still replay; storage and DB transaction/readback verification must not be relaxed.

Other review items for later measurement: repeated producer graph/storage regeneration; repeated schema loading; full-file JSONL materialization; repeated CLI input-reading logic; storage/replay equality contracts differ (Python object equality versus canonical JSON equality). These are review observations, not measured bottlenecks or confirmed exploitable defects. Do not change them without separate regression evidence and performance baseline.

### Narrow change

Split diagnosis and opportunity matching into internal post-verification helpers. The public APIs still call verify_reviewed_report and reject missing or altered receipts. The orchestration calls the helpers only after its own replay returns a verified receipt, preserving canonical report/receipt, diagnostic and evaluation contracts. No verification flag, public bypass option, global cache, storage/persistence change or rule/threshold change. Synchronous caller must not mutate inputs concurrently; existing Python dict/list inputs are not immutable. Internal helpers are not trust boundaries against arbitrary Python code execution.

| Workflow mode | Previous full analyze_reviewed_run calls | New expected calls |
| --- | ---: | ---: |
| Initial | 3 | 2 |
| Preserved baseline replay | 2 | 1 |
| Preserved baseline + labels | 3 | 1 |

Counts derived from source call graph. They count top-level complete report analyses only, not nested gate/graph computations, and are not elapsed-time or memory measurements. Initial retains independent regeneration; previous-package replay always recomputes current inputs against the preserved report and receipt. Internal diagnostic gate computation and evaluation prediction matching still run. Public standalone diagnosis/evaluation each retain one full replay.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45676189711](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45676189711) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45676189655](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45676189655) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #124 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/124/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

전역 캐시나 공개 replay 우회가 아니며 규칙과 DB 계약을 변경하지 않는다.

## 7. Next Steps & Dependencies

합성 성능 기준에서 개선 비용을 확인한다.

### Regression and next steps

Three additional workflow tests execute real analysis through wrapped call counters, compare output to independently replayed standalone modules, and assert failed replay cannot reach post-verification helpers. Existing tests for partial candidates, reversed inputs, tampering, label mismatch, private output, PostgreSQL and browser E2E remain. New CI pending. No local execution or benchmark claimed.

Next phase: establish bounded synthetic benchmark with fixed dataset composition, warmups, repeats, environment, time distribution and optional peak memory; start small before scaling. Avoid treating synthetic timing as production throughput or actual detection accuracy. Further optimization only after baseline. Team approval, real Lab and main merge still pending.

## 8. References

- [PR #124 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/124)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/05077348e52b5514c8cfb8f11f3d00a9767c7bc9)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-workflow-replay-refinement.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

