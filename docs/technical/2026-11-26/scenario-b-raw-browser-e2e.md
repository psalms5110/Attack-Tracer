# Development Log — 2026-11-26 동일 RAW→Workflow→DB/API→Chromium 연속 회귀

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Shared Integration / Detection |
| Task | 동일 RAW→Workflow→DB/API→Chromium 연속 회귀 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #121](https://github.com/psalms5110/2026-fall-semester-capstone/pull/121) · [`a243383`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/a2433831b9da57a692105d98b0e4be7f4739d656) |
| Base | `release/scenario-b-v05-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

동일한 합성 RAW 후보가 Workflow, 저장 및 브라우저까지 정확히 이어지는지 검증한다.

## 3. Work Performed

기존 브라우저 회귀 후 별도 RAW 후보를 추가하고 실제 prepare/analyze/plan/insert/verify entrypoint를 호출한다. 일회용 DB ten-table 차이 및 기존 fixture 보존, API·Timeline·Path·참조와 비공개 데이터 노출 경계를 확인한다.

2026-11-26 KST / Shared Integration & Detection / exact #120 baseline `f43de55c47dd90b94082265b3466062157cb3331`.

#120 all three CI succeeded: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749448) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749378) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45661749444). Current main was its ancestor (ahead 25, behind 0). This follow-up changes tests, CI and documentation only; no production function, database schema or UI design changes.

### Test sequence

Existing browser regressions run first and retain their original seed paths. Append a new independent synthetic candidate using the same RAW-format fixture and fabricated review assertions as the already tested RAW workflow. Call actual Python CLI main entrypoints for prepare, analyze, plan, insert and verify. No CLI subprocess packaging test. Use original normalized Event snapshot and preserved workflow package. Verify 10-table delta, unchanged baseline count after offline plan/readback, and original fixture still accessible. Only a guarded disposable GitHub Actions PostgreSQL target is allowed. No shared DB, automatic retry, deletion or schema change. The browser job now installs jsonschema because RAW workflow loads repository schemas.

Pass the synthetic expected Incident, Timeline and graph to Chromium in a mode-0600 file in RUNNER_TEMP; no raw logs or private binding in that file. Select by exact new Incident ID (not count alone), compare stored API details and exact graph, UTC timeline and reference IDs, UI counts and observed/inferred tags, verify three inferred links share anchors, ensure private fields/free-text are not shown and requests are GET only. No HTTP mocking. Delete the temporary expectation after browser use; no artifact upload. Temporary RAW/review/package files are cleaned up by the fixture. Prior fixtures stay available.

### Expected contract (not execution results)

- RAW input: 9 records, 8 Common Events, 1 auditd record outside projection.
- DET-001/002/003/004: 1/2/1/1; 5 Detection rows in DB.
- Complete Incident: 7 member Events, 4 member Detections, 3 Reasons; optional Nginx pair not used. Nginx Event and its Detection are still stored as independent observations.
- New total DB rows for primary entities: 41 Events, 12 Detections, 4 Incidents after previous browser seeds; graph counts derived from verified producer output, not hard-coded from the earlier optional-pair fixture.
- No real Ground Truth or actual Lab performance. Synthetic assertions do not prove causality. Exact RC follow-up CI pending; no main merge, team DB writes or official progress percentage change.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45666914073](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914073) | Passed |
| Frontend and Backend API Quality Checks | [Run 45666914065](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914065) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification

New CI steps run in existing browser-e2e job after ci-scenario-b.mjs. The previous isolated DB/API integration job and earlier browser regressions remain unchanged. A failure must be investigated before any new RC approval; no synthetic success is asserted until new CI succeeds.

## 5. Deliverables

- [PR #121 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/121/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 원본 로그나 공용 DB에서 실행한 결과는 아니다.

## 7. Next Steps & Dependencies

실제 Run 준비용 intake와 팀 인수 조건을 마련한다.

## 8. References

- [PR #121 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/121)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/a2433831b9da57a692105d98b0e4be7f4739d656)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-raw-browser-e2e.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

