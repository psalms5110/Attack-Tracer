# Development Log — 2026-11-25 Verified Scenario B Record Reuse

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Area | Backend / Detection · Shared Integration |
| Status | #103 CI passed; #104 Draft |
| Related PR / Head | [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) · `8d8fb7afdf6a5e5c07abae4ea35a3345f7eec406` |

## Objective and work

#103 수정 head 75bab02의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308) 모두 성공. [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) (`8d8fb7a`)에 기존 Event/Detection의 opt-in 검증 기반 재사용을 추가했다. 기존 데이터의 모든 저장 필드와 Detection membership이 일치할 때만 재사용하고 불일치 시 전체 rollback한다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. 실제 DB/실측 및 기능 병합은 미수행.

- Added internal repository helpers for full stored-row comparison, conservative canonical JSON equality and Detection membership verification under row locks.
- Preserved the insert-only API and added a separate opt-in persistence function; existing records remain unchanged and new rows share the 10-table transaction.
- Added one comprehensive disposable PostgreSQL regression for partial/full coexistence, mismatch rejection, late binding failure, readback, duplicate candidate rejection and original row preservation.

## Verification and limits

3 files (+281/-6). CI snapshot: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. [Detailed contract](../../data/scenario-b-verified-record-reuse.md). New tests are not declared passed until exact-head CI succeeds. Actual concurrency stress, existing DB migration validation and Lab results are not established by this test. No shared DB access or feature main merge.

## Next steps

Confirm #104 CI, validate additive migration on a disposable existing nine-table schema, review authorization and candidate lifecycle, consolidate feature PRs with team approval, and evaluate actual reviewed Scenario B evidence. Documentation only reflected on main.
