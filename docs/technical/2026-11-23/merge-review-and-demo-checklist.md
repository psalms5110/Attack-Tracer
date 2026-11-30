# 2026-11-23 — PR 통합 순서 및 최종 시연 체크리스트

> **문서 통합 주석 (2026-11-25 KST):** [PR #80](https://github.com/psalms5110/2026-fall-semester-capstone/pull/80)의 [원본 문서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/c6f4c81c5e25accd94e4cbc8d416033d7f197b18/docs/progress/2026-11-23/merge-review-and-demo-checklist.md)를 보존한다. 해당 head의 [CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45161632214)는 성공했다. 구현 코드는 이 문서 반영으로 main에 병합되지 않는다. 아래 본문은 작성 당시의 계획·상태·실행 예시다. 당시의 병합 계획을 보존한다. 현재 순서는 [최신 통합 계획](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)을 우선한다.


상태: 리뷰·통합 계획 / **main 반영 및 실측 전체 시연 미완료**  
작성 범위: GitHub 현재 저장소와 2026-11-23 Draft PR #75~#79, Local Evidence 후속 PR

## 1. 병합 전제

`main`의 마지막 확인 HEAD는 `78b2adf84c5e` (2026-11-20). PR #75~#79는 모두 CI 검증 근거가 있으나 Draft로 남아 있다. CI 통과와 팀 리뷰 완료/최종 병합은 서로 다른 상태다.

권장 순서(담당자 검토 후 진행):

1. **#75 Detection→Backend 계약**: 독립 신규 테스트 파일이므로 먼저 리뷰. Production 코드 변경 없음.
2. **#77 Detection 평가 집계**: 별도 순수 계산 모듈·테스트. 실측 Precision·Recall 수치로 발표하지 않는지 확인.
3. **#78 Recon-Web 합성 DB/API round trip**: 일회용 PostgreSQL과 FastAPI 검사. `frontend/e2e/ci-events-browser.mjs` 수정이 #76의 동일 경로 수정과 겹친다.
4. **#76 Local Incident Detail/Timeline**: Frontend 담당자의 UI/API/데이터 모드 리뷰 후 병합. #78 이후의 중복 E2E 선택자를 확인해 재검증.
5. **#79 Local Attack Path**: 현재 #76 브랜치를 base로 두는 stacked PR. 반드시 #76 병합 후 #79의 base를 `main`으로 조정하고 새 CI 검증. Attack Path의 원문 label/relation 노출 위험을 Backend와 검토.
6. **Local Event/Evidence 후속 PR**: `main`에서 독립 생성. #76·#78과 `Header.jsx`, `routes.js`, `frontend/e2e/ci-events-browser.mjs`, `frontend/README.md`, `docs/frontend/screen-flow.md`를 겹쳐 변경한다. 앞선 병합 후 충돌을 해소하고 전체 CI·브라우저 회귀 테스트를 다시 실행할 것.

**주의:** 이 순서는 추천이며 코드 병합 또는 리뷰 승인을 의미하지 않는다. GitHub Actions의 SHA별 성공 기록을 재사용해 병합 후 CI 통과를 주장하지 않는다.

기존 Draft #13/#14/#20/#21도 별도 검토해야 한다. #14의 오래된 Nginx parser 경로는 현행 Backend 구현과 중복될 수 있으므로 무작정 병합하지 않는다. 유용한 Lab 검증·샘플 도구만 골라 반영할지 팀이 결정한다.

## 2. Kali 없이 가능한 검수

- 각 PR 변경 파일·데이터 스키마·보안 경계·코드 소유자 리뷰
- `main` 통합 브랜치에서 Detection 전체, Backend API/ingestion, Frontend test/lint/build 실행
- GitHub Actions의 전용 일회용 PostgreSQL ↔ FastAPI 및 Chromium E2E 결과를 HEAD SHA별 확인
- Local 모드 활성화 전 네트워크 요청이 없는지, API 오류가 Sample 데이터로 대체되지 않는지 확인
- 후보(`candidate`)와 확정된 침해, Observed와 Inferred가 화면에서 구분되는지 확인
- API 인증·권한 검증 없는 Evidence/Raw Event는 공용 접근 환경에 공개하지 않음

## 3. 실제 Lab 준비 후 시연 순서

| 단계 | 기대 확인 | 현재 검증 |
|---|---|---|
| 1. 실험 Run 경계·원본 해시·UTC·manifest | 같은 실행임을 독립 검토, 원본 비공개 보존 | Recon→Web 단일 Run 일부 검증 |
| 2. Recon | Suricata 관측·DET-001 및 관련 Event 참조 | 단일 Run 실측 검증 |
| 3. Web | Nginx/Suricata HTTP 관측·DET-002와 중복 관측 구분 | 단일 Run 실측 검증 |
| 4. Host | 실제 auditd 포맷 수집·Common Event Parser·검증된 Event | 통합 미완료 |
| 5. Outbound | Suricata 등 네트워크 근거 및 Run 연결 | 통합 미완료 |
| 6. Incident DB 저장 | 실측 Event/Detection/Reason 관계 저장·조회·중복 정책 | Recon→Web은 합성 CI 검증, 실측 DB 미검증 |
| 7. Timeline | 실측 저장 Event 참조, UTC 정렬 및 노이즈 제외 | 합성 DB/API/UI 검증 |
| 8. Attack Path | 관측 Edge와 추론 Edge의 Reason/Event 인용 | 합성 저장 Path 조회/UI 검증, 생성·실측 미검증 |
| 9. Evidence 조회 | Event ID→원본 위치·Sanitized Evidence 접근 통제·감사 | API 계약/정제 테스트, 사용자 권한 통제 미구현 |
| 10. 성능 평가 | Ground Truth 기반 TP/FP/TN/FN, Precision/Recall/F1 및 표본 수 | 도구 합성 검증, 실측 미측정 |

## 4. 시연 승인 기준

- 출발지/대상 연결은 같은 Run과 실제 관측 근거로 재검증하고, 결측·잡음·단절을 숨기지 않는다.
- 실측 DB에서 Event→Detection→Incident→Timeline→Attack Path→Evidence가 같은 ID를 참조한다.
- 단위 테스트 통과와 **실측 시연 통과**는 별도 표기한다.
- Raw Evidence, 계정·세션 정보, 개인 IP, 절대 경로, 원본 Cookie, 인증정보는 Git과 발표 산출물에 포함하지 않는다.
- 실제 공격 성공 여부는 로그만으로 추정하지 않으며, 공격의 시도·관측·추론을 명시적으로 구분한다.
- 시연 화면이 운영망에 노출될 경우 Evidence 접근 인증/권한, 로그 마스킹, 접근 감사부터 재검토한다.

## 5. 역할별 리뷰 및 의존성

| 역할 | 지금 확인할 내용 | 후속 실측 의존성 |
|---|---|---|
| Detection/Correlation | #75 #77 #78 결과 계약, 오탐/미탐 판정 단위 | 실측 Recon→Web Incident 저장, Host/Outbound 연관분석 |
| Backend/Data | DB/API 스키마·Evidence 권한 정책·Sidecar 보존 방식 | auditd Parser, 실제 Run 저장·재조회 |
| Frontend/Visualization | #76 #79 및 Evidence 메타데이터 후속 PR UI 상태·접근 경계 | 저장된 실제 Incident/Path/Evidence의 화면 검수 |
| Telemetry/Lab | #13/#20/#21 기존 Draft의 유효성 검토, 안전한 실험·증거 보존 | Host·Outbound·Noise 포함 단일 Run Ground Truth |

`README.md`의 예전 날짜 기반 60% 수치는 현재 작업 완료의 근거가 될 수 없다. 최종 병합 후 최신 HEAD와 실측 검증 상태를 함께 반영해 진행률을 다시 산정해야 한다.
