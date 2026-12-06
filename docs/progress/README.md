# Development Progress

> 최신 전체 검증: [2026-12-07 Project Status](../project-status-2026-12-07.md). main 통합 완료, 실제 개별 실측과 합성 통합 검증을 구분한다.


침해사고 로그 분석 및 공격 추적 플랫폼의 개발 진행 기록을 관리한다.

이 디렉터리는 팀 전체의 작업 이력(Development History)을 남기기 위한 곳이다. 서버 구성·실험 절차·구현 사양에 관한 상세 기술 문서를 대체하지 않으며, **언제, 누가, 무엇을 수행했고, 무엇을 검증했는지**를 기록하고 해당 결과물에 연결한다.

## Development Log Index

날짜·작업 영역·작업명·작성자·상태를 기록한다. `Completed`는 해당 기록의 범위에서 완료된 작업을 뜻하며 과거 기록의 상태는 작성 당시 기준이다. 기술 상세, 코드, PR, CI, 검증 결과와 한계는 각 본문에 둔다. Log 열은 View log 링크 하나만 사용한다.

| Date | Work Area | Task | Author | Status | Log |
| --- | --- | --- | --- | --- | --- |
| 2026-12-07 | Shared | 저장소 보안 감사·Git 이력 정제·무결성 및 회귀 검증·Attack Tracer 이전 | L_kkkxn | Completed (정제 및 비공개 이전) | [View log](2026-12-07/shared-repository-security-and-migration.md) |
| 2026-12-07 | Shared · Detection / Correlation | AWS Witness 호환성 수정·실환경 관측 및 최종 통합 | L_kkkxn | Completed | [View log](2026-12-07/final-witness-and-integration.md) |
| 2026-12-06 | Detection / Correlation | 제한 로컬 Witness 9/9, 777/777 회귀; #198 병합, #199 대기 | L_kkkxn | In Progress (통합 대기) | [View log](2026-12-06/detection-s1-fd-validation-checkpoint.md) |
| 2026-12-06 | Detection / Correlation | Socket Cookie 진단 차단 및 upstream Addrspace 수정 조사 | L_kkkxn | Blocked | [View log](2026-12-06/detection-correlation-socket-cookie-diagnostic.md) |
| 2026-12-06 | Shared | Backend 동시 성능 실측 결과 정리 및 API 입력 경계 보완 | L_kkkxn | In Progress | [View log](2026-12-06/shared-backend-api-boundary-review.md) |
| 2026-12-06 | Telemetry / Lab | AWS 센서 관측 범위 검토 | kimmi | In Progress | [View log](2026-12-06/telemetry-lab-phase13-sensor-observability.md) |
| 2026-12-06 | Telemetry / Lab | 실제 Run 원본 인수 및 독립 평가 준비 | kimmi | In Progress | [View log](2026-12-06/telemetry-lab-phase14-run-collection-prep.md) |
| 2026-12-05 | Shared | Lab 오프라인 안정화, RAW 인수 및 Backend Snapshot·동시 저장 회귀 검증 (지원 브랜치; 실제 Run 대기) | L_kkkxn | In Progress | [View log](2026-12-05/shared-lab-backend-stabilization.md) |
| 2026-12-05 | Frontend / Visualization | Phase 13 화면 연결·오류 경계, Phase 14 사용성·접근성·그래프 규모 검증 (Docker 합성 데이터) | nagyeong-lee | 기록 본문 미확인 | [View log](2026-12-05/ui-stability-verification.md) |
| 2026-12-04 | Shared | DET-002 및 교차 소스 Correlation 식별자 무결성 개선 (합성 CI) | L_kkkxn | Completed | [View log](2026-12-04/shared-correlation-identity-hardening.md) |
| 2026-12-03 | Shared | Witness 제한 실측, DB 백업·UI 지원 및 통합 검증 | L_kkkxn | In Progress | [View log](2026-12-03/shared-witness-integration-validation.md) |
| 2026-12-03 | Backend / Data | Phase 15 데이터 품질·성능 재측정 및 API 계약·Incident 통계 검토 | somm3122 | Completed | [View log](2026-12-03/backend-data-phase15-api-performance-review.md) |
| 2026-12-03 | Backend / Data | Phase 14 PostgreSQL 백업·복구 및 데이터 무결성 검증 (개인 로컬 테스트 DB) | somm3122 | Completed | [View log](2026-12-03/backend-data-phase14-postgres-backup-restore.md) |
| 2026-12-03 | Backend / Data | Phase 13 API 응답 보안 및 접근 경계 검토 (로컬 PostgreSQL 및 Ephemeral PostgreSQL CI 검증 완료) | somm3122 | Completed | [View log](2026-12-03/backend-data-phase13-api-security-review.md) |
| 2026-12-02 | Detection / Correlation | 독립 Witness Collector 기반 및 제한 Kali 실측 | L_kkkxn | In Progress | [View log](2026-12-02/detection-correlation-witness-collectors.md) |
| 2026-12-01 | Detection / Correlation | Conntrack mixed protocol 및 Lifecycle offline 구현 | L_kkkxn | Completed | [View log](2026-12-01/detection-correlation-conntrack-foundations.md) |
| 2026-12-01 | Frontend / Visualization | Phase 12 사용성 개선 | nagyeong-lee | Completed | [View log](2026-12-01/phase12-usability-improvements.md) |
| 2026-12-01 | Frontend / Visualization | Phase 11-1 Local Demo UI 검증 | nagyeong-lee | Completed | [View log](2026-12-01/local-demo-verification.md) |
| 2026-11-30 | Shared | Frontend Local 통합, 독립 시연 환경, 문서 구조 정리 및 v0.7 API 안정화 | L_kkkxn | In Progress | [View log](2026-11-30/shared-frontend-local-integration.md) |
| 2026-11-29 | Shared | DET-003/004 식별자 및 Flow ID 입력 경계 안정화 | L_kkkxn | Completed | [View log](2026-11-29/README.md) |
| 2026-11-28 | Frontend / Visualization | Sample/Local 데이터 모드, Dashboard·목록·상세·Timeline·Attack Path·Log Source 연동 | nagyeong-lee | In Progress | [View log](2026-11-28/frontend-local-data-integration.md) |
| 2026-11-28 | Shared | DB/API 성능·릴리스 준비 및 v0.6 입력 계약 안정화 | L_kkkxn | Completed | [View log](2026-11-28/README.md) |
| 2026-11-27 | Shared | Witness·Mapping 안정화, 보안 및 합성 성능·화면 검증 | L_kkkxn | Completed | [View log](2026-11-27/README.md) |
| 2026-11-27 | Telemetry / Lab | EC2 텔레메트리·시간 동기화·로그 상태, 계약/Preflight 재검증 및 Scenario B 인수 준비 (EC2·계약 검증; 실측 인수 대기) | kimmi | In Progress | [View log](2026-11-27/telemetry-lab-readiness-and-handoff.md) |
| 2026-11-26 | Shared | RAW→DB/API 검증, 실제 개별 센서 관측 및 Witness 설계 | L_kkkxn | In Progress | [View log](2026-11-26/README.md) |
| 2026-11-25 | Shared | Scenario B 분석 파이프라인·저장·독립 평가 통합 | L_kkkxn | Completed | [View log](2026-11-25/README.md) |
| 2026-11-25 | Telemetry / Lab | Incident v0.1.0 계약 매퍼 점검 — 예제 5개, RAW→Incident 6건, Preflight 43건 (담당자 로컬 검증; 실측 대기) | kimmi | In Progress | [View log](2026-11-25/telemetry-lab-contract-and-preflight-check.md) |
| 2026-11-25 | Backend / Data | Evidence API 임시 접근 게이트 및 메타데이터 API 구현·로컬 테스트 (임시 접근 경계; 운영 인증·인가 및 실제 Scenario B 미완료) | somm3122 | Completed | [View log](2026-11-25/backend-data-evidence-access-boundary.md) |
| 2026-11-25 | Shared Integration · Backend / Frontend | Ephemeral PostgreSQL → FastAPI → Chromium E2E CI 재검증 (Run #54) (CI 통합 검증; 합성 데이터) | somm3122 | Completed | [View log](2026-11-25/ephemeral-postgres-api-ci-verification.md) |
| 2026-11-25 | Shared Documentation | 이전 Draft 기술 문서·상세 검증 기록 통합 (문서 작성 범위; 기능 미병합) | L_kkkxn | Completed | [View log](2026-11-25/team-technical-document-reconciliation.md) |
| 2026-11-25 | Shared Documentation / Detection | 최신 검증 기준선, PR 통합 및 실측 평가·Demo 계획 문서화 (#97) | L_kkkxn | Completed | [View log](2026-11-25/team-documentation-release-readiness.md) |
| 2026-11-24 | Shared | Scenario B 탐지·상관분석·Attack Path 및 DB/API 통합 | L_kkkxn | Completed | [View log](2026-11-24/README.md) |
| 2026-11-24 | Backend / Data | Phase 11 — 파이프라인 통합 Backend 독립 검증 및 Common Event 정규화 계약 테스트 보강 (Backend 독립 검증 완료; 실제 Scenario B 원본 로그 및 Frontend 연동 미완료) | somm3122 | In Progress | [View log](2026-11-20/backend-data-phase11-integration.md) |
| 2026-11-24 | Backend / Data | Backend API 오류 응답 및 Event Repository 페이지네이션 경계 테스트 보강 | somm3122 | Completed | [View log](2026-11-24/backend-data-api-repository-test-hardening.md) |
| 2026-11-24 | Backend / Data | Phase 12 데이터 품질 및 성능 검증 | somm3122 | Completed | [View log](2026-11-24/backend-data-phase12-data-quality-performance.md) |
| 2026-11-23 | Shared | Recon-Web 저장·평가 기반 및 Local 결과·Evidence 보안 통합 | L_kkkxn | Completed | [View log](2026-11-23/README.md) |
| 2026-11-20 | Frontend / Visualization | Phase 4 리뷰 피드백 반영(screen-flow·wireframes 문서, Severity 배지 라벨·5단계 문서화, Evidence 일괄 마스킹) 및 Phase 5~6 라우팅 기반 Event·Detection·Incident 목록/상세 화면 구현 (Mock 데이터 기준; 로컬 test·lint·build 통과; GitHub Actions spending limit으로 CI 미실행; Timeline·Attack Path·API 연동 미완료) | nagyeong-lee | Completed | [View log](2026-11-20/frontend-phase4-6-review-fixes.md) |
| 2026-11-19 | Detection / Correlation · Telemetry / Lab | 단일 RECON-WEB 실측 Run: 원본/Binding 7건·Event 7건·DET-001 1건·DET-002 2건·`inferred` Correlation 후보 1건 검증 (Recon→Web 후보; Incident/DB/API/UI 및 Scenario B 미검증) | L_kkkxn | Completed | [View log](2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md) |
| 2026-11-18 | Detection / Correlation | RECON-001 원본 증거 6/6·Common Event 6건·DET-001 실측 후보 1건 보존 및 재현 검증 (RECON-001 단독; DB/API 및 Recon→Web 미검증) | L_kkkxn | Completed | [View log](2026-11-18/detection-correlation-recon001-real-evidence-validation.md) |
| 2026-11-17 | Shared — Frontend · Backend Integration | Local Detection·Incident·Timeline 선택적 API Preview 구현 및 합성 브라우저 통합 검증 (WEB-001 Incident·Timeline 실측 UI 확인; 전체 Scenario B 미완료) | L_kkkxn | Completed | [View log](2026-11-17/team-frontend-local-results-api-preview.md) |
| 2026-11-17 | Detection / Correlation · Shared Backend Integration | WEB-001 Detection 2건·Incident 후보 1건의 PostgreSQL 저장/조회 및 FastAPI Detection·Incident·Timeline 실측 검증 (실측 HTTP 단일 요청 후보 통합; 전체 Scenario B 미완료) | L_kkkxn | Completed | [View log](2026-11-17/detection-correlation-web001-result-api-integration.md) |
| 2026-11-16 | Shared — Detection / Correlation · Backend Evidence | WEB-001 원본 참조 불일치 원인 분석·복구 및 Archive→Common Event→PostgreSQL→FastAPI 검증 경로 문서화 (문제 분석·실측 참조 검증; 전체 Scenario B 미완료) | L_kkkxn | Completed | [View log](2026-11-16/shared-web001-evidence-provenance-recovery.md) |
| 2026-11-16 | Detection / Correlation · Evidence | WEB-001 원본 Archive·정제 Event·임시 PostgreSQL·FastAPI Evidence 참조 6/6 통합 검증 (실측 Event 참조 검증 범위; 전체 Scenario B 미완료) | L_kkkxn | Completed | [View log](2026-11-16/web001-raw-origin-audit.md) |
| 2026-11-15 | Team Integration / Frontend·Backend | Chromium·Vite·FastAPI·일회용 PostgreSQL 브라우저 E2E 검증 (PR #53) (CI browser E2E) | L_kkkxn | Completed | [View log](2026-11-15/team-browser-e2e-postgres-api.md) |
| 2026-11-15 | Team Integration / Backend API | 임시 PostgreSQL→Repository→FastAPI 실제 쿼리 통합 테스트 6건·CI 추가 (PR #52) (ephemeral CI) | L_kkkxn | Completed | [View log](2026-11-15/team-backend-postgres-api-ci-integration.md) |
| 2026-11-15 | Team Integration / Frontend | 기존 EventFilter의 Local API 적용·Previous/Next 페이지 및 Query 경합 보호 (PR #50) (unit/contract CI) | L_kkkxn | Completed | [View log](2026-11-15/team-frontend-events-api-filter-pagination.md) |
| 2026-11-15 | Team Integration / Frontend | 기존 Mock 유지하는 로컬 Events API 선택적 연결 및 응답 계약 테스트 (PR #49) (contract tests) | L_kkkxn | Completed | [View log](2026-11-15/team-frontend-events-api-preview.md) |
| 2026-11-15 | Frontend / Team QA | Evidence 민감값 표시 마스킹 보완 및 합성 테스트 5개 (PR #48) (CI only) | L_kkkxn | Completed | [View log](2026-11-15/team-frontend-evidence-masking.md) |
| 2026-11-15 | Team Integration / Frontend / Backend | 심각도 5단계 수정 및 Frontend·Backend API 자동 CI 검증 (PR #47) (CI only) | L_kkkxn | Completed | [View log](2026-11-15/team-frontend-backend-qa.md) |
| 2026-11-15 | Detection / Correlation | 단일 Run 증거 범위 사전검사 CLI·합성 테스트 및 Lab 인계 계약 (PR #46) (synthetic) | L_kkkxn | Completed | [View log](2026-11-15/detection-run-evidence-preflight.md) |
| 2026-11-14 | Detection / Correlation | PR 자동 회귀 및 Incident 계약 CI 구성 | L_kkkxn | Completed | [View log](2026-11-14/detection-correlation-ci-contract-validation.md) |
| 2026-11-14 | Detection / Correlation | Phase 7 — HTTP 관측·Recon-Web Incident 후보 통합 Preview | L_kkkxn | In Progress | [View log](2026-11-14/detection-correlation-incident-path-integration.md) |
| 2026-11-14 | Detection / Correlation | Phase 5/7 — Correlation Model 및 Reason Provenance 보존 프로토타입 | L_kkkxn | In Progress | [View log](2026-11-14/detection-correlation-reason-provenance-prototype.md) |
| 2026-11-14 | Detection / Correlation | Phase 7 — Recon → Web Reason Backend 인계 및 Evidence 보존 경계 검증 | L_kkkxn | In Progress | [View log](2026-11-14/detection-correlation-phase7-recon-web-handoff.md) |
| 2026-11-14 | Detection / Correlation | Phase 5~6 — Recon → Web Verified-Run Correlation Gate | L_kkkxn | In Progress | [View log](2026-11-14/detection-correlation-recon-web-gate.md) |
| 2026-11-12 | Detection / Correlation | Phase 7 — WEB-001 Incident 후보 생성 및 전체 테스트 검증 | L_kkkxn | In Progress | [View log](2026-11-12/detection-correlation-phase7-incident-candidate-validation.md) |
| 2026-11-12 | Detection / Correlation | DET-001 Suricata Recon 후보 구현 (Phase 3~4, Phase 5~6 선행) | L_kkkxn | In Progress | [View log](2026-11-12/detection-correlation-det001-recon-initial.md) |
| 2026-11-11 | Telemetry / Lab | Phase 8 Host–Network 교차 검증 기록 | kimmin | Completed | [View log](2026-11-11/scenari-b-telemetry-correlatrion.md) |
| 2026-11-10 | Backend / Data | Phase 9 — Evidence Traceability 개선 및 검증 | somm3122 | In Progress | [View log](2026-11-10/backend-data-phase9-evidence-traceability.md) |
| 2026-11-09 | Backend / Data | Phase 8 — FastAPI Read-only API 구현 및 검증 | somm3122 | In Progress | [View log](2026-11-09/backend-data-phase8-fastapi-api.md) |
| 2026-11-05 | Backend / Data | Phase 7 — Result Repository 구현 및 검증 | somm3122 | Completed | [View log](2026-11-05/backend-data-phase7-result-repository.md) |
| 2026-11-04 | Detection / Correlation | DET-002 및 WEB-001 실제 로그 Correlation 검증 (MVP) | L_kkkxn | Completed | [View log](2026-11-04/detection-correlation-det002-web001-validation.md) |
| 2026-11-04 | Backend / Data | Phase 6 — PostgreSQL Repository | somm3122 | Completed | [View log](2026-11-04/backend-data-phase6-postgres-repository.md) |
| 2026-11-02 | Backend / Data | Phase 4 — Common Event Normalization | somm3122 | Completed | [View log](2026-11-02/backend-data-phase4-normalization.md) |
| 2026-11-02 | Telemetry / Lab | Phase 7 — auditd 최소 감사 규칙 설계 및 Host Telemetry 검증 | kimmi | Completed | [View log](2026-11-02/telemetry-lab-auditd-validation.md) |
| 2026-11-01 | Frontend / Visualization | Phase 4 — 공통 UI 구조 구현 (Layout, 공통 Component, UI Naming 기준) | nagyeong-lee | Completed | [View log](2026-11-01/frontend-visualization-common-ui.md) |
| 2026-10-31 | Frontend / Visualization | Phase 1~3 — 화면 흐름, 정보 구조, Wireframe 및 Mock Data | nagyeong-lee | Completed | [View log](2026-10-31/frontend-visualization-screen-flow-and-mock.md) |
| 2026-10-25 | Telemetry / Lab | Kali 실습 결과 정리 및 후속 작업 인계 문서 작성 | L_kkkxn | Completed | [View log](2026-10-25/telemetry-lab-kali-handoff.md) |
| 2026-10-25 | Telemetry / Lab | NOISE-001 · RECON-001 · WEB-001 · WEB-002 · OUTBOUND-001 — Kali 개별 실험 및 로그 관측 | L_kkkxn | Completed | [View log](2026-10-25/telemetry-lab-kali-scenario-execution.md) |
| 2026-10-15 | Detection / Telemetry Correlation | Phase 9~10 정적 시뮬레이션 및 검증 기록 | kimmin | Completed | [View log](2026-11-15/scenario-b-detection-validation.md) |
| 2026-10-14 | Telemetry / Lab | BASE-001 — Normal Traffic Baseline | L_kkkxn | Completed | [View log](2026-10-14/telemetry-lab-baseline.md) |

> 2026-10-25 기록의 `Completed`는 **문서 작성과 Kali 개별 실험·확인된 로그 관측 범위**에만 적용한다. 익명화 샘플, 요청별 Ground Truth, auditd 검증, Scenario B 연속 재현 및 통합 검증은 별도 후속 작업이다.

2026-11-16의 [원본 감사 기록](2026-11-16/web001-raw-origin-audit.md)은 Archive 식별·검증 도구 개발과 당시 검증 상태를 순차적으로 남긴 이력이다. 같은 날의 [문제 원인 분석·복구 기록](2026-11-16/shared-web001-evidence-provenance-recovery.md)은 원본 파일명 불일치와 레거시 Locator 검증 오류의 진단, 복구 과정의 실제 코드·명령, 격리 PostgreSQL 및 Evidence API 6/6 실측 결과를 한 문서에서 재구성한다. 두 기록의 `Completed`는 해당 WEB-001 Event 참조 검증 범위에 한정된다.

2026-11-19의 [단일 RECON-WEB 실측 검증 기록](2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md)은 기존 RECON-001/WEB-001과 별도로 새 Run을 실행한 후 Nginx·Suricata 원본 증거·익명화 Source Binding·실제 탐지 재생성 및 `inferred` 상관분석 후보 1건을 검증한 이력이다. 검토·승인은 Lab 담당자의 원본 대조에 근거하며, Incident 생성·DB/API/UI와 전체 Scenario B 검증까지 완료했다는 뜻은 아니다.

새 작업은 관련 기존 기록에 통합할 수 있는지 먼저 확인한다. 새 기록을 작성하는 경우에만 이 표에 한 행을 추가한다. 서로 다른 작성자와 독립적인 작업은 구분하며, 가장 최근 작업이 위에 오도록 정렬한다. Log 열에는 `View log` 링크 하나만 사용한다.

## Directory Structure

```text
docs/
├── progress/
│   ├── README.md
│   ├── TEMPLATE.md
│   ├── 2026-10-14/ (1 Markdown records)
│   ├── 2026-10-25/ (2 Markdown records)
│   ├── 2026-10-31/ (1 Markdown records)
│   ├── 2026-11-01/ (1 Markdown records)
│   ├── 2026-11-02/ (2 Markdown records)
│   ├── 2026-11-04/ (2 Markdown records)
│   ├── 2026-11-05/ (1 Markdown records)
│   ├── 2026-11-09/ (1 Markdown records)
│   ├── 2026-11-10/ (1 Markdown records)
│   ├── 2026-11-11/ (1 Markdown records)
│   ├── 2026-11-12/ (2 Markdown records)
│   ├── 2026-11-14/ (5 Markdown records)
│   ├── 2026-11-15/ (8 Markdown records)
│   ├── 2026-11-16/ (2 Markdown records)
│   ├── 2026-11-17/ (2 Markdown records)
│   ├── 2026-11-18/ (1 Markdown records)
│   ├── 2026-11-19/ (1 Markdown records)
│   ├── 2026-11-20/ (2 Markdown records)
│   ├── 2026-11-23/ (1 Markdown records)
│   ├── 2026-11-24/ (3 Markdown records)
│   ├── 2026-11-25/ (6 Markdown records)
│   ├── 2026-11-26/ (1 Markdown records)
│   ├── 2026-11-27/ (2 Markdown records)
│   ├── 2026-11-28/ (2 Markdown records)
│   ├── 2026-11-29/ (1 Markdown records)
│   ├── 2026-11-30/ (1 Markdown records)
│   ├── 2026-12-01/ (3 Markdown records)
│   ├── 2026-12-02/ (1 Markdown records)
│   ├── 2026-12-03/ (4 Markdown records)
│   ├── 2026-12-04/ (1 Markdown records)
│   ├── 2026-12-05/ (2 Markdown records)
│   ├── 2026-12-06/ (5 Markdown records)
│   └── 2026-12-07/ (2 Markdown records)
└── technical/
    ├── README.md
    └── YYYY-MM-DD/ (historical technical details)
```

2026-11-23~29의 세부 기술 기록 79개는 [Technical Record Archive](../technical/README.md)로 분리했다. progress에는 날짜별 통합 개발 기록과 팀원별 기록을 유지한다. 이전 날짜의 독립 작업과 별도 과거 기록은 그대로 보존한다.

추가로 연결한 과거 기록: [11-11 Host–Network 교차 검증](2026-11-11/scenari-b-telemetry-correlatrion.md) · [Phase 9~10 탐지 검증 및 정적 텔레메트리 시뮬레이션](2026-11-15/scenario-b-detection-validation.md). 후자는 본문 날짜(2026-10-15)와 폴더 날짜(2026-11-15)가 다르므로 임의 수정하지 않았다. 두 기록은 기존 작성자 보고 및 과거 실험 범위로 유지하며 현행 전체 Scenario B의 독립 실측이나 정확도 근거로 전용하지 않는다.

향후 기록은 작업한 날짜에 해당하는 디렉터리 아래 추가한다.

```text
docs/progress/YYYY-MM-DD/<work-area>-<task>.md
```

파일 이름의 `work-area`는 아래 표의 식별자 중 하나를 사용한다.

| Work Area | File prefix | Examples |
| --- | --- | --- |
| Telemetry / Lab | `telemetry-lab` | `telemetry-lab-network-recon.md` |
| Backend / Data | `backend-data` | `backend-data-nginx-parser.md` |
| Detection / Correlation | `detection-correlation` | `detection-correlation-det-001.md` |
| Frontend / Visualization | `frontend-visualization` | `frontend-visualization-timeline.md` |
| 공통 작업 | `shared` | `shared-event-schema.md` |

같은 날짜·작성자의 관련 작업은 하나의 기록으로 묶고, 독립적인 작업에만 구체적인 `task` 이름을 사용한다. 날짜별 `README.md`가 있는 경우 해당 작성자의 통합 기록을 먼저 읽는다. 장문의 구현·재현·검증 자료는 기존 기능별 기술 문서 또는 `docs/technical/YYYY-MM-DD/`에 두고 개발 기록 본문에서 연결한다. 과거 고정 커밋의 링크는 당시 경로를 보존한다.

## Recording Rules

1. [TEMPLATE.md](TEMPLATE.md)를 복사하여 동일한 항목과 상태값을 사용한다.
2. `Author`에는 실제 작업자의 지정된 작성자 표기만 기입한다. L_kkkxn의 작업은 `L_kkkxn`으로 통일하며 GitHub 링크의 계정명은 변경하지 않는다. 직책이나 역할을 덧붙이지 않으며, 담당 영역은 `Work Area`에 따로 기록한다. 담당 영역과 실제 작업자가 다를 수 있으므로 둘을 구분한다.
3. `Work Area`는 작업 내용의 성격을 기준으로 선택한다. 단순히 작성자의 고정 담당 역할로 결정하지 않는다.
4. `Status`는 `Completed`, `In Progress`, `Blocked` 중 하나를 사용한다. 계획 단계의 작업은 실제 작업 기록으로 등록하지 않는다.
5. 수행 내용과 검증 결과를 구별한다. 실제로 확인하지 않은 성공·탐지·공격 성립 여부를 완료했다고 기재하지 않는다.
6. 작업 결과물의 저장소 상대 경로 및 관련 Issue / Commit / PR 링크를 가능한 범위에서 연결한다. 링크가 아직 없다면 `N/A`로 표시한다.
7. 오류, 해결 내용, 미해결 한계와 후속 검증 조건을 기록한다. 별다른 문제가 없었다면 `특이사항 없음`이라고 기입한다.
8. 문서는 외부 기술 검토자도 독립적으로 이해할 수 있도록 문제 정의, 기술적 판단, 실제 변경 사항, 재현 명령, 검증 결과와 한계를 중심으로 구성한다. 특정 인원에게 전달하거나 작업을 요청하는 내부 인계·지시 문구보다 검증 가능한 기술적 사실과 기준을 서술한다.
9. 핵심 구현 코드, 검증에 필요한 수식, 실제 출력과 결과 해석을 본문 또는 직접 연결한 상세 기술 기록에 담는다. 의미 없는 수식이나 반복 설명을 추가하지 않는다. 명령어·코드·예상 결과는 현재 저장소에 존재하는 실제 경로와 계약을 기준으로 작성하고, 과거 실행 결과·합성 데이터·실측 검증·아직 수행하지 않은 절차를 명확히 구분한다.
10. 의미 있는 기능·검증 단위로 기록한다. 하나의 PR이나 커밋마다 새 로그를 만들지 않고 같은 작업의 구현·수정·회귀를 기존 기록에 통합한다. 관련 PR/Commit/CI는 기록 본문에 연결하며 Index의 Log 열은 `View log` 한 개로 유지한다.
11. 작업에 대응하는 코드·데이터·기술 문서가 있으면 가능한 한 동일한 PR에 개발 기록과 Index 변경을 포함한다. 이미 병합된 작업은 기록만 별도 PR로 추가할 수 있다.
12. 비밀번호, 개인키, 토큰, 실제 세션 ID, 비익명화된 민감 로그를 개발 기록에 포함하거나 커밋하지 않는다.

## Documentation Responsibilities

| Location | Purpose |
| --- | --- |
| Repository [`README.md`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/README.md) | 프로젝트 개요와 핵심 문서 안내 |
| [`docs/infrastructure/`](https://github.com/psalms5110/2026-fall-semester-capstone/tree/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/infrastructure) | AWS 및 팀 실습 환경의 구축·검증 문서 |
| [`docs/roles/`](https://github.com/psalms5110/2026-fall-semester-capstone/tree/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/roles) | 영역별 책임과 개발 가이드 |
| `docs/progress/` | 날짜·작업·실제 수행자 기준의 개발 이력 |
| [`docs/technical/`](../technical/README.md) | 과거 세부 기술·검증 기록 보존 및 참조 |
| [`lab/scenarios/`](https://github.com/psalms5110/2026-fall-semester-capstone/tree/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/lab/scenarios) | 시나리오별 실험 절차·Ground Truth |
| [`lab/samples/`](https://github.com/psalms5110/2026-fall-semester-capstone/tree/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/lab/samples) | 공유 가능한 익명화 로그 샘플 |

## Initial Milestone

기존 AWS Lab 환경 구성과 기본 검증은 [`docs/infrastructure/aws-lab-server-validation.md`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/infrastructure/aws-lab-server-validation.md)에 기록되어 있다.

2026-10-14의 BASE-001은 인프라 준비 이후 정상 HTTP 트래픽을 직접 생성하여 Nginx와 Suricata의 대응 기록을 검증하고, 공유용 데이터셋으로 병합한 첫 번째 데이터 수집 마일스톤이다. 상세 실험 절차 및 한계는 [BASE-001 시나리오 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/lab/scenarios/baseline/README.md)를 기준으로 한다.

## Additional Milestone — Kali Scenario Validation (2026-10-25)

2026-10-25의 작업 기록은 Kali를 사용해 NOISE-001(반복 정상 HTTP 요청), RECON-001(제한적 포트 조사), WEB-001(SQL Injection 시험), WEB-002(Command Injection 시험), OUTBOUND-001(DVWA에서 Kali로 HTTP 통신) 등 **5개 개별 실험**을 진행하고, Nginx·Suricata에서 대응하는 이벤트를 확인한 내용을 정리한 것이다.

- [Kali 실습 실행 및 검증 기록](2026-10-25/telemetry-lab-kali-scenario-execution.md): 실행 시각·명령·관측 결과·실패 및 해결 과정.
- [Lab 인계 및 후속 작업](2026-10-25/telemetry-lab-kali-handoff.md): 원본 보존, 익명화·Ground Truth, auditd 및 통합 검증의 미완료 사항.
- [실험 재현 및 관측 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/lab/scenarios/kali-validation-2026-10-25/README.md): 개별 시나리오 절차와 검증 범위.
- [관측 요약 CSV](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/lab/scenarios/kali-validation-2026-10-25/observation-summary.csv): 관측 이벤트 집계이며, 요청별 정답을 확정한 Ground Truth CSV가 아니다.

이번 기록으로 **Scenario B 전체 Incident Reconstruction이 완료된 것은 아니다.** 이후 2026-11-02 호스트 auditd 최소 규칙 검증과 2026-11-04 WEB-001 비공개 정제 후보를 이용한 초기 Detection/Correlation 검증이 추가됐으나, **DVWA 공격과 Host Evidence의 직접 연결**, 최종 요청별 Ground Truth, 하나의 연속된 Scenario B 재현 및 기능별 통합 검증은 계속 진행해야 한다.
