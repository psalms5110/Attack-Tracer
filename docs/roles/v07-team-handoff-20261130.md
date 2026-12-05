# v0.7 팀 작업 요청서 및 공통 개발 기준

2026-11-30 KST · 팀장 검토 및 신규 CI 확인 후 적용

## 1. 목적과 시작 조건

최신 기능 후보 #181 (20ae3d4f0b5834bc4a53e8ecf932940e026f8b55)의 기능 코드와 main (e5ace5e51c79d9565bc8417c0dc6f1d0f87bee12)의 공개 개발 기록을 통합했다. 공통 개발 브랜치 `develop/v0.7`의 merge commit `abeb740e06b8ad9d5618018977c866f31c4911f1`에서 main 독립 변경 100개 문서 일치 및 #181의 비-Markdown 파일 전체 동일성을 확인했다. 기존 #181 CI 4종 성공과 새 공통 head CI를 구분한다. 팀장이 공지한 검증된 정확한 SHA에서 시작한다. 현재 실제 전체 Scenario B 및 운영 인가는 미완료다.

| 담당 | 작업 브랜치 | PR 대상 |
| --- | --- | --- |
| Detection / Correlation (L_kkkxn) | work/v07-detection | develop/v0.7 |
| Backend / Data (somm3122) | work/v07-backend | develop/v0.7 |
| Frontend / Visualization (nagyeong-lee) | work/v07-frontend | develop/v0.7 |
| Telemetry / Lab (kimmi) | work/v07-lab | develop/v0.7 |

브랜치는 팀장 공지 시점의 공통 기준에서 준비한다. 이전 브랜치·Draft PR은 보존하며 별도로 main에 병합하지 않는다. 기존 미커밋 작업은 담당자별로 보존하고 필요시 변경을 검토한 후 새 작업 브랜치에 반영한다. 공통 브랜치에 직접 push하거나 force push하지 않는다. 브랜치 생성은 접근 권한을 별도로 제한하는 기능이 아니다.

## 2. 공통 작업 방법

1. [Local Demo](../../demo/README.md)를 따라 개인 PC에서 합성 DB/API/UI를 실행한다. AWS 또는 공유 DB 비밀번호가 필요하지 않다.
2. 기존 clone을 변경하기보다 새 clone을 사용한다. `git status --short` 및 `git rev-parse HEAD`로 상태를 확인하고, 팀장 공지 SHA와 본인 브랜치 기준이 일치하는지 확인한다.
3. 본인 브랜치에서 작업하며 API/Schema/공통 컴포넌트/CI/DB 설정 변경이 필요하면 관련 담당자와 사전 협의한다. 기능별 작은 commit, 회귀 테스트 및 Draft PR을 사용한다.
4. PR 본문에 변경 이유, 실제 실행한 테스트 및 결과, 미검증 범위, 영향 및 관련 개발 기록을 남긴다. PR 대상은 develop/v0.7이다. 팀 검토와 CI 후 통합한다.
5. 개발 일지는 [기존 기록 양식](../progress/TEMPLATE.md)을 사용하며 실제 원본 로그, 토큰, IP/계정 등 민감한 정보는 커밋하지 않는다. 운영 DB·AWS 설정·권한 변경은 별도 승인 대상이다.

## 3. Detection / Correlation — L_kkkxn

목표: 실제 로그 사이의 연결을 독립적인 관측 근거로 검증하고, 전체 Incident 분석의 신뢰성을 확인한다.

| 우선 | 작업 | 완료 기준 |
| --- | --- | --- |
| P0 | Witness Collector 구현 | bounded operation-time 수집, process identity/clock/FD/cookie/tuple 검증, 손실·경쟁 시 중단 및 원본 보존 |
| P0 | 실제 connect Cookie 및 NAT/Flow 대응 | 단일 승인 환경에서 동일 Run의 독립 증거와 방향·namespace·변환 대응 확인 |
| P0 | 실제 Scenario B 인수/분석 | Lab 독립 검토와 동일 Run 원본 확보 후 기존 분석·replay 계약 검증 |
| P1 | 평가 | 예측 열람 전 독립 labels 고정, 8개 대상별 TP/FP/TN/FN 및 제외·미대응 기록; 지표 산출 불가 시 N/A |
| P1 | Lifecycle 및 부정 사례 | fork/exec/exit, FD 재사용/복제/실패/경쟁/손실 및 false correlation에 대한 제한적 회귀 확장 |

개별 benign probe의 성공은 전체 Collector 검증이 아니다. 실제 DB 저장은 별도 승인 후 Backend와 협업한다. 산출물: 수집기·테스트·실측 집계 및 한계 기록. [기존 역할 지침](detection-correlation-guide.md), [현장 실행서](../evaluation/scenario-b-field-runbook.md), [평가 체크시트](../evaluation/scenario-b-field-evaluation-checksheet.md).

## 4. Backend / Data — somm3122

목표: 데이터가 누락·중복되지 않고 안전하게 저장 및 조회되는지 검증한다. 기존 Rule/Severity 통계, 필터, 표시 API는 이미 구현되어 있으므로 재개발하지 않는다.

