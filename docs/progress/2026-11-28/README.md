# Development Log — 2026-11-28

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-28 (KST) |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | DB/API 성능·릴리스 준비 및 v0.6 입력 계약 안정화 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [#156](https://github.com/psalms5110/2026-fall-semester-capstone/pull/156) · [#157](https://github.com/psalms5110/2026-fall-semester-capstone/pull/157) · [#158](https://github.com/psalms5110/2026-fall-semester-capstone/pull/158) · [#159](https://github.com/psalms5110/2026-fall-semester-capstone/pull/159) · [#160](https://github.com/psalms5110/2026-fall-semester-capstone/pull/160) · [#161](https://github.com/psalms5110/2026-fall-semester-capstone/pull/161) · [#162](https://github.com/psalms5110/2026-fall-semester-capstone/pull/162) · [#163](https://github.com/psalms5110/2026-fall-semester-capstone/pull/163) · [#165](https://github.com/psalms5110/2026-fall-semester-capstone/pull/165) · [#166](https://github.com/psalms5110/2026-fall-semester-capstone/pull/166) |

> 동일 날짜의 관련 작업을 통합한 개발 기록이다. PR별 상세 구현, 실행 명령, 검증 시점 및 정확한 head는 아래 연결된 원본 기록에서 확인할 수 있다. 다른 작성자의 기록은 합치지 않는다.

## 2. Objective

상세·목록 조회 성능을 개선하고 통합 시연 기준과 v0.6 입력 검증의 일관성을 확보한다.

## 3. Work Performed

### 3.1. DB/API 성능 및 회귀

- 안정화 Phase 07-G2 — 일회용 PostgreSQL 저장·FastAPI 조회 paired 성능 측정 및 무결성 검증 (#156; [상세 기록](scenario-b-db-api-performance.md))
- 안정화 Phase 07-G3 — Detection·Incident 목록 관계 일괄 조회 및 API 응답·SQL 실행 수 비교 (#157; [상세 기록](scenario-b-batch-page-optimization.md))
- 안정화 Phase 07-G4 — Incident Reason 링크 일괄 조회, Timeline 4열 projection 및 paired 회귀 (#158; [상세 기록](scenario-b-batch-detail-optimization.md))

### 3.2. 통합 후보·재현·시연 문서

- 안정화 Phase 07-H — #158 기능 기준 보존, 종합 검증·성능·릴리스 승인 게이트 통합 (#159; [상세 기록](scenario-b-final-integration-candidate.md))
- 안정화 Phase 07-I — 설치·실행 재현 가이드, 개발 의존성 및 격리 검증 기준 (#160; [상세 기록](scenario-b-reproduction-guide.md))
- 안정화 Phase 07-J — 최종 시연 실행서, 격리 환경·리허설·대체 시연 및 증거 경계 (#161; [상세 기록](scenario-b-demo-preparation.md))
- v0.6 중간 개발 현황 — 영역별 구현·정확한 CI·부분 실측·성능·팀 인수 조건 정리 (#163; [상세 기록](v06-interim-development-checkpoint.md))

### 3.3. 평가·DET-001·DET-002 입력 경계

- v0.6 Phase 01 — 직접 평가·JSON v1.0/1.1·CSV Case ID 계약 통일 및 중복 위험 회귀 (#162; [상세 기록](evaluation-case-id-integrity.md))
- v0.6 Phase 02 — #164 Lab 기록 반영 merge, DET-001 원본 locator 검증 및 참여 Event 회귀 (#165; [상세 기록](v06-main-sync-det001-traceability.md))
- v0.6 Phase 03 — DET-002 비정상 source_type·URL 원문 제어문자 처리 및 인코딩 회귀 3개 (#166; [상세 기록](v06-det002-input-boundary.md))

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| #156 · 안정화 Phase 07-G2 — 일회용 PostgreSQL 저장·FastAPI 조회 paired 성능 측정 및 무결성 검증 | [상세 기록](scenario-b-db-api-performance.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #157 · 안정화 Phase 07-G3 — Detection·Incident 목록 관계 일괄 조회 및 API 응답·SQL 실행 수 비교 | [상세 기록](scenario-b-batch-page-optimization.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #158 · 안정화 Phase 07-G4 — Incident Reason 링크 일괄 조회, Timeline 4열 projection 및 paired 회귀 | [상세 기록](scenario-b-batch-detail-optimization.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #159 · 안정화 Phase 07-H — #158 기능 기준 보존, 종합 검증·성능·릴리스 승인 게이트 통합 | [상세 기록](scenario-b-final-integration-candidate.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #160 · 안정화 Phase 07-I — 설치·실행 재현 가이드, 개발 의존성 및 격리 검증 기준 | [상세 기록](scenario-b-reproduction-guide.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #161 · 안정화 Phase 07-J — 최종 시연 실행서, 격리 환경·리허설·대체 시연 및 증거 경계 | [상세 기록](scenario-b-demo-preparation.md) | Completed (문서 작성; 별도 PR CI 기록 없음·팀 검토 대기) |
| #163 · v0.6 중간 개발 현황 — 영역별 구현·정확한 CI·부분 실측·성능·팀 인수 조건 정리 | [상세 기록](v06-interim-development-checkpoint.md) | Completed (문서 작성; 별도 PR CI 기록 없음·팀 검토 대기) |
| #162 · v0.6 Phase 01 — 직접 평가·JSON v1.0/1.1·CSV Case ID 계약 통일 및 중복 위험 회귀 | [상세 기록](evaluation-case-id-integrity.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| #165 · v0.6 Phase 02 — #164 Lab 기록 반영 merge, DET-001 원본 locator 검증 및 참여 Event 회귀 | [상세 기록](v06-main-sync-det001-traceability.md) | Completed (해당 head CI 3종 Passed; main 미병합) |
| #166 · v0.6 Phase 03 — DET-002 비정상 source_type·URL 원문 제어문자 처리 및 인코딩 회귀 3개 | [상세 기록](v06-det002-input-boundary.md) | Completed (해당 head CI 2종 Passed; main 미병합) |
| 실제 전체 Scenario B 및 독립 Ground Truth | 해당 날짜의 기록 범위 | Not Tested |

위 결과는 원본 작업별 기록에 명시된 검증 상태를 인용한 것이다. 통합 문서를 작성하면서 테스트나 CI를 재실행한 것은 아니다. 원본 기록의 상세 CI·실측 근거 및 실패/재시도 이력을 우선한다.

## 5. Deliverables

- [v06-det002-input-boundary.md](v06-det002-input-boundary.md)
- [v06-main-sync-det001-traceability.md](v06-main-sync-det001-traceability.md)
- [v06-interim-development-checkpoint.md](v06-interim-development-checkpoint.md)
- [evaluation-case-id-integrity.md](evaluation-case-id-integrity.md)
- [scenario-b-demo-preparation.md](scenario-b-demo-preparation.md)
- [scenario-b-reproduction-guide.md](scenario-b-reproduction-guide.md)
- [scenario-b-final-integration-candidate.md](scenario-b-final-integration-candidate.md)
- [scenario-b-batch-detail-optimization.md](scenario-b-batch-detail-optimization.md)
- [scenario-b-batch-page-optimization.md](scenario-b-batch-page-optimization.md)
- [scenario-b-db-api-performance.md](scenario-b-db-api-performance.md)

## 6. Issues & Limitations

후보별 CI 결과와 팀 승인·실제 Lab 실행은 구분한다. 당시 릴리스 문서 작성과 코드 검증이 완료되어도 main 병합 및 전체 실측은 완료된 것이 아니다.

## 7. Next Steps & Dependencies

- 후속 개발 및 검증 기록에서 해당 시점의 미완료 조건을 확인한다.
- 실제 원본, 독립 Witness·Ground Truth, 팀 검토와 격리 DB/UI 검증은 별도로 확인한다.

## 8. References

- [Development Log Index](../README.md) · [공통 템플릿](../TEMPLATE.md)
- [정리 전 상세 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/tree/32d3da6ab6231203775792da9bc01444164bca0d/docs/progress/2026-11-28)
- [Release Readiness](../../release-readiness.md)
