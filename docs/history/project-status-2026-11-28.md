# Capstone 중간 개발 현황 및 통합 검증 보고서 — v0.6

> Historical record — 작성 당시의 개발·검증 근거다. 현재 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

2026-11-28 (KST) · 팀 내부 검토용 · 공식 진척률 및 병합 승인 기록 아님

## 1. 프로젝트 목표 및 현재 단계

침해사고 로그 분석 및 공격 추적 플랫폼(Incident Log Analysis & Attack Trace Platform)은 서로 다른 Web·Network·Host 보안 로그를 Common Event로 정규화하고, 규칙 기반 탐지와 증거 기반 상관분석을 통해 Incident 후보를 재구성하는 것을 목표로 한다. 분석 결과를 PostgreSQL에 저장하고 FastAPI 및 React를 통해 Event, Detection, Incident, Timeline, Attack Path를 확인한다.

현재는 Scenario B의 합성 통합 경로 구현 및 자동화 검증 이후 안정화 단계이다. v0.6에서는 기능 확대에 앞서 평가 입력 무결성, 규칙 경계 조건, 관계·증거 일관성, 독립 실측 준비를 우선한다. 실제 전체 Scenario B, 독립 Ground Truth, 공용 DB 및 팀 인수는 아직 완료되지 않았다.

## 2. 버전 및 검증 기준

