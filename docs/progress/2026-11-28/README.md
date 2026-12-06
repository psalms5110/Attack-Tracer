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

- 안정화 Phase 07-G2 — 일회용 PostgreSQL 저장·FastAPI 조회 paired 성능 측정 및 무결성 검증 (#156; [상세 기록](../../technical/2026-11-28/scenario-b-db-api-performance.md))
- 안정화 Phase 07-G3 — Detection·Incident 목록 관계 일괄 조회 및 API 응답·SQL 실행 수 비교 (#157; [상세 기록](../../technical/2026-11-28/scenario-b-batch-page-optimization.md))
- 안정화 Phase 07-G4 — Incident Reason 링크 일괄 조회, Timeline 4열 projection 및 paired 회귀 (#158; [상세 기록](../../technical/2026-11-28/scenario-b-batch-detail-optimization.md))

### 3.2. 통합 후보·재현·시연 문서

- 안정화 Phase 07-H — #158 기능 기준 보존, 종합 검증·성능·릴리스 승인 게이트 통합 (#159; [상세 기록](../../technical/2026-11-28/scenario-b-final-integration-candidate.md))
- 안정화 Phase 07-I — 설치·실행 재현 가이드, 개발 의존성 및 격리 검증 기준 (#160; [상세 기록](../../technical/2026-11-28/scenario-b-reproduction-guide.md))
- 안정화 Phase 07-J — 최종 시연 실행서, 격리 환경·리허설·대체 시연 및 증거 경계 (#161; [상세 기록](../../technical/2026-11-28/scenario-b-demo-preparation.md))
- v0.6 중간 개발 현황 — 영역별 구현·정확한 CI·부분 실측·성능·팀 인수 조건 정리 (#163; [상세 기록](../../technical/2026-11-28/v06-interim-development-checkpoint.md))

### 3.3. 평가·DET-001·DET-002 입력 경계

- v0.6 Phase 01 — 직접 평가·JSON v1.0/1.1·CSV Case ID 계약 통일 및 중복 위험 회귀 (#162; [상세 기록](../../technical/2026-11-28/evaluation-case-id-integrity.md))
- v0.6 Phase 02 — #164 Lab 기록 반영 merge, DET-001 원본 locator 검증 및 참여 Event 회귀 (#165; [상세 기록](../../technical/2026-11-28/v06-main-sync-det001-traceability.md))
- v0.6 Phase 03 — DET-002 비정상 source_type·URL 원문 제어문자 처리 및 인코딩 회귀 3개 (#166; [상세 기록](../../technical/2026-11-28/v06-det002-input-boundary.md))

### 3.4. 조회 비용의 감소 원리

Incident 상세는 Reason마다 Event 참조를 반복 조회하고 Timeline은 Event별 전체 행을 읽었다. 이를 Reason 링크의 최대 1,000개 단위 일괄 조회와 Timeline의 네 열(event_id, timestamp, event_action, event_category) projection으로 바꿨다. 기존 정렬, 참조 검증 및 응답 모델을 유지한다.

r = Reason 수, e = 고유 Event 수일 때 기존/변경 Timeline의 SQL cursor 실행 수는 다음과 같다.

$
Q_{old}=4+r+e,\qquad Q_{new}=4+\lceil r/1000\rceil+\lceil e/1000\rceil
$

r=3, e=7인 fixture는 14→6회다. 32개 Incident가 저장된 격리 DB의 Timeline paired 측정 20회에서 P50은 10.452→5.561ms(46.79% 감소), P95는 10.933→6.314ms로 확인됐다. 실제 운영 네트워크 지연이나 동시 변경 성능이 아니다. [#158 상세 측정과 회귀](../../technical/2026-11-28/scenario-b-batch-detail-optimization.md).

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| DB/API 목록·상세·Timeline 성능 및 회귀 | 개별 PR의 합성 CI #156–#158 | Passed |
| 통합 후보 및 설치·재현 문서 | 개별 PR의 CI #159/#160 | Passed |
| 시연·중간 개발 현황 문서 | 문서 #161/#163; 별도 PR CI 기록 없음 | Not Tested |
| Case ID 및 DET-001/002 입력 경계 | 개별 PR의 합성 CI #162/#165/#166 | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 해당 날짜의 기록 범위 | Not Tested |

개별 검증의 정확한 커밋·CI 링크·실패 및 수정 이력은 3절의 상세 기록에 남아 있다. 이번 통합 기록 작성 과정에서 테스트를 재실행하지 않았다.

## 5. Deliverables

- DB/API batch 조회와 paired 성능 검증
- 릴리스 검토·설치·시연 가이드
- Case ID 및 탐지 입력 검증

구현 파일·재현 명령과 정확한 변경 범위는 3절의 상세 기록 및 1절의 PR을 참조한다.

## 6. Issues & Limitations

후보별 CI 결과와 팀 승인·실제 Lab 실행은 구분한다. 당시 릴리스 문서 작성과 코드 검증이 완료되어도 main 병합 및 전체 실측은 완료된 것이 아니다.

## 7. Next Steps & Dependencies

- 후속 개발 및 검증 기록에서 해당 시점의 미완료 조건을 확인한다.
- 실제 원본, 독립 Witness·Ground Truth, 팀 검토와 격리 DB/UI 검증은 별도로 확인한다.

## 8. References

- [Development Log Index](../README.md) · [공통 템플릿](../TEMPLATE.md)
- [정리 전 상세 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/tree/32d3da6ab6231203775792da9bc01444164bca0d/docs/progress/2026-11-28)
- [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
