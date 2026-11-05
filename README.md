# Incident Log Analysis & Attack Trace Platform

침해사고 로그 분석 및 공격 추적 플랫폼

> 2026 Fall Semester Capstone Design · 4인 팀 프로젝트  
> 현재 단계: 공용 Lab 및 개별 실험·정규화·PostgreSQL Repository·DET-002/초기 Correlation 구현 / 통합 API·Incident 재구성은 미완료  
> README 기준일: 2026-11-04 (KST)

## Overview

실제 침해사고의 흔적은 하나의 로그에 모두 기록되지 않는다. 네트워크 정찰은 IDS 로그에, 웹 공격 시도는 웹 서버 로그에, 프로세스 실행은 호스트 로그에 각각 남을 수 있다. 개별 로그만 조회하면 서로 연관된 행동을 하나의 공격 흐름으로 파악하기 어렵다.

본 프로젝트는 서로 다른 보안 로그를 공통 이벤트 구조로 정규화하고, 규칙 기반 탐지(Rule-based Detection)와 이벤트 연관 분석(Event Correlation)을 통해 침해사고(Incident)를 재구성하는 플랫폼을 개발한다. 분석 결과는 공격 타임라인(Attack Timeline), 추정 공격 경로(Reconstructed Attack Path), 관련 원본 증거(Evidence) 형태로 제공하는 것을 목표로 한다.

```text
Nginx / Suricata / auditd / Linux Logs
                  │
                  ▼
       Collection & Parsing
                  │
                  ▼
             Normalization
                  │
                  ▼
         Event Storage (DB)
                  │
                  ▼
        Rule-based Detection
                  │
                  ▼
          Event Correlation
                  │
                  ▼
        Incident Reconstruction
                  │
                  ▼
     FastAPI → React Visualization
              ├─ Event / Evidence Viewer
              ├─ Detection / Incident Detail
              ├─ Attack Timeline
              └─ Reconstructed Attack Path
```

핵심 원칙은 관측된 사실(Observed)과 분석으로 추론한 관계(Inferred)를 구분하는 것이다. 단순히 IP나 시간이 같다는 이유만으로 공격의 인과관계를 확정하지 않으며, 탐지 규칙과 연관 분석 근거(`correlation_reason`), 신뢰 수준(`confidence`), 원본 증거 참조를 추적할 수 있도록 설계한다.

## MVP Scope

| 영역 | 구현 목표 |
| --- | --- |
| Log Collection | Web·Network·Host 영역의 로그 확보 |
| Parsing & Normalization | 서로 다른 원본 로그를 Common Event Schema로 변환 |
| Detection | Port Scan, Web Attack Attempt, Suspicious Host Activity, Outbound Network Event 등의 규칙 기반 분석 |
| Correlation | 시간, IP, Host, Process, Flow, Event Sequence 등의 복합 조건으로 이벤트 연결 |
| Incident | Detection 및 Evidence를 연결하여 하나의 Incident 구성 |
| Visualization | Event 조회, 탐지 결과, Incident 상세, Timeline, Attack Path 표시 |
| Evaluation | 정상·공격 데이터의 Ground Truth를 이용해 탐지 및 연관 분석 결과 검증 |

본 프로젝트는 Enterprise SIEM 전체 기능을 구현하는 것이 아니라, 실제 로그를 입력으로 받아 근거를 설명할 수 있는 하나의 Incident까지 재구성하는 End-to-End MVP를 우선한다.

## Main Validation Scenario

대표 검증 대상은 Scenario B — Web-to-Host Activity다.

```text
Network Recon / Port Scan      [Suricata]
             ↓
Web Attack Attempt             [Nginx / Suricata]
             ↓
Suspicious Host Activity       [auditd 등 Host Evidence]
             ↓
Outbound Network Event         [Suricata / Network Evidence]
             ↓
Incident Reconstruction
             ↓
Attack Timeline / Attack Path
```

정상 요청과 무관한 Noise Event를 함께 사용하여 오탐(False Positive)과 잘못된 이벤트 연결(False Correlation)도 점검한다. SSH 인증 공격을 중심으로 하는 Scenario A — Authentication Attack은 후속 검증·확장 후보로 유지한다.

> 현재 저장소의 RECON·WEB·OUTBOUND 실험은 단계별 개별 실행 기록이다. 해당 기록들을 하나의 연속된 Scenario B Incident로 재현하거나, 전체 Correlation Pipeline이 검증됐다는 의미는 아니다.

## Lab Environment

