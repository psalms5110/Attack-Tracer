# Project Status & Verification Baseline — 2026-11-25 (KST)

> Historical record — 작성 당시의 개발·검증 근거다. 현재 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

> 상태 보고 및 팀 검토용. 이 문서는 2026-11-25에 확인한 `main`과
> 별도 Draft PR의 검증 결과를 구분한다. 코드 병합, 배포 또는 신규 실험을
> 수행한 기록이 아니다.

## 2026-11-25 후속 통합 현황

#111 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113) (`fcbc8c7`, #111 기반)에 2–100개 독립 Run의 재실행 기반 평가와 대상별 혼동행렬 합산을 추가했다. 중복 Run/Event/raw_ref 및 합성·실측 자료 혼합을 거부하고 미대응 예측이 있는 Run이 포함되면 해당 대상의 합산 metrics를 보류한다. 신규 CI: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273832): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273949): in_progress. 실제 Lab 자료·정답·실측 성능 미확보. [Multi-Run 평가](../evaluation/scenario-b-multi-run-evaluation.md). main의 #112 Incident Contract Mapper 및 테스트는 별도 팀 변경으로 유지한다.


#110 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111) (`4c74f7f`, #110 기반)에 독립 레이블과 재실행 검증된 Event 기회별 예측을 정확히 대조하는 8개 대상 평가 기능을 추가했다. 미대응 출력이 있는 대상의 metrics는 보류한다. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151515): queued; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151548): success. 실제 Ground Truth·실측·정확도는 미확보. [예측 대조 평가](../evaluation/scenario-b-prediction-matching.md).


#108 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #110](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110) (`b6a680b`, #108 기반)에 저장된 분석 결과 전체의 재실행 비교와 비공개 snapshot receipt 기능을 추가했다. 새 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357370): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357270): in_progress. 원본 로그 진위·외부 검토 인증·실측·공용 DB 적용은 별도이며 수행하지 않았다. [분석 재실행 검증](../evaluation/scenario-b-replay-receipt.md).


#107 Detection 및 PostgreSQL/API/Chromium CI 최종 성공. [PR #108](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108) (`ebeff79`, #107 기반)에 검토된 13열 CSV를 1.1 평가 집계에 직접 연결하는 CLI를 추가했다. explicit boolean, 검토 문맥, 제외 사유와 중복·형식 검증; 원본 행/Case ID 비출력. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076539): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076718): success. 실제 레이블·실측 결과 미확보. 기존 Lab 자료는 [재사용 검토](../evaluation/lab-dataset-reuse-review.md) 참조.


[PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107) (`09911f4`, #106 기반)에서 평가 JSON schema 1.1을 추가해 DET-001–004, CORR-RECON-WEB, CORR-WEB-HOST, CORR-HOST-OUTBOUND, SCENARIO-B-COMPLETE를 각각 집계한다. 1.0 계약은 그대로 유지. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705124): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705074): success. #106 PG/Chromium 조회: Disposable PostgreSQL, Repository and FastAPI: success; Chromium browser + Vite + FastAPI + disposable PostgreSQL: success. 독립 Ground Truth와 판정 기회 목록이 필요하며 실측·정확도 수치·공용 DB 변경 없음. [실측 실행 및 자료 준비](../evaluation/scenario-b-lab-handoff.md).


최신 단일 팀 검토 후보: [PR #106](https://github.com/psalms5110/2026-fall-semester-capstone/pull/106) (`a07c7d4`, base `b35dc85`). #99–105의 기능 파일 67개를 #105 head `a5e13a1`와 동일한 blob으로 통합하고 main에서 변경된 Markdown 24개를 보존했다. #105 Quality 및 PostgreSQL/API/Chromium 최종 성공, #104 Detection CI 성공( #105는 test-only 변경으로 별도 Detection 실행 없음). #106 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180672): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180665): success; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619180549): success. 기능 main 병합·실측·팀 DB 적용은 미수행. 이전 PR은 독립 병합하지 않고 팀 합의 전까지 기록으로 보존한다. Dashboard 개선은 Frontend 담당자의 별도 작업으로 유지한다. [인수 체크리스트](scenario-b-final-review.md).


#104 head 8d8fb7a의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) 모두 성공. [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) (`a5e13a1`)에서 기존 9개 테이블에 seed를 저장한 뒤 실제 001 SQL migration을 적용하는 CI fixture를 추가했다. 모든 기존 행 및 9개 API 응답의 전후 동일성, 신규 제약 조건·반복 적용 거부, 기존 저장/재사용 회귀를 검사한다. Chromium은 새 DB 생성 경로 유지. 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. 실제 팀 DB 적용 및 기능 병합은 미수행.


#103 수정 head 75bab02의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308) 모두 성공. [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) (`8d8fb7a`)에 기존 Event/Detection의 opt-in 검증 기반 재사용을 추가했다. 기존 데이터의 모든 저장 필드와 Detection membership이 일치할 때만 재사용하고 불일치 시 전체 rollback한다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. 실제 DB/실측 및 기능 병합은 미수행.


#102 수정 head 6f65f95의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580) 모두 성공. [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) (`75bab02`)에는 전체 Scenario B의 canonical/storage Reason binding을 10번째 테이블에 저장하는 기능을 추가했다. 새 CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. 기존 DB 마이그레이션 미적용·실제 Lab 미검증·기능 미병합.


#101 head a427a4e의 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393) 모두 성공. [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102) (`83585d9`)에 검토된 전체 후보의 Event·Detection·Incident·Reason·Attack Path 일괄 저장을 단일 트랜잭션으로 구현했다. 새 CI 조회: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888): in_progress; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191642): success. 기존 ID 충돌은 전체 rollback, 자동 재사용/덮어쓰기 없음. 기능 미병합 및 실제 Lab/DB 미실행. [개발 기록](../technical/2026-11-25/scenario-b-atomic-persistence.md).

#100 head 21894d6의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393124), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393033), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45590393034) 모두 성공. [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101) (a427a4e)에 검토된 JSONL → DET-001~004 → Scenario B → Attack Path/Storage Handoff 오프라인 실행 경로를 추가했다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293): success. 기능 미병합, DB 쓰기 및 실제 Lab 실측 없음. [개발 기록](../technical/2026-11-25/scenario-b-offline-runner.md).

[PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) `a6c968a`의 Detection ([CI 45588490368](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490368)), Quality ([CI 45588490359](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490359)), PostgreSQL/API/Chromium ([CI 45588490315](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45588490315)) 모두 성공. main의 후속 변경은 문서 8개뿐임을 확인했다. PR은 Ready for review로 전환했으며 팀 승인·기능 병합은 미완료다. [PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100) `21894d6`에는 선택적 RAW auditd 수집 CLI 및 JSONL→DET-003 테스트를 추가했다. 신규 CI 결과 및 실제 RAW/전체 실측은 미확인이다.


초기 스냅샷(4b2ff58)은 아래 이력으로 유지한다. 최신 코드 기준선은 main `cc14cb1`이다. Backend 담당자가 `dfa5688`에서 임시 Evidence Gate 및 metadata API를 구현했고 로컬 테스트 126 passed / 28 skipped를 기록했다. main 통합 CI [CI 45516564645](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45516564645) 성공은 이전 `1dacd74` 기준이며 Evidence 변경 이후의 전체 검증 성공을 뜻하지 않는다.

[PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99)의 head `a6c968a68ef0e20d8947d1fa9558fd0658157135`에는 #95/#96/#77/#75 및 #82의 Local Event UI/테스트를 결합했다. main의 Evidence 구현을 보존했고 Timeline 정렬·Evidence 테스트를 조정했다. 해당 후보는 기능 미병합 상태이며 CI와 팀 리뷰를 거쳐야 한다.

[이번 개발 기록](../technical/2026-11-25/team-scenario-b-release-candidate.md).

## 1. 기준선과 현재 판단 (초기 스냅샷)

| 구분 | 기준 |
| --- | --- |
| main | `4b2ff58f580b67c7819ae34ad2ef406e1054fb55` (#83) |
| Full Scenario B 통합 Draft | [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) · `6444614f31a077df3517b180c6f01eb20555459e` |
| RAW auditd 독립 Draft | [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) · `6a751035ba7dbe85177645d66bfe61c79a14f85e` |
| 기존 공식 진행률 | 2026-11-15 README 잠정 약 60%; 신규 공식 산정 아님 |
| 개발 검토 추정 | Draft 포함 핵심 기능 약 90%, 전체 MVP 약 80–85%, 제출 준비 약 70–75% |

마지막 행은 정량 측정치가 아닌 작업 범위 기반의 잠정 판단이다.
진척률은 CI 통과율·개인 기여도·공격 성공 확률이 아니다. 담당별 공식
수치와 팀 합의는 통합 리뷰 이후 갱신한다. 핵심 판단은 합성 데이터의
분석→저장→조회→브라우저 연결이 검증되었으나 원본 로그 전체 처리,
실측 증거 연결, 정책 합의 및 병합이 남아 있다는 것이다.

상태 용어: **main 구현**, **Draft 구현/CI 검증**, **실측 검증**,
**미검증/제안**은 서로 다른 상태다. 실측과 CI를 혼합하여 완료로 집계하지 않는다.

## 2. 영역별 기능 및 검증

| 영역 | main 및 실측 기록 | 추가 Draft 검증 | 남은 핵심 항목 |
| --- | --- | --- | --- |
| Telemetry / Lab | AWS 격리 환경, Nginx/Suricata, auditd 기본 수집, BASE-001 및 개별 시험, 단일 RECON-WEB 후보 검증 | RAW auditd 입력 계약 [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) | 실제 RAW·서비스 EUID·요청/프로세스/소켓/Flow 대응, 단일 Run 전체 Ground Truth |
| Backend / Data | Common Event, 파일 CLI, PostgreSQL Repository, 읽기 API, Event 조회·필터 E2E | Reason membership [#85](https://github.com/psalms5110/2026-fall-semester-capstone/pull/85), 전체 결과 저장/롤백·Timeline 수정 [#94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94), auditd [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) | CLI 오케스트레이션, 통합 저장 원자성, Provenance 영속화, 접근 정책 |
| Detection / Correlation | DET-001/002, Recon-Web 후보 및 실측 검증, 부분 Incident | DET-003/004 [#87](https://github.com/psalms5110/2026-fall-semester-capstone/pull/87) [#88](https://github.com/psalms5110/2026-fall-semester-capstone/pull/88), Web-Host/Host-Outbound [#89](https://github.com/psalms5110/2026-fall-semester-capstone/pull/89) [#90](https://github.com/psalms5110/2026-fall-semester-capstone/pull/90), 전체 후보/Path [#91](https://github.com/psalms5110/2026-fall-semester-capstone/pull/91) [#92](https://github.com/psalms5110/2026-fall-semester-capstone/pull/92), ID 인계 [#93](https://github.com/psalms5110/2026-fall-semester-capstone/pull/93) | 실제 Host/Outbound 검증, 평가, 병합 |
| Frontend / Visualization | Mock 라우팅, 선택적 Event/Detection/Incident/Timeline API | Local 상세·Path 관계 목록, 전체 합성 브라우저 [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95), 별도 Evidence 보호 [#82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) | Live 상세 drill-down, 보안 통합, 실제 Lab 데이터 데모 |
| 공통 E2E | Event 및 부분 WEB-001 검증 기록 | 합성 4단계 Detection→Incident→PostgreSQL→FastAPI→Chromium | 원본부터 단일 실행 자동화, 보안·실측·릴리스 검증 |

## 3. 분석 파이프라인

```mermaid
flowchart TD
    A["Nginx / Suricata / auditd RAW"] --> B["Parser + Common Event"]
    B --> C["DET-001 / 002 / 003 / 004"]
    C --> D["Verified Run + reviewed relation gates"]
    D --> E["Incident Candidate + Attack Path"]
    E --> F["Storage handoff + scoped Reason IDs"]
    F --> G["PostgreSQL → FastAPI → React"]
    E -. "Canonical provenance / binding: not persisted" .-> H["Separate review records"]
```

위는 목표 흐름과 Draft 구성의 관계를 설명한다. #95는 정규화된 합성
Event부터 실제 브라우저까지 검증했고 #96은 RAW 형식 합성 auditd 입력부터
DET-003까지 독립 검증했다. 두 PR의 코드가 하나의 브랜치에서 RAW→UI까지
통합 검증됐다는 의미는 아니다.

| Rule | 구현 범위 | 제한 |
| --- | --- | --- |
| DET-001 | Suricata TCP 4개 고유 목적지 포트/60초 | 후보; 실측 RECON 및 RECON-WEB 검증 범위 |
| DET-002 | DVWA SQLi GET id 인용부호 관측 | 일반 SQLi/POST 전체 탐지 아님 |
| DET-003 | 검토된 비루트 서비스 EUID의 성공한 지정 셸 실행 | 정상 실행 가능, 웹 요청 인과 미확정 |
| DET-004 | 검토된 출발/목적 IP·프로토콜·포트 Flow | 통신 성공·C2·유출 증명 아님 |

Recon-Web은 검토된 동일 Run과 네트워크/시간 관계, Web-Host는 요청-프로세스
검토, Host-Outbound는 프로세스-소켓-Flow 검토를 요구한다. 후자 두 단계의
기본 60초 창과 유일 연결 정책은 초기 제안이다. Snapshot hash 및 Manifest는
무결성 검사·외부 검토 주장이지 독립적 인증이 아니다. 전체 후보는 세 관계의
Web/Host 공통 ID를 정확히 연결하고 전체 Run의 지원 Rule을 재실행한다.
후보의 severity/confidence는 미산정이며 침해 성공으로 표현하지 않는다.

## 4. 확인된 결과

### 실측/팀 기록 (main)

| 실험 | 결과 | 근거 및 제한 |
| --- | --- | --- |
| BASE-001 | 정상 HTTP 9건, Nginx 9 + Suricata 9 | 소규모 정상 표본 |
| WEB-001 | Event 6건, Detection 2건, Incident 후보 1건의 DB/API 검증 | [11/17 기록](../progress/2026-11-17/detection-correlation-web001-result-api-integration.md); 복수 관측은 별개 공격 수가 아님 |
| RECON-001 | Event 6건, DET-001 후보 1건 | [11/18 기록](../progress/2026-11-18/detection-correlation-recon001-real-evidence-validation.md) |
| 단일 RECON-WEB | Event 7건, Detection 3건, Correlation 후보 1건, Incident 0건 | [11/19 기록](../progress/2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md); Operator 검토, Host/Outbound 제외 |

팀 Backend의 [11/24 성능 기록](../progress/2026-11-24/backend-data-phase12-data-quality-performance.md)은
BASE-001 18건에서 오류·스키마 위반·ID 중복 0건, Ingestion 평균 1,248.20 events/sec,
Ingestion→Incident 평균 1,199.30 events/sec, 순차 PostgreSQL Event 쓰기 613.97 events/sec,
Backend 회귀 131 passed / 11 skipped를 보고한다. 각각 별도 측정 범위이며
전체 Scenario B 실측 처리량이나 실제 운영 성능을 뜻하지 않는다.

### 합성 통합 CI (Draft)

| PR / 정확한 head | 실행 결과 | 범위 |
| --- | --- | --- |
| [#94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94) · bbf53f7 | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45419645244), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45419645241), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45419645275) 성공 | 부분/전체 후보 공존, PK 충돌 및 롤백, 참조 검증, UTC 정렬, 조회, 중복 거부 |
| [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) · 6444614 | [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427638332), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427638459) 성공 | 기존 Mock/Recon-Web 회귀 및 Full Scenario B 브라우저 스텝 성공 |
| [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) · 6a75103 | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427943112), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427942813), [PG/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427942524) 성공 | 독립 RAW auditd 합성 테스트 12개 포함, 기존 회귀 |

#95 합성 전체 후보: Event 8건, Detection 5건(4 Rule), Reason 4건(동일 HTTP
복수 관측 포함), Node 9개, Edge 11개(Observed 8 / Inferred 3). 부분 후보는
Event 6 / Detection 3 / Reason 2로 보존된다. 테스트 fixture의 수치로,
공격 횟수나 실측 통계가 아니다. UI는 관계 목록이며 그래프 캔버스가 아니다.

#94 최초 실패는 소수점 UTC 문자열 정렬, #95 최초 실패는 Detection timestamp
표현 차이에 대한 비교였다. 수정 후 각각 위 CI가 성공했다. 실패 이력을
삭제하거나 초기 실행을 성공으로 바꾸지 않는다.

## 5. 최종 인수 조건

- [ ] 중복 Draft를 정리한 단일 통합 브랜치에서 모든 회귀 검증
- [ ] auditd 실제 RAW 입력과 서비스 계정 매핑 검토, 수집 CLI 통합
- [ ] 단일 연속 Run의 원본 보존 및 단계별 독립 Ground Truth
- [ ] 관측/추론 구분, 누락/모호 관계의 후보 생성 거부
- [ ] 실제 Run 결과의 DB/API/UI 조회 및 증거 역추적
- [ ] 접근 제어, 저장 실패 복구, 원본-저장 Reason 대응 보존
- [ ] 실제 평가 결과·한계·재현 절차·설치 안내 확인
- [ ] 팀 리뷰, main 병합, 제출 기준 commit/tag 확정

상세: [통합 및 릴리스 계획](release-readiness.md) /
[실측 평가 및 데모 계획](evaluation-and-demo-plan.md).


### 2026-11-25 — 원자적 저장 회귀 수정

#102 최초 head `83585d9`의 Detection 단위 테스트 427개는 통과했으나 Repository 회귀에서 기존 잘못된 Incident 입력을 DB 연결 전에 거부하는 동작이 깨졌다 ([실패 기록](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888)). 최초 PG/API job은 성공했으며 새 원자적 저장·rollback 테스트를 포함했다 ([실행](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651)). 수정 head `6f65f95`에서는 입력 준비/검증과 connection-bound INSERT를 분리하여 공개 save의 사전 검증을 복구하고 2개 회귀 테스트를 추가했다. 변경 범위 8개 파일 (+382/-128). 수정 head CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580): pending; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600): in_progress. 기능 미병합.