| 구분 | 기준 | 확인 결과 |
| --- | --- | --- |
| main | `75a3382ca7e3db9b0001625a2a921ff3a826447d` | 조회 기준; 아래 후보의 기능 미병합 |
| v0.5 기능 기준 | [#158](https://github.com/psalms5110/2026-fall-semester-capstone/pull/158) `de23033532d7cc07fbfc69c6f267936d110c4190` | 3 workflows / 6 jobs success |
| v0.5 통합 검토 후보 | [#159](https://github.com/psalms5110/2026-fall-semester-capstone/pull/159) `113b4389719fd15e7976d8b82191d0123e8fe7bd` | 3 workflows / 6 jobs success |
| 설치 및 재현 | [#160](https://github.com/psalms5110/2026-fall-semester-capstone/pull/160) `92fad5d97d446f6f21718ebee9500b2558e7295c` | 3 workflows success |
| 시연 실행서 | [#161](https://github.com/psalms5110/2026-fall-semester-capstone/pull/161) `9c9fb353aba9e9759d75293f1bd6d9433ee86bad` | 조회 시 별도 PR workflow 실행 기록 없음; 리허설 미실행 |
| v0.6 기능 후속 | [#162](https://github.com/psalms5110/2026-fall-semester-capstone/pull/162) `db45d8253b642659a64cc814459719d74cec15db` | 2 workflows / 4 jobs success; Draft |

#162는 조회 당시 main 대비 ahead 76 / behind 0이다. 비교 기준은 위 SHA이며 이후 변경 시 다시 확인한다. #159 → #160 → #161 → #162는 누적 의존 관계이다. #159는 기존 main 대상 검토 후보로 유지하며 #162가 이를 자동 대체하거나 승인하는 것은 아니다. 이전 PR을 개별 병합·종료하지 않는다.

## 3. 구현 및 검증 현황

| 영역 | 확보한 기능 및 근거 | 남은 검증 |
| --- | --- | --- |
| Telemetry / Lab | Nginx·Suricata·auditd 부분 실제 관측, 합성 RAW 입력·정규화, capture/time gate | 승인된 실제 단일 Run, 수집 범위·누락·독립 witness |
| Detection | DET-001~004 계약·단위 테스트, DET-001 최적화 비교 | 실제 공격/정상 판정 기회, 경계 조건 추가 검토 |
| Correlation | Recon-Web·Web-Host·Host-Outbound, 검토된 연결 및 불완전 후보 보류 | 실제 동일 Run의 요청·프로세스·소켓·Flow 근거 |
| Incident / Attack Path | 저장 참조 및 Observed/Inferred 관계, 합성 후보 재구성 | 독립 실제 연계 검토, 실제 Incident 전체 검증 |
| Backend | 격리 PostgreSQL 저장·rollback·재조회 및 FastAPI 회귀 | 담당자 승인 DB, migration·복구·권한 |
| Frontend | 격리 API 연동 Chromium, 목록·상세·Timeline·Path | 수동 UI/접근성·담당자 검토, 실제 시연 |
| Evaluation | 독립 레이블 기반 8대상 평가, replay/다중 Run, Case ID 검증 통일 | 실제 labels·판정 기회 확보 및 정확도 측정 |

합성 fixture의 complete Incident는 7 Events / 4 Detections / 3 Reasons를 검증한다. RAW 입력은 8 normalized Events 및 전체 5 Detections이며 Incident membership과 구분한다. same-process mapping은 8, direct-child mapping은 9 normalized Events이다. 모든 수치는 해당 합성 fixture에 한정한다.

## 4. v0.6 Phase 01 — 평가 데이터 무결성

기존 직접 평가기 및 JSON 보고서에서는 경계 공백이나 NUL 문자가 있는 Case ID가 허용되었으나 CSV에서는 거부되었다. 동일 평가 기회가 오입력에 따라 중복 집계될 위험을 줄이기 위해 공통 검증 함수를 적용했다.

- 직접 평가기, JSON v1.0/v1.1(제외 행 포함), CSV에서 빈 ID·경계 공백·NUL 거부.
- 자동 trim/병합 없이 잘못된 입력을 거부. 정상 opaque ID, 대소문자 구분, 내부 공백 및 서로 다른 target의 ID 재사용 유지.
- 기존 지표 계산식, 출력 schema, provenance flag 유지. 이전에 허용된 잘못된 JSON/direct ID는 호환성 변경 대상이다.
- 실제 중복 집계 발생 또는 기존 실측 지표 왜곡이 확인되었다는 의미는 아니다. [상세 변경 기록](../technical/2026-11-28/evaluation-case-id-integrity.md).

### #162 정확한 head의 CI 결과

| 검증 | Job | 결과 |
| --- | --- | --- |
| [Detection/Incident contracts](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349886/job/140639401734) | 140639401734 | success |
| [PG/API performance](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349857/job/140639401865) | 140639401865 | success |
| [Disposable PostgreSQL / FastAPI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349857/job/140639402597) | 140639402597 | success |
| [Chromium / Vite / FastAPI / PostgreSQL](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46038349857/job/140639777325) | 140639777325 | success |

Detection job 로그에서 609 tests OK, Backend Incident 11 tests OK, shared contract 8 tests OK 및 신규 `test_case_id_integrity_across_input_formats ... ok`를 직접 확인했다. PostgreSQL 및 Chromium job의 단계별 성공도 확인했다. #162에서 별도 Frontend/Backend Quality workflow가 실행되었다고 주장하지 않는다. #159/#160의 성공 이력은 각 head의 결과로 유지한다. 로컬 독립 실행이나 실제 Lab 평가를 대신하지 않는다.

## 5. 성능 및 실측 근거

| 이전 paired 합성 측정 대상 | 기존 → 개선 P50 | 추가 정보 |
| --- | --- | --- |
| DET-001 밀집 단일 포트 2048 Flow | 360.900 → 18.658 ms | #154, 3 samples |
| Recon-Web 128×128 | 27.157 → 13.592 ms | #153 |
| Detection page 100 rows | 129.859 → 16.580 ms | #157, cursor 202 → 3 |
| Incident page 32 rows | 106.073 → 19.169 ms | #157, cursor 226 → 6 |
| Timeline 7 Events / 3 Reasons | 10.452 → 5.561 ms | #158, cursor 14 → 6 |

위 수치는 이전 동일 runner 내 paired 합성 결과이며 #162의 새 수치로 재명명하지 않는다. SQL cursor 실행 수는 실제 network round-trip 수가 아니다. 작은 입력에서의 회귀, 운영 동시성·실측 처리량·SLA 미검증 등 한계는 [성능 종합 보고서](../evaluation/scenario-b-synthetic-performance-summary.md) 및 [종합 검증 보고서](../evaluation/scenario-b-consolidated-validation-20261128.md)를 따른다.

실제 관측은 11/19 Recon-Web 단일 실행(7 Common Events, DET-001 1, DET-002 2, inferred 후보 1, Incident 0)과 11/26 별개 정상 probe(5 files/29 lines, 10 Events, 지원 밖 19, 수집/schema 오류 0, DET-003/004 각 1)로 구분한다. 서로 다른 실행을 합치지 않는다. 정상 probe의 규칙 일치는 침해 성공이 아니다. [Recon-Web 기록](../progress/2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md) · [정상 probe 기록](../technical/2026-11-26/scenario-b-real-probe-results.md).

실제 Precision / Recall / F1 / FPR은 독립 Ground Truth와 판정 기회가 확보되기 전까지 N/A이다.

## 6. 잔여 작업 및 승인 게이트

| 우선순위 | 작업 | 완료 조건 | 상태 |
| --- | --- | --- | --- |
| P0 | 최신 후보 및 팀 검토 | exact SHA, main 비교, 의존 PR 정리, 담당자 승인 | 자동 검증 일부 충족 / 승인 대기 |
| P0 | 현장 수집 및 독립 평가 | 승인된 단일 Run, operation-time witness, 독립 labels 및 replay | 보류 |
| P0 | DB/API 인수 | 격리 DB, migration·복구·권한, 동일 참조 재조회 | 대기 |
| P1 | DET-001~004 및 Correlation 경계 검토 | 재현 가능한 결함 및 회귀 테스트; 기존 계약 유지 | 제안 |
| P1 | Frontend 인수 및 리허설 | 승인 데이터로 UI 수동 검토, 동일 Incident 참조, 실패 대체안 | 대기 |
| P1 | 최종 제출 및 병합 | 팀 합의, 검증 범위·한계 명시, 승인된 병합/복구 결정 | 미승인 |

기존 G1–G7의 판정은 [종합 검증](../evaluation/scenario-b-consolidated-validation-20261128.md)을 따른다. 새 Phase 01 CI 성공은 G3–G7의 실측/담당자 승인 완료가 아니다. Lab, Backend, Frontend, Detection 담당 분담은 유지한다. 운영 인증/RBAC/audit/TLS 미완료이므로 공개 배포를 승인하지 않는다. 실제 증거·비밀값은 비공개 보존한다.

## 7. 팀 회의 및 다음 작업 인계

회의에서 확인할 사항: 최신 후보 선택, Lab 실측 가능 범위, 독립 레이블 검토자, 격리 시연 DB, 발표에서 합성/실측 구분, 역할별 인수 일정과 승인 여부. 실제 날짜나 담당자 승인값은 합의 후 기입한다.

- [기술 설계서](../scenario-b-technical-design.md)
- [설치·재현 가이드](reproduction-guide.md)
- [실제 Lab 실행서](../evaluation/scenario-b-field-runbook.md)
- [최종 시연 실행서](../evaluation/scenario-b-demo-runbook.md)
- [Release Readiness](release-readiness.md)
- [개발 이력](../progress/README.md)

본 중간 보고서는 확인된 기존 자료와 CI를 묶은 문서 스냅샷이다. 공식 진행률을 새로 산정하지 않으며, 기능 변경·신규 실험·팀 DB 접근·배포·main 병합을 수행한 기록이 아니다.
