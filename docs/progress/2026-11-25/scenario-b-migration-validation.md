# Development Log — 2026-11-25 Existing Schema Migration Validation

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Area | Backend / Detection · Shared Integration |
| Status | #104 CI passed; #105 Draft |
| Related PR / Head | [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) · `a5e13a1b20be1a8708b8da4f477b5b04c0d58214` |

## Objective and work

#104 head 8d8fb7a의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) 모두 성공. [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) (`a5e13a1`)에서 기존 9개 테이블에 seed를 저장한 뒤 실제 001 SQL migration을 적용하는 CI fixture를 추가했다. 모든 기존 행 및 9개 API 응답의 전후 동일성, 신규 제약 조건·반복 적용 거부, 기존 저장/재사용 회귀를 검사한다. Chromium은 새 DB 생성 경로 유지. 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. 실제 팀 DB 적용 및 기능 병합은 미수행.

- Changed the existing disposable PostgreSQL API fixture to create the nine legacy tables, seed every table, snapshot all stored columns and API responses, then execute the exact SQL migration.
- Added a test for schema constraints, absence of backfill, duplicate migration rejection, and unchanged legacy rows and API responses.
- Preserved existing downstream persistence/rollback/reuse tests and the separate fresh-schema Chromium job. Strengthened disposable connection guards.

## Verification & limits

1 changed test file (+146/-2). Exact head CI snapshot: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. [Detailed contract](../../data/scenario-b-migration-validation.md). No shared database writes or actual migration deployment, no feature main merge. Existing schema is reproduced from the model, not the actual team's DB.

## Next steps

Confirm #105 exact-head CI and address any regression. Consolidate the latest feature candidate for team review rather than expanding functionality without a demonstrated need. Prepare authorized actual-run evidence, deployment checks, and quantitative evaluation. Documentation only updated on main.
