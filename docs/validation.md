# Attack Tracer — Validation & Limitations

현재 구현·검증 범위의 기준 문서다. 과거 상태 보고서는 [Historical Records](history/README.md)에 보존하며 실제 변경 이력은 [Progress](progress/README.md), 상세 기술 근거는 [Technical Records](technical/README.md)를 따른다.

## 1. Implementation scope

| Area | Verified scope | Boundary |
| --- | --- | --- |
| Telemetry | Nginx, Suricata EVE, native auditd의 개별 관측 및 Common Event 정규화 | 실제 전체 연속 Run 아님 |
| Detection | DET-001~004 및 회귀 검증 | 규칙 일치와 공격 성공 판정은 다름 |
| Correlation | Incident 후보, Reason, Timeline, Attack Path 및 Evidence 참조 | 합성 전체 후보와 실제 Recon–Web 부분 관측; 전체 실측 인과관계 미검증 |
| Witness | 제한 process/socket/conntrack 진단, 고정 benign child 대조 | 일반 socket ownership, NAT, 수집 완전성 미검증 |
| Backend / Frontend | PostgreSQL 저장·조회, read-only FastAPI, React UI, 합성 E2E | 실제 운영 DB, 운영 인증·인가 및 배포 미검증 |

## 2. Verification results

2026-12-07 원본 기능 통합에서는 검증 후보와 최종 기능 트리의 동일성을 확인했다. 원본 #194 및 #183의 CI는 각 5/5 성공이다. AWS Witness 10/10, 수정 모듈 4/4, 제한 Host Outbound HTTP 200과 같은 flow_id는 실행자 보고에 근거한다. 정확한 기준, CI 및 세부 한계는 [기능 통합 기록](history/project-status-2026-12-07.md)에 보존한다.

이력 정제 후 검증 기준은 [정제된 main](https://github.com/psalms5110/Attack-Tracer/commit/04aa0759aea3955c36e90f00708ef37e7088b5f3)이다.

| Check | Result | Scope |
| --- | --- | --- |
| Detection / Correlation | 797/797 | Python unittest |
| Backend / Ingestion | 79/79 | live PostgreSQL 제외 |
| Lab | 31/31 | 오프라인 회귀 |
| JSON contract | 예제 5개 및 cross-reference PASS | 정적 검사 |
| BASE-001 | Nginx·Suricata HTTP 각 9건 일치 | 정상 요청 대응 |
| Frontend | lint 오류 0, 경고 3; build 성공 | 단위 테스트 수 미확인 |
| Local Demo | [PR #1](https://github.com/psalms5110/Attack-Tracer/pull/1) CI 성공 | 격리 합성 통합 |
| Repository security | 지정 Blob 43개 제거, 최종 raw Blob 2,248개 Gitleaks 검출 0 | 지정 검사 범위 |

Python 회귀 합계는 907개다. 로컬 결과는 작업자 출력 및 보고, 원격 트리와 신규 Local Demo CI는 GitHub 조회에 근거한다. 신규 저장소 전체 CI를 다시 실행한 것은 아니다. [보안 감사 및 이전 기록](progress/2026-12-07/shared-repository-security-and-migration.md).

## 3. Reproducible integration

[Integration Guide](integration-guide.md) 및 [Local Demo](../demo/README.md)를 참고한다. 독립 Compose는 실제 PostgreSQL/FastAPI/React를 사용하지만 입력과 검토 관계는 합성이다.

| Expected synthetic result | Value |
| --- | --- |
| Events / Detections / Incidents | 8 / 5 / 1 |
| DET-001 / 002 / 003 / 004 | 1 / 2 / 1 / 1 |
| Incident | Candidate, 4 Reasons |
| Timeline | 8 Events |
| Attack Path | 9 Nodes / 11 Edges |
| Evidence | metadata 조회; 미설정 Full Evidence 접근 차단 |

이는 특정 fixture의 계약이며 다른 데이터 또는 실제 공격의 성과가 아니다.

## 4. Limitations & future validation

- 실제 동일 Scenario B Run의 전체 request–process–socket–Flow 인과관계 및 독립 Ground Truth 미확보.
- 실측 Precision, Recall, F1 및 일반화 가능한 오탐·미탐 지표 N/A.
- 일반 socket ownership, operation-time identity, NAT·Flow 매핑 및 수집 완전성 미검증.
- 실제 운영 DB 인수, 사용자 인증·인가 및 운영 배포 미검증.
- 관측과 추론을 분리하며 없는 증거를 생성하거나 검증 Gate를 완화하지 않는다.

[Technical Design](scenario-b-technical-design.md) · [Evaluation](evaluation/detection-correlation-evaluation.md).
