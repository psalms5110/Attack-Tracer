# Development Log — 2026-11-25 #103 CI 통과 및 검증 기반 Event/Detection 재사용

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Backend / Detection · Shared Integration |
| Task | #103 CI 통과 및 검증 기반 Event/Detection 재사용 |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) · [`8d8fb7a`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/8d8fb7afdf6a5e5c07abae4ea35a3345f7eec406) |
| Base | `feat/scenario-b-provenance-persistence-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

검토된 기존 Event 및 Detection을 정확히 일치할 때만 재사용할 수 있도록 저장 계약을 확장한다.

### Objective and work

#103 수정 head 75bab02의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308) 모두 성공. [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) (`8d8fb7a`)에 기존 Event/Detection의 opt-in 검증 기반 재사용을 추가했다. 기존 데이터의 모든 저장 필드와 Detection membership이 일치할 때만 재사용하고 불일치 시 전체 rollback한다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. 실제 DB/실측 및 기능 병합은 미수행.

- Added internal repository helpers for full stored-row comparison, conservative canonical JSON equality and Detection membership verification under row locks.
- Preserved the insert-only API and added a separate opt-in persistence function; existing records remain unchanged and new rows share the 10-table transaction.
- Added one comprehensive disposable PostgreSQL regression for partial/full coexistence, mismatch rejection, late binding failure, readback, duplicate candidate rejection and original row preservation.

## 3. Work Performed

기존 저장과 검토된 reuse 경로를 구분하고 식별자·내용·membership 불일치와 충돌 조건을 검증한다. 기존 데이터 변경 없이 동일 후보를 연결하는 경계 및 rollback 회귀를 추가했다.

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Area | Backend / Detection · Shared Integration |
| Status | #103 CI passed; #104 Draft |
| Related PR / Head | [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) · `8d8fb7afdf6a5e5c07abae4ea35a3345f7eec406` |

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45600211715](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) | Passed |
| Frontend and Backend API Quality Checks | [Run 45600211702](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45600211760](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification and limits

3 files (+281/-6). CI snapshot: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. [Detailed contract](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/data/scenario-b-verified-record-reuse.md). New tests are not declared passed until exact-head CI succeeds. Actual concurrency stress, existing DB migration validation and Lab results are not established by this test. No shared DB access or feature main merge.

### 최종 CI 확인 및 후속 작업

#104 head 8d8fb7a의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) 모두 성공. [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) (`a5e13a1`)에서 기존 9개 테이블에 seed를 저장한 뒤 실제 001 SQL migration을 적용하는 CI fixture를 추가했다. 모든 기존 행 및 9개 API 응답의 전후 동일성, 신규 제약 조건·반복 적용 거부, 기존 저장/재사용 회귀를 검사한다. Chromium은 새 DB 생성 경로 유지. 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. 실제 팀 DB 적용 및 기능 병합은 미수행. [후속 개발 기록](scenario-b-migration-validation.md).

## 5. Deliverables

- [PR #104 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

식별자만 일치한다고 기존 레코드를 재사용하지 않으며 실제 공용 DB 검증은 별도다.

## 7. Next Steps & Dependencies

populated schema에서 migration 및 데이터 보존을 검증한다.

### Next steps

Confirm #104 CI, validate additive migration on a disposable existing nine-table schema, review authorization and candidate lifecycle, consolidate feature PRs with team approval, and evaluate actual reviewed Scenario B evidence. Documentation only reflected on main.

## 8. References

- [PR #104 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/8d8fb7afdf6a5e5c07abae4ea35a3345f7eec406)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-verified-record-reuse.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

