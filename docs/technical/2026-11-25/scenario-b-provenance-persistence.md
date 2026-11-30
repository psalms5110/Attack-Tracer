# Development Log — 2026-11-25 #102 CI 통과 및 Scenario B Provenance 영속화

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Backend / Detection · Shared Integration |
| Task | #102 CI 통과 및 Scenario B Provenance 영속화 |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) · [`75bab02`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/75bab025d60311b01381845739c2da9316da4fee) |
| Base | `feat/scenario-b-atomic-persistence-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

Reason provenance를 Incident 및 Attack Path의 저장·재조회 경로에서도 정확하게 보존한다.

### Objective and work

#102 수정 head 6f65f95의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580) 모두 성공. [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) (`75bab02`)에는 전체 Scenario B의 canonical/storage Reason binding을 10번째 테이블에 저장하는 기능을 추가했다. 새 CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. 기존 DB 마이그레이션 미적용·실제 Lab 미검증·기능 미병합.

- Added private incident-scoped binding table, FK and policy/digest/identity constraints, and a separate readback repository.
- Reused complete offline replay before database write. Extended the atomic transaction to 10 tables and added binding readback verification from independently reviewed original inputs.
- Added a one-time SQL migration proposal; did not apply it to existing DB.
- Extended schema and disposable PostgreSQL tests for late binding PK failure, 10-table rollback, successful storage, tampered-and-rehashed binding rejection and API non-disclosure.
- Found an erroneous literal digest regular expression insertion during diff inspection of initial head fb660fe. Corrected in 75bab02 from the verified #102 base, preserving existing Event Repository code. The new head needs fresh CI.

## 3. Work Performed

검토된 Reason provenance와 기존 관계 참조를 트랜잭션에 포함하고 저장 전 무결성 및 재조회 계약을 검증한다. 실패 시 부분 결과가 남지 않는지 회귀를 구성했다.

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Area | Backend / Detection · Shared Integration |
| Status | #102 CI passed; #103 Draft |
| Related PR / Head | [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) · `75bab025d60311b01381845739c2da9316da4fee` |

### 최종 CI 및 후속 작업

#103 수정 head 75bab02의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308) 모두 성공. [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) (`8d8fb7a`)에 기존 Event/Detection의 opt-in 검증 기반 재사용을 추가했다. 기존 데이터의 모든 저장 필드와 Detection membership이 일치할 때만 재사용하고 불일치 시 전체 rollback한다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. 실제 DB/실측 및 기능 병합은 미수행. [후속 기록](scenario-b-verified-record-reuse.md).

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45598889886](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886) | Passed |
| Frontend and Backend API Quality Checks | [Run 45598889304](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45598889308](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification & limits

6 changed files (+184/-14), exact diff checked. CI snapshot: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. No new production API, no actual Lab or shared DB writes, no original log archival, no authenticated review. [Detailed contract](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/data/scenario-b-provenance-persistence.md).

## 5. Deliverables

- [PR #103 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

provenance 참조는 실제 원본의 진위 및 수집 완전성을 독립 인증하지 않는다.

## 7. Next Steps & Dependencies

검토된 기존 Event/Detection 재사용 경계와 populated schema migration을 검증한다.

### Next steps

Check #103 exact-head CI. Validate the migration against a disposable existing-schema copy and agree on team authorization/retention. Implement opt-in reuse of exactly matching stored Events and Detections without overwriting or promoting existing Incidents. Actual Lab relation evidence and evaluation remain pending. Only documents are updated on main.

## 8. References

- [PR #103 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/75bab025d60311b01381845739c2da9316da4fee)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-provenance-persistence.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

