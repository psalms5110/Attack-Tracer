# Development Log — 2026-11-25 Scenario B Provenance Persistence

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Area | Backend / Detection · Shared Integration |
| Status | #102 CI passed; #103 Draft |
| Related PR / Head | [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) · `75bab025d60311b01381845739c2da9316da4fee` |

## Objective and work

#102 수정 head 6f65f95의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580) 모두 성공. [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) (`75bab02`)에는 전체 Scenario B의 canonical/storage Reason binding을 10번째 테이블에 저장하는 기능을 추가했다. 새 CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. 기존 DB 마이그레이션 미적용·실제 Lab 미검증·기능 미병합.

- Added private incident-scoped binding table, FK and policy/digest/identity constraints, and a separate readback repository.
- Reused complete offline replay before database write. Extended the atomic transaction to 10 tables and added binding readback verification from independently reviewed original inputs.
- Added a one-time SQL migration proposal; did not apply it to existing DB.
- Extended schema and disposable PostgreSQL tests for late binding PK failure, 10-table rollback, successful storage, tampered-and-rehashed binding rejection and API non-disclosure.
- Found an erroneous literal digest regular expression insertion during diff inspection of initial head fb660fe. Corrected in 75bab02 from the verified #102 base, preserving existing Event Repository code. The new head needs fresh CI.

## Verification & limits

6 changed files (+184/-14), exact diff checked. CI snapshot: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. No new production API, no actual Lab or shared DB writes, no original log archival, no authenticated review. [Detailed contract](../../data/scenario-b-provenance-persistence.md).

## Next steps

Check #103 exact-head CI. Validate the migration against a disposable existing-schema copy and agree on team authorization/retention. Implement opt-in reuse of exactly matching stored Events and Detections without overwriting or promoting existing Incidents. Actual Lab relation evidence and evaluation remain pending. Only documents are updated on main.
