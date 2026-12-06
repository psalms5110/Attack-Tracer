# Attack Tracer

Incident Log Analysis & Attack Trace Platform

침해사고 로그 분석 및 공격 추적 플랫폼

2026 Fall Semester Capstone Design에서 시작한 4인 팀 보안 소프트웨어 개발 프로젝트

서로 다른 Web·Network·Host 로그를 공통 이벤트로 변환하고, 규칙 기반 탐지와 근거에 기반한 상관분석으로 침해사고 후보를 재구성한다. 조회 API와 웹 화면을 통해 탐지 결과, 증거 참조, 공격 타임라인 및 추정 공격 경로를 분석한다.

최종 기능 통합: 2026-12-07 KST · [PR #183](https://github.com/psalms5110/2026-fall-semester-capstone/pull/183) · `439b98b817060e458ae657dfc4bacb0cca9466a0`. 실제 동일 Run의 전체 인과관계 및 독립 Ground Truth는 미검증이며, 통합 시연은 격리 합성 데이터로 수행했다.

> 저장소 이전 안내: Attack Tracer는 기존 캡스톤의 정제된 main 이력을 이전한 저장소다. 아래의 과거 PR, CI 링크 및 커밋 SHA는 원본 비공개 저장소의 당시 검증 근거이며 외부에서 접근하지 못할 수 있다. 원본 이력의 SHA와 정제된 이력의 SHA는 다르다.
>
> 정제 후 로컬 검증 기준: `04aa0759aea3955c36e90f00708ef37e7088b5f3`. Detection 797/797, Backend 79/79, Lab 31/31 회귀 테스트 통과(총 907개), Frontend lint 오류 0건(경고 3건), production build 성공(실행자 보고). 신규 GitHub Actions 실행, 실제 PostgreSQL/AWS 통합 재검증 및 전체 실측 Scenario B 검증을 의미하지 않는다.

## Quick Start — Local Demo

개인 PC의 Docker Engine / Docker Desktop(Linux containers), Compose v2, Git 및 이미지 다운로드 인터넷이 필요하다. AWS·Tailscale·팀 PostgreSQL은 사용하지 않는다. 로컬 Docker context, 기존 동일 프로젝트 및 포트 18080 충돌이 없는지 먼저 확인한다.

```bash
git clone --branch main https://github.com/psalms5110/Attack-Tracer.git attack-tracer
cd attack-tracer
git rev-parse HEAD
docker context show
docker compose version
docker compose -f demo/compose.yaml config --quiet
docker compose -f demo/compose.yaml ps -a
```

개인 PC의 로컬 엔진이며 기존 동일 스택이 없는 경우에만 실행한다.

```bash
docker compose -f demo/compose.yaml up --build -d --wait --wait-timeout 180
docker compose -f demo/compose.yaml ps
```

[Local Dashboard](http://127.0.0.1:18080/?source=local)에서 Local API (read-only) 모드 및 Events 8 / Detections 5 / Incidents 1을 확인한다. 데이터는 합성 fixture이며 실제 PostgreSQL과 FastAPI를 거쳐 조회된다. Sample 모드와 구별한다. 사용 후 본인이 실행한 스택만 종료한다.

```bash
docker compose -f demo/compose.yaml down
```

임시 DB는 tmpfs에 저장되어 종료 시 소멸한다. [실행 가이드](demo/README.md) · [전체 사용자 설명서](USER_GUIDE.md).

## Overview

실제 침해사고의 흔적은 하나의 로그에 모두 기록되지 않는다. 네트워크 정찰은 IDS 로그에, 웹 공격 시도는 웹 서버 로그에, 프로세스 실행은 호스트 로그에 각각 남을 수 있다. 개별 로그만 조회하면 서로 연관된 행동을 하나의 공격 흐름으로 파악하기 어렵다.

본 프로젝트는 서로 다른 보안 로그를 공통 이벤트 구조로 정규화하고, 규칙 기반 탐지(Rule-based Detection)와 이벤트 연관 분석(Event Correlation)을 통해 침해사고(Incident)를 재구성하는 플랫폼을 개발한다. 분석 결과는 공격 타임라인(Attack Timeline), 추정 공격 경로(Reconstructed Attack Path), 관련 원본 증거(Evidence) 형태로 제공하는 것을 목표로 한다.

```text
Nginx / Suricata EVE / native auditd
                  │
                  ▼
       Collection & Parsing
                  │
                  ▼
             Normalization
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
       PostgreSQL / FastAPI
                  │
                  ▼
          React Visualization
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

## Implementation & Verification

| 영역 | 구현 및 검증 범위 |
| --- | --- |
| Telemetry / Lab | Nginx, Suricata EVE, native auditd 개별 실환경 관측 및 정제 샘플 |
| Backend / Data | Common Event 정규화, PostgreSQL 저장/조회, 원자적 Incident 저장 및 rollback, read-only FastAPI |
| Detection / Correlation | DET-001~004, 검토된 관계·증거 참조, Scenario B 후보 구성, 독립 평가 및 replay CLI |
| Witness | 제한된 Process/Socket/Conntrack 관측, 같은 child의 P1/S1/U1 대조, 격리 snapshot/notification 대조 |
| Frontend / Visualization | Dashboard, Event·Detection·Incident 목록/상세, Timeline, SVG Attack Path, Evidence Metadata |
| Integration | 합성 RAW/Mapping→DB→API→브라우저 검증, 격리 Docker 시연 |

### 검증 결과

| 검증 | 결과 | 범위 |
| --- | --- | --- |
| Kali Detection 회귀 | 797 tests, 11.473초, OK | #200 정확한 코드 head, 작업자 보고 |
| AWS Witness | 제한적 진단 10/10 PASS; 수정 모듈 4/4 | stock bpftrace 0.25.0, 고정 benign child 및 loopback namespace |
| 실제 Recon–Web | 7 Events, 3 Detections, inferred 후보 1 | 별개 승인 Run, 전체 Incident 아님 |
| 실제 개별 센서 probe | 29 records → 10 Common Events, 지원 밖 19, 오류 0; DET-003/004 각 1 | 정상 probe; 악성 판정·전체 Run 아님 |
| AWS Host Outbound | HTTP 200, HTTP/Flow 동일 flow_id | 승인된 실습 경로, container/NAT 일반화 불가 |
| 최종 #194 CI | 5/5 success | `74615df5fdca87e5df9eaf2751c20c9148b25e22` |
| 최종 #183 CI | 5/5 success | `7e5d9242389e04edf34c9c31406002fdd8f83dc1` |
| main 통합 | 검증 후보와 동일 Git tree | `439b98b817060e458ae657dfc4bacb0cca9466a0` |
| 최종 Local Demo | 기대 결과 확인 (Kali 실행자 보고) | 합성 fixture; 개별 화면 증거는 별도 |

[최종 검증 현황](docs/project-status-2026-12-07.md) · [종합 기술 설계](docs/scenario-b-technical-design.md) · [개발 일지](docs/progress/README.md) · [기술 기록](docs/technical/README.md).

### 미검증 범위

실제 전체 Scenario B의 동일 Run 관계, 독립 Ground Truth 기반 Precision/Recall/F1, 일반적인 socket ownership 및 NAT/수집 완전성, 실제 팀 DB 적용, 운영 인증·인가와 배포는 검증하지 않았다. 합성 성공을 실측 공격 탐지 정확도로 환산하지 않는다. 기존의 단계별 개발 및 진행률 기록은 [README 개발 이력](docs/history/readme-development-record-2026-12-07.md)에 보존한다.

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

| 구분 | 실제 사용 기술 |
| --- | --- |
| Language | Python, JavaScript |
| Infrastructure / Lab | AWS EC2, Linux, Docker, Tailscale, DVWA |
| Telemetry | Nginx, Suricata EVE JSON, auditd |
| Witness diagnostics | Linux procfs, bpftrace/eBPF tracepoints, conntrack/Netlink |
| Backend | FastAPI, Uvicorn, SQLAlchemy Core, psycopg |
| Database | PostgreSQL (정형 컬럼 + JSONB) |
| Frontend | React, React Router, Vite, Tailwind CSS, Phosphor Icons |
| Visualization | React/CSS 통계 차트, SVG Attack Path |
| Test / Integration | Python unittest, JSON Schema, Node test, Chromium, GitHub Actions, Docker Compose |

## Repository Structure

```text
.
├── backend/                 # 로그 파서, 정규화, 저장소, FastAPI
├── detection-correlation/   # 탐지, 상관분석, 증거 검증, 평가
├── frontend/                # React 웹 UI
├── lab/                     # 실습 기록, 정제 샘플, 검증 도구
├── demo/                    # 격리 합성 시연 환경
├── docs/
│   ├── progress/            # 날짜·작업자별 개발 기록
│   ├── technical/           # 상세 구현 및 검증 기록
│   ├── specs/               # 데이터 및 API 계약
│   ├── evaluation/          # 실험·평가·재현 절차
│   ├── correlation/         # 관계 및 Incident 설계
│   ├── detection/           # 탐지 규칙 설계
│   ├── data/                # 정규화·DB 계약
│   └── infrastructure/      # 실습 환경 설계
├── USER_GUIDE.md
└── README.md
```

## Collaboration & Contracts

프로젝트는 Telemetry / Lab, Backend / Data, Detection / Correlation, Frontend / Visualization 네 영역으로 분담한다. 팀 전체가 Common Event Schema, API 응답 형식, Incident와 Evidence의 참조 관계를 함께 검토한다.

```text
Task Branch → Commit → Pull Request / Review → develop/v0.7 → main
```

공유 데이터 계약은 v0.1.0을 기준으로 구현 및 회귀 검증한다. 실측 로그에서 확보하지 못한 값은 임의로 채우지 않고 `null` 또는 미관측 상태로 처리한다. JSON Schema의 구조 검증 성공은 실제 시스템 통합 검증과 구별한다.

## Validation Plan

최종 MVP는 실제 시나리오 및 Ground Truth를 사용하여 다음 기준으로 평가한다.

- Parsing: 원본 로그에서 필수 Field를 올바르게 추출하고 소스별 정보 및 증거 참조를 보존하는가?
- Detection: Precision, Recall, F1-score, False Positive / False Negative는 어떠한가?
- Correlation: 관련 이벤트가 같은 Incident로 연결되고 무관한 이벤트는 잘못 포함되지 않는가?
- Evidence: Timeline·Graph의 각 결과를 관측 데이터와 연관 분석 근거로 역추적할 수 있는가?
- Integration: 로그 입력부터 조회 API·화면까지 End-to-End로 재현 가능한가?

정량 결과와 성공·실패 항목은 실제 테스트 이후 기록한다.

## Documentation

- [Project Status & Verification](docs/project-status-2026-12-07.md) — 최종 병합, 검증 근거 및 한계
- [Technical Design](docs/scenario-b-technical-design.md) — 알고리즘, 관계 검증, DB 및 평가 설계
- [Technical Record Archive](docs/technical/README.md) — 구현 코드와 검증 상세
- [Integration & Release Readiness](docs/release-readiness.md) — PR 의존 관계, 통합·병합·제출 조건
- [Evaluation & Demo Plan](docs/evaluation-and-demo-plan.md) — Ground Truth, 평가 단위, 결과 양식, 시연 계획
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
- [v0.7 후속 통합 개발 지침서](docs/roles/v07-followup/README.md) — 담당자별 후속 Phase, 통합 Gate 및 최종 검증 기준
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