팀 공용 실습 환경은 AWS EC2 기반으로 구축했다. 팀원은 Tailscale 사설 네트워크와 개인 SSH Key를 사용하여 접근한다.

```text
Team PC / Kali Linux
        │
        │ Tailscale (Private Network)
        ▼
AWS EC2 · Ubuntu Lab Server
        │
        ├─ Nginx Reverse Proxy :80
        │      └─ 127.0.0.1:8000 → DVWA (Docker) → MariaDB
        ├─ Suricata (Network / IDS Evidence)
        ├─ auditd (Host Evidence)
        └─ Tailscale / SSH
```

DVWA는 공격 및 정상 트래픽을 재현하기 위한 의도적으로 취약한 실습 대상이며, 이 프로젝트에서 개발하는 최종 웹 플랫폼이 아니다. DVWA와 데이터베이스를 공개 인터넷에 직접 노출하지 않는 것을 원칙으로 한다.

| Telemetry Source | 관찰 대상 | 주요 로그 |
| --- | --- | --- |
| Nginx | HTTP Method, URI, Status, Client IP 등 웹 요청 | `/var/log/nginx/access.log` |
| Suricata | Network Flow, HTTP, Alert 등 네트워크 이벤트 | `/var/log/suricata/eve.json` |
| auditd | Process, Command, File 등 호스트 활동 | `/var/log/audit/audit.log` |
| Authentication / System Logs | SSH, sudo, 서비스 및 시스템 이벤트 | 환경별 시스템 로그 |

Nginx·Suricata에서 일부 동일 HTTP 요청의 대응 기록을 확인했으며, auditd 서비스의 기본 기록 기능도 확인했다. 다만 Docker 내부의 특정 공격 행위가 auditd의 어떤 Host Event로 기록되는지는 추가 검증 대상이다.

## Current Progress

### Verified / Completed

