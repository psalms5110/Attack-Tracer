# Scenario B 실측 평가 및 Demo 검증 계획

> Historical record — 작성 당시의 개발 계획·검토·검증 기록이다. 현재 사용 및 검증 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

> 2026-12-07 최종 기능 통합: #194/#183 CI 각 5종 성공, main `439b98b`. 합성 Local Demo와 개별 AWS/Kali 실측은 구분한다. 실제 전체 Scenario B 동일 Run, 독립 labels 및 정량 정확도는 미검증이다. 현재 시연은 [최종 시연 실행서](../evaluation/scenario-b-demo-runbook.md), 결과 및 한계는 [최종 상태](project-status-2026-12-07.md)를 따른다. 아래 11월 계획은 당시의 목표와 검증 조건을 보존한다.

> 2026-11-28 후속 기준: #159 exact CI 3종/6 jobs 성공. [설치·실행 재현 가이드](reproduction-guide.md) 및 [종합 검증](../evaluation/scenario-b-consolidated-validation-20261128.md) 참조. Sample 화면과 disposable CI 전체 합성 통합 결과, 실제 Run을 구분한다. 현재 전체 실제 Run 미확보이며 합성 시연은 실제 공격 검증이 아니다.

기준일: 2026-11-25. 계획서이며 새 실험이나 정량 결과를 기록한 문서가 아니다.
[현재 검증 기준선](project-status-2026-11-25.md) 및 [통합 계획](release-readiness.md)과 함께 사용한다.

## 2026-11-26 v0.5 시연 기준 갱신

#119 기능 기준 `e9f496e`의 3종 CI 성공 ([Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926801) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926942) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45657926778)). 최신 단일 검토 후보 및 실제 실행 순서는 [v0.5 RC 체크리스트](scenario-b-v05-release-candidate.md)를 사용한다. 기존 합성 UI 회귀와 RAW→Workflow 회귀, Workflow→DB/API 회귀는 서로 연결되는 계약을 검증하지만, 동일 RAW 파일에서 브라우저까지 단일 실측 Run을 끝낸 기록은 아니다. UI 합성 seed는 별도 경로이며 신규 persistence CLI를 직접 실행하는 브라우저 시나리오는 아니다. 이 제한을 발표에서 명시한다. 실측 미확보 시 합성 결과와 기존 실측 Recon-Web을 분리하여 시연한다.

## 1. 목적과 안전 경계

팀이 승인한 격리 AWS/Kali Lab에서 동일 Run의 관측 증거를 확인하고,
Ground Truth에 근거하여 분석 후보와 UI 결과를 평가한다. 외부 시스템,
실제 계정/비밀 데이터 또는 공개 인터넷에 노출된 취약 서비스는 대상이 아니다.
실험은 합의된 범위와 담당자 권한에서 수행하며 원본은 제한된 비공개 저장소에
보존한다. Git에는 익명화된 요약·집계·검증 결과만 남긴다.

## 2. 실측 인수 자료

| 자료 | 확인 사항 |
| --- | --- |
| Run manifest | Run ID, 범위, 관측 시각/UTC 정렬, 각 Source ID, 원본 검토 책임 |
| Nginx / Suricata | 동일 Run의 원본 참조, HTTP 대응, Flow 방향 및 수집 지연 |
| auditd RAW | native ABI, epoch/serial, exe, success, euid, host; 합성 CSV로 대체 금지 |
| identity mapping | 실제 서비스 UID, 호스트/컨테이너 경계, PID lifetime 및 namespace |
| relation review | Web→Host 요청/실행 연결, Host→Outbound 소켓/Flow 연결, NAT/방향 및 모호 후보 |
| independent labels | 실제 수행 행위, 관측 가능 여부, 판정 기회별 기대 레이블과 검토 근거 |

현재 DET-002가 지원하는 Web 관측이 Host 실행을 유발했다는 가정은 금지한다.
실제 연결 근거가 확보되지 않으면 부분 후보 또는 미검증으로 기록한다.
현행 Rule 범위와 실제 시나리오가 맞지 않으면 별도 설계 리뷰 후 수정한다.
독립 RECON-001/WEB-001/OUTBOUND-001을 연결해 전체 성공으로 발표하지 않는다.

## 3. 평가 단위 및 절차

1. 먼저 실험·정상/Noise 레이블을 확정하고 검토자·근거를 남긴다.
2. Parser 입력 건수와 유효/오류/지원 밖 건수를 분리한다. 정상화된 Event ID,
   UTC 및 원본 참조를 검증한다.
