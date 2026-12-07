# v0.7 통합 개발 환경 — 후속 작업 진행 지침서

작성 기준: 2026-12-01 KST  
문서 상태: 팀 검토 및 일정 확정용 초안  
프로젝트: Incident Log Analysis & Attack Trace Platform

> main과 develop/v0.7에서 동일한 후속 지침서를 열람한다. 작성 기준의 통합 실행·검증 자료는 해당 개발 커밋에 연결한다. 실제 작업은 최신 승인된 develop 기준에서 수행하며 문서 반영은 기능 병합이나 현장 승인과 별개다.

> 2026-12-07 기능 통합 완료: #183 병합으로 main `439b98b`에 기능 기준이 반영되었다. 본 문서는 12월 1일 작성 당시의 역할별 계획이다. 실제 동일 Run 검증과 운영 승인은 완료되지 않았으며, 결과 및 남은 범위는 [최종 상태](../../history/project-status-2026-12-07.md)를 참고한다.

## 1. 문서 목적

기존 담당자별 진행 지침서와 2026-11-30 팀 작업 요청서를 바탕으로, 통합된 v0.7 환경에서 남은 개발·검증·시연 작업을 정의한다. 기존 지침서의 Phase 번호, 역할 분담, 데이터 계약과 검증 원칙은 유지한다. 이번 문서는 후속 작업에 적용하는 보충 지침이며, 기존 Phase의 미완료 검증을 완료로 변경하지 않는다.

최종 목표는 승인된 하나의 실제 Lab Run에서 확보한 원본 로그와 독립 관측 자료를 사용하여 정규화, Detection, Correlation, Incident Reconstruction, 저장, API 조회, Timeline/Attack Path 표시를 검증하고, 결과와 한계를 설명할 수 있도록 하는 것이다. 모든 이벤트가 반드시 하나의 Incident로 연결되어야 하는 것은 아니다.

## 2. 작성 당시 개발 기준과 완료 범위

| 구분 | 기준 | 확인된 상태 |
| --- | --- | --- |
| main | `1703545f2b28dfd5a0a17cde1bb7d77afb9d08bf` | 사용자 가이드 및 기존 공개 기록, 최종 기능 통합 대기 |
| develop/v0.7 | `e6310bb6277018a09815e9467a984818fbfee8ba` | PR #185, #186 병합; CI 4종 성공 |
| work/v07-detection | `078e2a6df137df7b4b92bc4d7b9e3d835fde1236` | PR #184 Draft; CI 3종 성공, 신규 Collector 코드는 공통 브랜치 미병합 |
| work/v07-frontend | `67351e3f93398e655bea539be351cb5a01b909dd` | Phase 11-1 및 Phase 12 변경 병합 |
| work/v07-backend | `001b75cb7f4d6aebb4c4455089db3b56a6459861` | 기존 공통 기준; 신규 담당 작업 기록 미확인 |
| work/v07-lab | `001b75cb7f4d6aebb4c4455089db3b56a6459861` | 기존 공통 기준; 신규 담당 작업 기록 미확인 |

위 표는 작성 시 조회된 GitHub 기준이다. 시작 시 실제 최신 SHA와 CI를 재확인한다. Backend/Lab의 미푸시 작업은 확인되지 않았으므로 담당자가 회의에서 실제 완료 범위를 갱신한다.

