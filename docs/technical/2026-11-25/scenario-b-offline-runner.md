# Development Log — 2026-11-25 #100 CI 완료 및 Scenario B Offline Runner

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation · Shared Integration |
| Task | #100 CI 완료 및 Scenario B Offline Runner |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) · [`a427a4e`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/a427a4e161a8f43ab24ac5a91431155589e0da03) |
| Base | `feat/auditd-ingestion-cli-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

검토된 동일 Run을 바탕으로 실제 Detection·Correlation·Incident·Attack Path 엔진을 오프라인에서 재현할 수 있게 한다.

### Objective

Connect normalized JSONL reports to the existing four detectors, candidate reconstruction, Attack Path and proposed storage handoff without writing a database.

## 3. Work Performed

기존 분석 모듈을 입력·review·출력 계약과 연결하고, 합성 RAW가 아닌 준비된 normalized 입력 기준의 실행 및 오류 경계를 검증한다. 출력은 검토된 후보이며 저장은 별도다.

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Work Area | Detection / Correlation · Shared Integration |
| Status | #100 CI passed; #101 implementation Draft |
| Related PR | [PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100) · [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) |
| Head | `a427a4e161a8f43ab24ac5a91431155589e0da03` |

### Work Performed

- Confirmed all three #100 workflows passed. #99 remains ready for review and unmerged.
- Added scenario_b_runner.py: strict JSON input, exact reviewed membership, schema/UTC validation, deterministic detector creation time and full candidate replay. Missing relations withhold full candidate; no independent review assertion is invented.
- Added test_scenario_b_runner.py: seven synthetic tests. Uses existing graph validation rather than an absent Attack Path JSON Schema.
- Report publication stages a restricted file, refuses overwrite and emits only counts to stdout. No automatic persistence.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45594044293](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45594044393](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification

2 code/test files, +306 lines. New CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293): success. This is a separate test result from #100. [Interface and limitations](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/correlation/scenario-b-offline-runner.md).

### 후속 검증 및 저장 연결

#101 head a427a4e의 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393) 모두 성공. [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102) (`83585d9`)에 검토된 전체 후보의 Event·Detection·Incident·Reason·Attack Path 일괄 저장을 단일 트랜잭션으로 구현했다. 새 CI 조회: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888): in_progress; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191642): success. 기존 ID 충돌은 전체 rollback, 자동 재사용/덮어쓰기 없음. 기능 미병합 및 실제 Lab/DB 미실행.

## 5. Deliverables

- [PR #101 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

독립 review 및 실제 원본 수집을 대체하지 않으며 자동 저장·실제 공격 판정은 하지 않는다.

## 7. Next Steps & Dependencies

원자적인 PostgreSQL 저장·재조회 기능을 추가한다.

### Next Steps

Check #101 CI, integrate producer-side report into a reviewed storage operation with explicit failure recovery, and verify actual normalized Lab inputs and external relation evidence. No real experiment, actual DB write, team branch or existing feature main change. Documents only are updated on main.

## 8. References

- [PR #101 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/a427a4e161a8f43ab24ac5a91431155589e0da03)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-offline-runner.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