- [x] 프로젝트 목표, MVP 범위 및 4개 역할 영역 정리
- [x] AWS EC2, Docker 기반 DVWA·MariaDB, Nginx 구성
- [x] Tailscale 기반 팀 접근 및 SSH Public Key 접속 검증
- [x] Suricata·auditd 기본 동작과 서버 재부팅 후 서비스 복구 검증
- [x] Nginx와 Suricata에서 동일 HTTP 요청의 대응 기록 확인
- [x] BASE-001: 정상 HTTP 요청 9건에 대한 Nginx·Suricata 샘플, 익명화 데이터 및 Ground Truth 확보
- [x] Kali 개별 실험: NOISE-001, RECON-001, WEB-001, WEB-002, OUTBOUND-001 수행 및 확인된 로그 관측 기록 작성
- [x] Common Event·Detection Result·Incident·API 계약 v0.1 검토 초안과 예제·구조 검증 스크립트 추가
- [x] React + Vite 프런트엔드 초기 프로젝트 구성
- [x] 실습 결과 및 후속 작업 인계를 위한 Development Log 정리
- [x] Backend: Nginx·Suricata Parser / Common Event v0.1.0 정규화·파일 Ingestion CLI 구현
- [x] Backend: PostgreSQL Event, Detection, Incident, Attack Path Repository 구현 (담당 영역 통합 테스트 결과는 개발 기록 참조)
- [x] Detection: DET-002(DVWA SQLi GET `id` 인용부호) 및 Nginx·Suricata Correlation 후보 기능 구현 (PR #23)
- [x] WEB-001 비공개 정제본 6개 Event → Detection 2건 → `inferred` Correlation 후보 1건 검증 (정식 Ground Truth는 미확정)
- [x] auditd 최소 감사 규칙 적용 및 호스트 명령 실행 이벤트 관측 (2026-11-02 Lab 기록 범위)

### Next / In Progress

- [ ] Schema/API 계약 v0.1 팀 리뷰 및 확정
- [ ] 개별 실험의 원본 보존, 익명화 샘플과 요청별 Ground Truth 보강
- [ ] Dockerized DVWA 공격 행위와 호스트 auditd 이벤트의 실제 연결 근거 검증
- [ ] 연속된 Scenario B 재현 및 각 단계의 Evidence 확보
- [ ] auditd 및 나머지 Host Telemetry의 Parser / Normalizer 확장·검증
- [ ] Detection/Correlation 실제 결과의 PostgreSQL 저장 및 API 경유 통합 검증 (저장소 클래스 구현과 별도)
- [ ] DET-002의 정상·잡음/다중 요청 평가 및 다단계 Correlation·Incident 생성 기능 확장
- [ ] FastAPI 조회 API와 React 화면 연동
- [ ] Incident Timeline / Attack Path / Evidence 역추적 구현
- [ ] End-to-End 테스트 및 정량 평가

체크된 항목은 해당 작업·검증 범위의 완료를 뜻하며, 플랫폼 전체 기능이 구현됐다는 뜻은 아니다.

## Validated Data & Experiments

| 실험 | 확인된 내용 | 제한 사항 |
| --- | --- | --- |
| BASE-001 (10/14) | 정상 HTTP 요청 9건의 Nginx·Suricata 대응 기록, 익명화 샘플·Ground Truth 확보 | 소규모 정상 데이터; 탐지·Incident 테스트 아님 |
| NOISE-001 (10/24 UTC) | 반복 정상 GET 10건과 대응하는 Nginx·Suricata HTTP 기록 확인 | Suricata Alert도 관측됐으나 공격 성공·확정 오탐으로 단정하지 않음 |
| RECON-001 (10/24 UTC) | 실습 서버의 제한된 4개 TCP 포트 확인 및 Suricata Flow 4건 관측 | 해당 실험 필터에서 별도 Alert 미관측 |
| WEB-001 (10/24 UTC) | SQL Injection 시험 입력과 SQL 구문 오류 화면, HTTP 기록 확인 | 데이터 유출이나 침해 성공은 미검증 |
| WEB-002 (10/24 UTC) | Command Injection 시험 후 웹 앱 권한의 명령 실행 결과 확인 | POST Body 및 auditd Host Evidence 미검증 |
| OUTBOUND-001 (10/24 UTC) | DVWA 애플리케이션발 통제된 HTTP 요청 및 수신·Network Evidence 확인 | 기밀정보 유출이 아니라 연결 검증 실험 |

10월 24일(UTC)의 개별 실험 결과는 10월 25일(KST) 작업일지에 정리했다. 추가로 NOISE-001 생성 스크립트와 초기 Ground Truth 파일이 저장소에 포함되어 있으나, 그것만으로 전체 Noise Dataset 검증이 완료된 것으로 간주하지 않는다.

2026-11-04에는 WEB-001 정제 후보 데이터셋을 Backend Ingestion CLI와 Detection/Correlation MVP에 입력해 **Nginx 3건 + Suricata 3건 → Detection 2건 → Correlation 후보 1건**을 확인했다. 두 Detection은 동일한 요청의 복수 관측에 관한 결과이며, 최종 Ground Truth·공격 성공·전체 Incident 생성 검증이 아니다. [실측 검증 기록](docs/progress/2026-11-04/detection-correlation-det002-web001-validation.md)을 참고한다.

- [BASE-001 Dataset](lab/scenarios/baseline/README.md)
- [Kali Scenario Validation](lab/scenarios/kali-validation-2026-10-25/README.md)
- [Development Progress](docs/progress/README.md)
- [Kali Experiment Handoff / Remaining Work](docs/progress/2026-10-25/telemetry-lab-kali-handoff.md)

## Tech Stack

| 구분 | 현재 구성 / 개발 예정 기술 |
| --- | --- |
| Language | Python, JavaScript |
| Lab / Infrastructure | AWS EC2, Ubuntu, Docker, Docker Compose, Tailscale |
| Web / Network Telemetry | Nginx, Suricata, Linux auditd |
| Backend / Data | Python Parser·Normalizer·Ingestion CLI, SQLAlchemy Core Repository 구현 / FastAPI 조회 API는 예정 |
| Database | PostgreSQL, JSONB 기반 Repository 구현 (실제 전체 서비스 연동은 미완료) |
| Frontend | React + Vite (초기 구성 완료) |
| Visualization *(예정)* | Chart.js, Cytoscape.js 등 후보 검토 |
| Collaboration | Git, GitHub, Branch / Pull Request |

사용 기술과 도입 예정 기술은 구분한다. Parser·Repository·초기 탐지/상관분석 코드는 구현됐지만, FastAPI 조회 라우터·다단계 Incident Engine·전체 화면 연동의 완료를 뜻하지 않는다.

## Repository Structure

```text
.
├── backend/                    # Nginx·Suricata Parser/Normalizer, Ingestion CLI, DB Repository; API는 후속
├── detection-correlation/      # DET-002·초기 Correlation 구현; Incident는 후속
├── frontend/                   # React + Vite 기반 Frontend
├── lab/
│   ├── scenarios/              # Baseline, Noise, Kali 시나리오 및 실험 기록
│   ├── samples/                # 익명화된 테스트용 로그 샘플
│   └── README.md
├── docs/
│   ├── infrastructure/         # AWS Lab 및 팀 접근 검증
│   ├── roles/                  # 영역별 개발 가이드
│   ├── specs/                  # 공통 Schema / API 계약 v0.1 초안
│   ├── progress/               # 날짜별 개발 일지와 검증 이력
│   ├── submissions/            # 제출 관련 문서
│   ├── project-overview.md
│   ├── project-scope.md
│   ├── team-roles.md
│   └── git-github-guide.md
└── README.md
```

상위 디렉터리는 역할별 작업 영역을 나타내며, 일부 영역은 아직 구현 초기 단계다. 세부 구조는 구현에 따라 변경될 수 있다.

## Collaboration & Contracts

프로젝트는 Telemetry / Lab, Backend / Data, Detection / Correlation, Frontend / Visualization 네 영역으로 분담한다. 팀 전체가 Common Event Schema, API 응답 형식, Incident와 Evidence의 참조 관계를 함께 검토한다.

```text
Task Branch → Commit → Pull Request / Review → main
```

공유 데이터 계약은 현재 v0.1.0 리뷰 초안이다. 실측 로그에서 확보하지 못한 값은 임의로 채우지 않고 `null` 또는 미관측 상태로 처리한다. JSON Schema의 구조 검증 성공은 실제 시스템 통합 검증과 구별한다.

## Validation Plan

최종 MVP는 실제 시나리오 및 Ground Truth를 사용하여 다음 기준으로 평가한다.

- Parsing: 원본 로그에서 필수 Field를 올바르게 추출하고 소스별 정보 및 증거 참조를 보존하는가?
- Detection: Precision, Recall, F1-score, False Positive / False Negative는 어떠한가?
- Correlation: 관련 이벤트가 같은 Incident로 연결되고 무관한 이벤트는 잘못 포함되지 않는가?
- Evidence: Timeline·Graph의 각 결과를 관측 데이터와 연관 분석 근거로 역추적할 수 있는가?
- Integration: 로그 입력부터 조회 API·화면까지 End-to-End로 재현 가능한가?

정량 결과와 성공·실패 항목은 실제 테스트 이후 기록한다.

## Documentation

- [Project Overview](docs/project-overview.md) — 프로젝트 목표, 구조, 검증 방식 및 설계 배경
- [Project Scope](docs/project-scope.md) — MVP 범위와 제외·확장 항목
- [Team Roles](docs/team-roles.md) — 영역별 책임과 협업 관계
- [Backend Module](backend/README.md) / [Detection Module](detection-correlation/README.md) / [Lab Guide](lab/README.md) — 구현·실험 자료 및 실행 위치
- [Data & API Contracts v0.1](docs/specs/README.md) — Common Event, Detection, Incident, API 초안과 예시
- [Development Progress](docs/progress/README.md) — 실제 실행·검증 및 미완료 이력
- [Telemetry / Lab Guide](docs/roles/telemetry-lab-guide.md)
- [Backend / Data Guide](docs/roles/backend-data-guide.md)
- [Detection / Correlation Guide](docs/roles/detection-correlation-guide.md)
- [Frontend / Visualization Guide](docs/roles/frontend-visualization-guide.md)
- [AWS Lab Server Validation](docs/infrastructure/aws-lab-server-validation.md)
- [Team Access Guide](docs/infrastructure/team-access-guide.md)
- [Git / GitHub Guide](docs/git-github-guide.md)

## Security Notes

모든 공격성 테스트는 팀이 소유·관리하고 명시적으로 허가받은 격리 Lab에서만 수행한다. DVWA를 포함한 취약 실습 서비스와 Evidence API를 외부 인터넷에 직접 공개하지 않는다.

비밀번호, SSH Private Key, AWS Credentials, Tailscale Key, Token, `.env`, 실제 Session ID / Cookie, 민감정보가 포함된 원본 로그는 저장소에 커밋하지 않는다. Git으로 공유할 로그는 필요한 범위로 제한하고 IP·세션·인증 정보를 익명화·검토한다.

## Future Improvements

MVP 완료 이후 MITRE ATT&CK Mapping, 추가 공격 시나리오, 탐지 규칙 관리, 보고서 생성, Elasticsearch / OpenSearch, LLM 기반 분석 보조를 선택적으로 검토한다. 이러한 기능은 현재 필수 구현 범위가 아니다.

---


Project Goal: 서로 다른 로그에서 관측한 Evidence를 설명 가능한 Detection과 Correlation으로 연결하고, 하나의 Incident를 Timeline 및 Reconstructed Attack Path로 검증 가능하게 표현한다.