- 공통 기능: 정규화, DET-001~004, Incident 후보, PostgreSQL/FastAPI 및 UI는 합성 데이터 기반 통합 검증이 이루어졌다. Local Demo의 기준 수치는 Events 8, Detections 5, Incident Records 1, Rule 1/2/1/1, Reasons 4, Timeline 8, Path 9 Nodes/11 Edges이다. 실제 Run의 기대 건수로 사용하지 않는다.
- Detection: 격리 환경에서 프로세스·FD·Socket Cookie·Tuple·DNAT/SNAT의 기초 관측을 수행했다. 실제 프로젝트의 Decoder, Transport, Acquisition은 loopback direct/SNAT 실측 검증을 통과했다. Mixed Protocol, 이벤트 수명/손실, 통합 Collector 및 실제 동일 Run 연결은 미완료다.
- Frontend: Windows Local Demo, 분석 흐름 및 그래프 사용성 개선이 기록되고 병합되었다. 최신 공통 CI의 Chromium 테스트도 성공했다. 실제 로그 기반 Phase 11-2 및 전체 접근성·오류 UI 확인은 남아 있다.
- Backend: 기존 기능과 통합 CI는 성공했다. 신규 담당 업무인 API 접근 경계, 격리 DB 복구 및 최신 기준 측정의 완료 근거는 아직 미확인이다.
- Lab: 기존 서버·센서 점검 기록은 존재한다. 최근 별도 점검에서 Suricata 수집 인터페이스로 tailscale0만 확인되었으며 실제 Outbound 경로의 관측 여부는 미검증이다. 전체 동일 Run 원본과 독립 정답은 아직 확보되지 않았다.

