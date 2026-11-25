# Development Log — 2026-11-25 Scenario B Atomic Persistence

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Area | Backend / Detection · Shared Integration |
| Status | #101 CI passed; #102 Draft |
| Related PR / Head | [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102) · `83585d9d9ac841167e324c8cf0aceb5c1ec4a100` |

## Objective and work

Connect verified offline results to PostgreSQL without leaving a partially saved new Run. #101's two CI workflows passed. Existing Repository inserts were refactored into connection-aware private methods without changing public method signatures. The new persistence operation regenerates the offline report, rejects incomplete or altered data, and commits all nine tables in one transaction. Insert-only policy; duplicates reject rather than silently overwrite. The separate canonical binding is not persisted.

## Verification

6 changed files (+342/-127). Added a disposable CI test that forces a real PK conflict after a graph INSERT, checks all tables and API rollback, tests successful insertion/readback and duplicate rejection. Explicit READ COMMITTED overrides an AUTOCOMMIT engine setting. New CI at documentation time: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888): in_progress; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191642): success. [Detailed contract](../../data/scenario-b-atomic-persistence.md).

## Limits and next steps

No actual Lab/shared DB write, no new production API or CLI, no schema migration. Existing partial records cannot yet be reused; provenance persistence and policy review remain. Check #102 exact head CI, then address durable provenance and reviewed existing-record reuse before full real-input validation. Existing feature PRs remain unmerged. Documentation only is reflected on main.

## CI 오류 발견 및 수정 이력

#102 최초 head `83585d9`의 Detection 단위 테스트 427개는 통과했으나 Repository 회귀에서 기존 잘못된 Incident 입력을 DB 연결 전에 거부하는 동작이 깨졌다 ([실패 기록](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888)). 최초 PG/API job은 성공했으며 새 원자적 저장·rollback 테스트를 포함했다 ([실행](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651)). 수정 head `6f65f95`에서는 입력 준비/검증과 connection-bound INSERT를 분리하여 공개 save의 사전 검증을 복구하고 2개 회귀 테스트를 추가했다. 변경 범위 8개 파일 (+382/-128). 수정 head CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580): pending; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600): in_progress. 기능 미병합.

실제 DB 원자성 검증과 별개로 공개 Repository 호환성을 유지하는 것이 필수 조건이다. 수정 후 CI가 완료되기 전 최종 성공으로 기록하지 않는다.

## 수정 후 CI 및 다음 구현

#102 수정 head 6f65f95의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580) 모두 성공. [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) (`75bab02`)에는 전체 Scenario B의 canonical/storage Reason binding을 10번째 테이블에 저장하는 기능을 추가했다. 새 CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. 기존 DB 마이그레이션 미적용·실제 Lab 미검증·기능 미병합. [후속 개발 기록](scenario-b-provenance-persistence.md).