3. Detection은 규칙별로 판정 기회(예: 검토된 요청 또는 실행 관측)를 정의한다.
   Nginx/Suricata 복수 Event를 독립적인 실제 공격으로 중복 계산하지 않는다.
4. Correlation은 검토한 연결 후보를 평가 단위로 삼는다. 실제 관련 관계, 무관
   관계, 애매하거나 증거가 부족한 관계를 구분한다.
5. 전체 Candidate는 정확한 Run/공통 앵커/Reason/Event 구성 및 예상 시간순서를
   검사한다. 부분 증거만 있는 경우 전체 후보가 생성되지 않는지 확인한다.
6. 격리 DB에 저장하고 API/Timeline/Attack Path 및 UI 참조를 확인한다.
   정량 결과와 원본 검토 결과는 별도로 보존한다.

합성 회귀의 양성/음성 레이블은 가상 조건이다. 실제 평가 도구 Draft [#77](https://github.com/psalms5110/2026-fall-semester-capstone/pull/77)는
TP/FP/TN/FN과 Precision/Recall/F1 계산을 준비했으며 실측 데이터가 필요하다.

| 지표 | 정의 |
| --- | --- |
| Precision | TP / (TP + FP) |
| Recall | TP / (TP + FN) |
| F1 | 2 × Precision × Recall / (Precision + Recall) |
| FPR | FP / (FP + TN) |
| FNR | FN / (FN + TP) |
| Parser 오류율 | 오류 기록 수 / 입력 대상 기록 수 (지원 밖 별도 집계) |

분모가 0이면 N/A로 표시하며 0 또는 100%로 꾸미지 않는다. 판정 불가/센서
누락 건수는 별도 기록하고 평가 제외 기준을 공개한다. 튜닝과 평가 데이터는
가능한 한 분리하며 소규모 표본의 결과를 일반화하지 않는다.

### 실측 결과 기록 양식

| 구분 | 표본 수 | TP | FP | TN | FN | 제외/미검증 | Precision | Recall | F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DET-001 | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| DET-002 | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| DET-003 | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| DET-004 | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| Correlation 관계별 | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |

성능 평가 시 입력 규모, 환경, 반복 횟수, 평균/P95, DB 포함 여부를 기록한다.
[기존 Backend Phase 12 측정](../progress/2026-11-24/backend-data-phase12-data-quality-performance.md)은
별도 기준이며 전체 실측 성능과 합산하지 않는다.

## 4. 발표 및 데모 흐름

| 순서 | 시연 내용 | 검증 근거/설명 |
| --- | --- | --- |
| 1 | 문제 정의 및 Lab/플랫폼 분리 | 여러 로그의 단편적 관측을 연결 |
| 2 | Common Event / Detection | Source·UTC·참조, 4 Rule, 미관측 필드 추정 금지 |
| 3 | Incident 후보 및 Timeline | 실제 시간 정렬, Candidate와 확인된 침해 구분 |
| 4 | Attack Path 관계 목록 | Observed / Inferred와 Reason/Event 참조 |
| 5 | 정상/Noise 및 누락 근거 | 오탐·잘못된 연결 방지, 전체 후보 보류 |
| 6 | 평가 결과와 제한 | 실제 측정값·환경·실패/미검증 공개 |

현재 확실히 검증된 합성 시연은 #95의 8 Events / 5 Detections / 4 Reasons /
9 Nodes / 11 Edges다. 이를 합성 데이터라고 명시한다. #96의 RAW 형식
합성 입력은 독립 기능 시연이다. 실제 단일 Run의 전체 입력→UI 시연은
실측 및 통합 테스트 통과 후 별도 기록을 남긴다. 실측 실패 시 검증된
Recon-Web 범위와 합성 전체 결과를 각각 제시하고 전체 실측 성공을 주장하지 않는다.

## 5. 실측 실행 준비 — 후속 작업

[PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107) (`09911f4`, #106 기반)에서 평가 JSON schema 1.1을 추가해 DET-001–004, CORR-RECON-WEB, CORR-WEB-HOST, CORR-HOST-OUTBOUND, SCENARIO-B-COMPLETE를 각각 집계한다. 1.0 계약은 그대로 유지. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705124): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705074): success. #106 PG/Chromium 조회: Disposable PostgreSQL, Repository and FastAPI: success; Chromium browser + Vite + FastAPI + disposable PostgreSQL: success. 독립 Ground Truth와 판정 기회 목록이 필요하며 실측·정확도 수치·공용 DB 변경 없음. [실측 인수 및 실행 양식](../evaluation/scenario-b-lab-handoff.md). 기존 실제 평가 절차와 안전 경계를 유지하며 8개 평가 단위를 구분한다.