CI 근거: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46583505221), [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46583505331), [PostgreSQL/FastAPI/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46583505239), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46583505412). Detection 별도 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46464864141)와 [PR #184](https://github.com/psalms5110/2026-fall-semester-capstone/pull/184)는 공통 CI와 구분한다.

## 3. 담당자별 후속 Phase

| 역할 / 담당 | 작업 브랜치 | 후속 지침 |
| --- | --- | --- |
| Detection / Correlation · L_kkkxn | work/v07-detection | [Phase 12~16](detection-correlation.md) |
| Backend / Data · somm3122 | work/v07-backend | [Phase 13~16](backend-data.md) |
| Frontend / Visualization · nagyeong-lee | work/v07-frontend | [Phase 13~15 및 11-2](frontend-visualization.md) |
| Telemetry / Lab · kimmi | work/v07-lab | [Phase 13~16](telemetry-lab.md) |

Phase 번호는 역할별 기존 지침서에 이어지는 제안 번호다. 아래 통합 Gate의 I0~I5는 팀 전체의 의존성 관리용이며, 기존 현장 G0~G6와 별개다. 동일 Phase 번호를 가진 서로 다른 담당자의 작업이 같은 업무라는 의미는 아니다.

## 4. 공통 개발 환경과 GitHub 협업

### 4.1 작업 시작 전

1. 현재 로컬 작업 트리, 브랜치, 미푸시 커밋을 확인한다. 필요하면 기존 변경을 안전하게 보존한다. 타인의 브랜치를 강제로 변경하지 않는다.
2. `git fetch origin` 후 `origin/develop/v0.7`의 SHA와 정확한 CI 결과를 확인한다. 기존 작업과 충돌 여부를 검토한 후 각 담당 브랜치에 공통 변경을 반영한다. Detection은 공통 대비 양쪽 13커밋, Backend/Lab은 15커밋 뒤에 있는 상태였으므로 특히 주의한다. Frontend는 병합 커밋 1개 뒤에 있었다.
3. 별도의 로컬 개발 공간에서 [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/demo/README.md)를 실행한다. Docker context가 개인 PC의 로컬 엔진인지, 동일 프로젝트 스택과 18080 포트 충돌이 없는지 먼저 확인한다. AWS·공유 DB·실제 Evidence 토큰은 필요하지 않다.
4. 코드 변경 전 기준 결과를 기록한다. 의존성, API/Schema, CI, 공통 컴포넌트 변경은 관련 담당자와 먼저 협의한다.

조회용 명령 예시:

```bash
git status --short
git branch --show-current
git fetch origin
git rev-parse origin/develop/v0.7
git log --oneline HEAD..origin/develop/v0.7
git log --oneline origin/develop/v0.7..HEAD
```

개인 PC의 새 clone에서만 Local Demo 안내서의 실행 절차를 적용한다. `git reset --hard`, force push, 임의 공용 DB 초기화는 사용하지 않는다.

### 4.2 작업 완료 후

- 본인 작업 브랜치 → `develop/v0.7` 대상으로 Draft PR을 생성하거나 기존 PR을 갱신한다. 팀 검토와 정확한 head CI 후 병합한다. main 직접 기능 반영은 하지 않는다.
- 한 PR에서 무엇을 수정했는지, 어떤 환경/SHA에서 무엇을 실행했는지, 실제 결과, 미검증 범위 및 다른 역할에 미치는 영향을 기록한다.
- [개발 일지 양식](../../progress/TEMPLATE.md)으로 기록하고 Index를 갱신한다. `docs/progress/YYYY-MM-DD/` 아래 역할별 기록을 작성한다. 실제 원본·비밀값·호스트/IP/계정 식별자·Ground Truth 파일은 저장소에 올리지 않는다.
- 상태 구분: Pending / In Progress / Implemented / Tested (Synthetic) / Tested (Isolated Real) / Tested (Same Run) / Merged / Blocked. 서로 다른 검증 범위를 한 단어 Completed로 혼동하지 않는다.

## 5. 팀 전체 통합 순서 및 Gate

| Gate | 주요 작업 | 책임 / 선행 조건 | 통과 기준 |
| --- | --- | --- | --- |
| I0 | 기준 동기화 | 전원 | 작업 보존, 최신 공통 SHA/CI 확인, 기존 합성 기능 회귀 없음 |
| I1 | 역할별 안전성·수집 준비 | Detection 12~14, Backend 13~14, Frontend 13~14, Lab 13~14 병행 | Collector 승인 범위, 센서 관측 및 인수 절차, 격리 DB/API 안전 경계, UI 오류 검증 자료 |
| I2 | 현장 실행 승인 | Lab 주도 + Detection, 전체 검토 | 현장 G0~G4 실제 실행 기준 충족, Run/capture 경계와 평가 기회 사전 고정; 승인 없으면 실행하지 않음 |
| I3 | 동일 Run 수집·독립 분석 | Lab 15~16 + Detection 15~16 | 원본/해시/독립 Witness/labels 검토, G5~G6 중 분석·평가 조건 충족, partial/complete 판단 및 replay |
| I4 | 저장·API·UI 인수 | Backend 16 + Frontend 11-2/15 + Detection | complete unblocked 후보 및 별도 격리 DB 승인, readback 일치, UI 실제 데이터 대조 |
| I5 | 최종 시연 및 제출 | 전원 | exact-head CI, 성능·평가·한계 기록, 재현 절차, 팀 승인 후 main 통합 결정 |

Backend 15의 합성 성능 측정과 Frontend의 수동 UI 검증은 I1과 병행할 수 있다. I2 이후에만 실제 Run을 진행하며, 각 현장 Gate의 세부 요건은 [현장 실행서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-runbook.md), [평가 체크시트](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-evaluation-checksheet.md), [Witness field gates](../../technical/2026-11-27/scenario-b-witness-field-gates.md)를 적용한다. 이 문서의 I0~I5는 현장 승인이나 완료를 대체하지 않는다.

## 6. 역할 간 인수 기준

| 제공 → 수신 | 인수 자료 | 확인 기준 |
| --- | --- | --- |
| Lab → Detection | 동일 Run 원본 export, 승인 범위, UTC 경계, 물리 참조, hash, 독립 관측 및 손실 기록 | 원본-정규화 대응 가능, 검토 독립성 유지 |
| Detection → Lab | Witness 요구사항, 입력 계약, 관측/누락 집계 | 예측 결과는 독립 labels 고정 전 노출하지 않음 |
| Detection → Backend | 분석 결과 및 참조 계약, complete/partial 판정, persistence plan | 승인된 complete/unblocked만 신규 DB insert 대상 |
| Backend → Frontend | 검증된 API 응답 계약, 필드 표시 경계, 오류/empty 처리 | 동일 Incident·Event ID 및 시간·관계 일치 |
| Frontend → Backend/Detection | 화면 불일치, Reason 링크 재현 조건, API 요청/응답 구조 | 안전한 합성 재현 또는 비공개 승인 자료로 원인 확인 |

## 7. 최종 평가 및 완료 조건

### 7.1 실제 평가

기존 8개 평가 대상(DET-001~004, CORR-RECON-WEB, CORR-WEB-HOST, CORR-HOST-OUTBOUND, SCENARIO-B-COMPLETE)에 대해 기회 단위와 독립 근거를 고정한다. 예측 결과를 보기 전에 평가자가 실제 labels를 확정한다. 대상별 TP/FP/TN/FN, excluded, unmatched, matched_excluded 및 분모를 기록한다. 기존 대조 계약에 따라 분모가 0이거나 미대응 예측으로 산출이 불가능한 값은 N/A로 남긴다. DET-002는 센서 Event 단위와 요청 단위를 구별한다. 서로 다른 Run을 합쳐 Incident를 구성하지 않는다.

성능은 합성/실측을 구분하고 정확한 SHA, OS·자원, 입력 건수, 동시성 및 반복 조건, 처리량, 지연, 실패율을 함께 기록한다. 임의의 목표 점수 또는 결과 수치를 기입하지 않는다.

### 7.2 완료 체크리스트

- [ ] 역할별 필수 P0 작업의 결과와 미해결 사항이 확인되었다.
- [ ] 실제 Run의 승인과 현장 Gate 결과가 기록되어 있다.
- [ ] 원본 로그·Witness·독립 평가 자료의 보존 및 검토가 확인되었다.
- [ ] 실제 분석과 replay, 정상/Noise 대조 결과가 기록되어 있다.
- [ ] 승인된 저장/조회 및 실제 UI 대조 결과가 기록되어 있다.
- [ ] 최종 정확한 커밋 CI 및 Local Demo가 통과했다.
- [ ] 설치·실행·종료, 사용자 가이드, 시연 순서 및 한계 문서가 최신화되었다.
- [ ] 팀 검토 후 최종 병합 여부가 승인되었다.

실제 관측이 불충분한 경우 partial/inconclusive를 그대로 남긴다. 전체 Collector 구현이 일정상 지연되면 기존 합성 Demo와 승인된 부분 실측을 명확히 구별해 시연하고, 부족한 연결을 만들어 완전한 실제 Incident로 표시하지 않는다. 제한된 결과로 제출하는 경우 전체 실측 완료가 아닌 범위 축소와 미완료 사항을 명시한다.

## 8. 회의에서 확정할 일정 및 진행표

| 작업 | 담당 | 예정일 | 실제 상태 / 기록 링크 |
| --- | --- | --- | --- |
| I0 공통 기준 동기화 | 전원 | 미정 | 미확인 |
| I1 역할별 P0 완료 검토 | 전원 | 미정 | 미확인 |
| I2 실제 Run 승인 및 실험 일정 | Lab + Detection | 미정 | 미확인 |
| I3 독립 자료 인수 / 분석 / 평가 | Lab + Detection | 미정 | 미확인 |
| I4 격리 DB 및 실제 UI | Backend + Frontend | 미정 | 미확인 |
| I5 최종 시연 / 제출 / 병합 | 전원 | 미정 | 미확인 |

회의에서 미푸시 작업, 장애 요인과 실제 제출 기한을 확인한 뒤 날짜를 채운다. 담당자별 지침의 P1은 P0 완료에 영향을 주지 않는 범위에서 진행한다. 신규 범위 확대는 팀 협의 후 반영한다.

## 참고 문서

- [기존 v0.7 팀 작업 요청서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/roles/v07-team-handoff-20261130.md)
- [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/demo/README.md)
- [Phase 11-1 Frontend 검증](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/progress/2026-12-01/local-demo-verification.md)
- [Phase 12 Frontend 개선](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/progress/2026-12-01/phase12-usability-improvements.md)
- [Detection 3.45~3.46 실측 기록 (별도 브랜치)](https://github.com/psalms5110/2026-fall-semester-capstone/blob/078e2a6df137df7b4b92bc4d7b9e3d835fde1236/docs/progress/2026-11-30/shared-frontend-local-integration.md)
- [실제 Run 인수 체크시트](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/evaluation/scenario-b-field-evaluation-checksheet.md)
- [API Contract](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e6310bb6277018a09815e9467a984818fbfee8ba/docs/specs/api-contract.md)