| 우선 | 작업 | 완료 기준 |
| --- | --- | --- |
| P0 | API 응답 보안 검토 | 기존 목록/상세/Timeline/Path/Metadata/Full Evidence별 필드 및 접근 경계 표 작성, 합성 민감값으로 노출·오류·캐시 테스트; 수정 필요 시 API 계약과 Frontend 영향 명시 |
| P0 | DB 인수 및 무결성 | 격리 PostgreSQL에서 기존 migration/atomic rollback/참조/중복 계약 재검증, backup/restore 절차 및 결과 기록; 팀 DB 적용 금지 |
| P1 | 성능·데이터 품질 | 기존 benchmark 재사용, 최신 head·데이터 건수·환경·동시성 조건·처리량/응답 지연·실패율 기록, 비정상 로그 및 입력 경계 회귀 |
| P1 | 계약 최신화 | 실제 응답과 API 문서 대조, 변경은 Frontend와 협의; 실제 Run 인수 절차 준비 |

임시 공유 Evidence 토큰은 운영 인증/RBAC가 아니다. 현재 폐쇄형 MVP의 최소 접근 경계와 응답 최소화를 우선하며, 전면 인증 체계나 공개 배포는 별도 합의한다. 산출물: API 검토표, 회귀 테스트, 격리 DB 검증 및 측정 결과. [기존 역할 지침](backend-data-guide.md), [API Contract](../specs/api-contract.md).

## 5. Frontend / Visualization — nagyeong-lee

목표: 분석 결과를 이해하기 쉬운 화면으로 제공하고 기존 기능을 실제 사용자 관점에서 검증한다. 기존 통계 API와 Local 모드, 그래프, 필터는 구현되어 있다.

| 우선 | 작업 | 완료 기준 |
| --- | --- | --- |
| P0 | 개인 PC Local Demo | OS/정확한 SHA/기동 결과 및 Dashboard 8 Events·5 Detections·1 Incident, Rule 1/2/1/1, DET-002 필터 2건, Reasons 4, Timeline 8, Path 9 Nodes/11 Edges 확인 |
| P0 | 분석 화면 연결 | Incident→Detection/Event→Evidence Metadata, 필터 초기화/새로고침/모드 유지, 오류·빈 데이터·Retry 검증; Local 실패를 Sample로 숨기지 않음 |
| P1 | Dashboard·Timeline·Attack Path 개선 | 기존 디자인 유지, 가독성·겹침·선택·zoom·키보드 및 다양한 해상도 검증; 저장 방향 및 시간 순서 유지, Observed/Inferred 구분, 60 nodes/120 edges 제한과 목록 대체 유지 |
| P1 | 코드 품질 및 시연 | npm test/lint/build 결과, 기존 경고 확인 및 안전한 수정, 변경 전후 화면·시연 순서 기록 |

실제 원문 및 자유 텍스트를 임의 표시하거나 API 데이터를 임의 변환하여 새로운 인과관계를 만들지 않는다. API 변경은 Backend와 협의한다. 산출물: 실행 체크리스트, UI 변경 코드, 회귀 테스트 및 화면 자료. [기존 역할 지침](frontend-visualization-guide.md), [Local Demo](../../demo/README.md).

## 6. Telemetry / Lab — kimmi

목표: 실제 실험 증거를 같은 Run 기준으로 독립적으로 확보하고 검토한다. Kali가 필요한 작업은 Detection 담당자가 지원한다.

| 우선 | 작업 | 완료 기준 |
| --- | --- | --- |
| P0 | 환경 및 센서 준비 | NTP·서비스·회전·손실·로그 갱신, 센서 인터페이스/관측 방향/컨테이너 구획 확인; 변경 필요 시 승인 요청 |
| P0 | 원본 인수 준비 | Run ID·UTC 경계·별도 capture-end, Nginx/EVE/RAW auditd 원본·물리 참조·해시·누락/회전 기록을 비공개 저장하는 절차 준비 |
| P0 | 독립 평가 준비 | 정상/Noise·양성/음성 기회·독립 근거 사전 정의, 결과 확인 전 정답 고정, 불충분한 자료는 제외 또는 inconclusive 처리 |
| P1 | 실제 Run 협업 | Collector 준비 및 승인 이후 동일 Run 원본·Witness·Web–Host/Host–Outbound 교차 검토, 해시·건수·한계·승인 여부 인수 |

실제 Run 전 review.json을 승인 상태로 만들거나 과거 Run을 합쳐 하나의 Incident로 만들지 않는다. 원본, labels 및 식별자는 Git 외부에 보존한다. 산출물: 센서 점검표, 빈 인수 양식, 독립 검토 기록 및 승인된 집계. [기존 역할 지침](telemetry-lab-guide.md), [현장 실행서](../evaluation/scenario-b-field-runbook.md), [평가 체크시트](../evaluation/scenario-b-field-evaluation-checksheet.md).

## 7. 통합 완료 기준

역할별 작업은 병행 가능하나 실제 Run과 DB 쓰기는 승인·증거·독립 검토가 선행되어야 한다. 공통 브랜치의 정확한 head CI, 각 담당자 검토, 개인 PC 시연, 전체 실제 Run과 평가 범위를 구분한다. 팀 승인 전 main에 기능을 병합하지 않는다. 미검증은 미검증으로 남긴다.
