# Development Log — 2026-11-25 Scenario B Offline Runner

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Work Area | Detection / Correlation · Shared Integration |
| Status | #100 CI passed; #101 implementation Draft |
| Related PR | [PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100) · [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) |
| Head | `a427a4e161a8f43ab24ac5a91431155589e0da03` |

## Objective

Connect normalized JSONL reports to the existing four detectors, candidate reconstruction, Attack Path and proposed storage handoff without writing a database.

## Work Performed

- Confirmed all three #100 workflows passed. #99 remains ready for review and unmerged.
- Added scenario_b_runner.py: strict JSON input, exact reviewed membership, schema/UTC validation, deterministic detector creation time and full candidate replay. Missing relations withhold full candidate; no independent review assertion is invented.
- Added test_scenario_b_runner.py: seven synthetic tests. Uses existing graph validation rather than an absent Attack Path JSON Schema.
- Report publication stages a restricted file, refuses overwrite and emits only counts to stdout. No automatic persistence.

## Verification

2 code/test files, +306 lines. New CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293): success. This is a separate test result from #100. [Interface and limitations](../../correlation/scenario-b-offline-runner.md).

## Next Steps

Check #101 CI, integrate producer-side report into a reviewed storage operation with explicit failure recovery, and verify actual normalized Lab inputs and external relation evidence. No real experiment, actual DB write, team branch or existing feature main change. Documents only are updated on main.

## 후속 검증 및 저장 연결

#101 head a427a4e의 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393) 모두 성공. [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102) (`83585d9`)에 검토된 전체 후보의 Event·Detection·Incident·Reason·Attack Path 일괄 저장을 단일 트랜잭션으로 구현했다. 새 CI 조회: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888): in_progress; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191642): success. 기존 ID 충돌은 전체 rollback, 자동 재사용/덮어쓰기 없음. 기능 미병합 및 실제 Lab/DB 미실행.
