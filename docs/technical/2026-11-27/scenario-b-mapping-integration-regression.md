# Development Log — 2026-11-27 안정화 Phase 07: mapping CLI PostgreSQL/browser security regression

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Backend / Frontend |
| Task | 안정화 Phase 07: mapping CLI PostgreSQL/browser security regression |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #145](https://github.com/psalms5110/2026-fall-semester-capstone/pull/145) · [`3717faf`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/3717fafb734552d5d958c8ccfc1436da81435646) |
| Base | `feat/scenario-b-mapping-workflow-cli-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

독립 mapping CLI의 결과를 일회용 PostgreSQL과 Chromium까지 재현 검증한다.

## 3. Work Performed

별도 합성 same-process SNAT fixture를 기존 회귀 뒤에 실행한다. 부분·변조·대상 오류 거부, 실제 늦은 PK 실패 전체 rollback, ten-table 차이, exact readback·중복 거부와 UI 비노출을 확인하는 테스트를 구성했다.

2026-11-27 KST. Parent #144 `5e40f6a` both [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45994229965) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45994229998) success. New CI pending at creation.

### Test architecture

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

### Acceptance and security regression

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

### CI follow-up — 2026-11-27

Exact #145 head `3717fafb734552d5d958c8ccfc1436da81435646`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600480), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600495), [PostgreSQL/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600391) completed/success. In the latter run, isolated DB/API job `140494090458` and browser job `140494411458` success; specifically `Append mapping CLI candidate and test real PostgreSQL rollback` and `Verify the same mapping-derived candidate in Chromium` both success. The bounded failure-log step was skipped. This verifies the synthetic acceptance checks above, not actual witness capture, full operational security or direct-child DB/browser integration. Earlier pending statements are historical. [Next field gates](scenario-b-witness-field-gates.md).

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Frontend and Backend API Quality Checks | [Run 45995600495](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600495) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45995600480](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600480) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45995600391](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600391) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #145 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/145/files) — 실제 구현·회귀·문서의 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 현장 mapping 또는 공용 DB 검증이 아니다.

## 7. Next Steps & Dependencies

direct-child 경로에서도 같은 통합 계약을 검증한다.

## 8. References

- [PR #145 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/145)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/3717fafb734552d5d958c8ccfc1436da81435646)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-mapping-integration-regression.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

