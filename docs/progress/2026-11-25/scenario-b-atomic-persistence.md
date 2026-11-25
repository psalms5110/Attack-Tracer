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
