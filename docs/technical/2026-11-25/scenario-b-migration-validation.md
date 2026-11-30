# Development Log — 2026-11-25 #104 CI 통과 및 기존 9테이블 SQL 마이그레이션 검증

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Backend / Detection · Shared Integration |
| Task | #104 CI 통과 및 기존 9테이블 SQL 마이그레이션 검증 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) · [`a5e13a1`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/a5e13a1b20be1a8708b8da4f477b5b04c0d58214) |
| Base | `feat/scenario-b-verified-record-reuse-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

기존 데이터가 존재하는 9개 테이블의 스키마에 provenance 저장 구조를 안전하게 추가할 수 있는지 검증한다.

### Objective and work

#104 head 8d8fb7a의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) 모두 성공. [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) (`a5e13a1`)에서 기존 9개 테이블에 seed를 저장한 뒤 실제 001 SQL migration을 적용하는 CI fixture를 추가했다. 모든 기존 행 및 9개 API 응답의 전후 동일성, 신규 제약 조건·반복 적용 거부, 기존 저장/재사용 회귀를 검사한다. Chromium은 새 DB 생성 경로 유지. 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. 실제 팀 DB 적용 및 기능 병합은 미수행.

- Changed the existing disposable PostgreSQL API fixture to create the nine legacy tables, seed every table, snapshot all stored columns and API responses, then execute the exact SQL migration.
- Added a test for schema constraints, absence of backfill, duplicate migration rejection, and unchanged legacy rows and API responses.
- Preserved existing downstream persistence/rollback/reuse tests and the separate fresh-schema Chromium job. Strengthened disposable connection guards.

## 3. Work Performed

일회용 PostgreSQL의 기존 populated schema에서 실제 migration과 기존 데이터 보존, 추가 참조 계약 및 재검증을 수행하는 회귀를 추가했다.

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Area | Backend / Detection · Shared Integration |
| Status | #104 CI passed; #105 Draft |
| Related PR / Head | [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) · `a5e13a1b20be1a8708b8da4f477b5b04c0d58214` |

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45601722006](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006) | Passed |
| Frontend and Backend API Quality Checks | [Run 45601721796](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification & limits

1 changed test file (+146/-2). Exact head CI snapshot: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. [Detailed contract](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/data/scenario-b-migration-validation.md). No shared database writes or actual migration deployment, no feature main merge. Existing schema is reproduced from the model, not the actual team's DB.

## 5. Deliverables

- [PR #105 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 공용 DB에 migration을 수행하지 않으며 운영 복구·승인은 별도다.

## 7. Next Steps & Dependencies

통합 후보를 구성하고 승인된 격리 DB에서 인수 검증한다.

### Next steps

Confirm #105 exact-head CI and address any regression. Consolidate the latest feature candidate for team review rather than expanding functionality without a demonstrated need. Prepare authorized actual-run evidence, deployment checks, and quantitative evaluation. Documentation only updated on main.

## 8. References

- [PR #105 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/a5e13a1b20be1a8708b8da4f477b5b04c0d58214)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-migration-validation.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

