# Incident Log Analysis & Attack Trace Platform

침해사고 로그 분석 및 공격 추적 플랫폼

> 2026 Fall Semester Capstone Design Project  
> Status: Lab Environment Ready / Team Access Verified / MVP Development Starting

---

## Overview

본 프로젝트는 Web, Host, Network 영역에서 발생하는 서로 다른 보안 로그를 수집하고 공통 구조로 정규화한 뒤, Rule-based Detection과 Event Correlation을 통해 하나의 침해사고(Incident) 흐름으로 재구성하는 보안 분석 플랫폼을 개발하는 것을 목표로 한다.

단순한 로그 조회나 공격 탐지에서 끝나는 것이 아니라, 탐지 결과와 원본 Evidence를 연결하여 다음 흐름을 재구성하는 것이 핵심이다.

```text
Raw Logs
   ↓
Parsing & Normalization
   ↓
Rule-based Detection
   ↓
Event Correlation
   ↓
Incident Reconstruction
   ↓
Attack Timeline / Reconstructed Attack Path
   ↓
Visualization & Evidence Review
```

본 프로젝트의 Attack Path는 로그로 직접 관찰된 사실과 연관 분석 결과를 기반으로 재구성한 공격 흐름을 의미한다.

로그만으로 확인할 수 없는 인과관계를 사실로 단정하지 않으며, Event가 어떤 조건으로 연결되었는지 `correlation_reason`과 `confidence`를 함께 제공하는 방향으로 설계한다.

---

## Main Scenario

현재 MVP의 대표 검증 시나리오는 Scenario B: Web-to-Host Activity이다.

```text
Network Recon
      ↓
Web Attack Attempt
      ↓
Suspicious Host Activity
      ↓
Outbound Network Event
      ↓
Incident Reconstruction
```

Scenario B를 통해 Network, Web, Host 영역에서 분산되어 발생한 Evidence를 하나의 Incident로 연결할 수 있는지 검증한다.

정상 Traffic과 Noise Event도 함께 생성하여 False Positive 및 잘못된 Correlation 여부를 평가할 예정이다.

---

## Current Lab Architecture

현재 팀 공용 Lab은 AWS EC2를 기반으로 구성되어 있다.

```text
Kali / Team PC
      │
      │ Tailscale
      ▼
AWS EC2 - capstone-lab
      │
      ├─ Nginx :80
      │      │
      │      ▼
      │  127.0.0.1:8000
      │      │
      │      ▼
      │  DVWA Container
      │      │
      │      ▼
      │    MariaDB
      │
      ├─ Suricata
      │    └─ tailscale0
      │
      ├─ auditd
      │
      └─ Tailscale
```

현재 Lab Server 환경:

```text
AWS Region      ap-northeast-2
Instance        t3.small
OS              Ubuntu 26.04.1 LTS
Storage         30 GiB
Swap            2 GiB
```

DVWA는 프로젝트의 최종 Web Application이 아니라 공격 및 정상 Traffic을 재현하기 위한 Controlled Vulnerable Target으로 사용한다.

팀원은 Tailscale을 통해 Lab Network에 접근하고, 각자의 Linux Account와 SSH Public Key를 사용하여 서버에 접속한다.

---

## Current Progress

완료된 작업:

- [x] 프로젝트 주제 및 MVP Scope 확정
- [x] 4개 역할 영역 분리
- [x] GitHub Repository 및 기본 Workspace 구성
- [x] AWS EC2 공용 Lab Server 구축
- [x] Docker 기반 DVWA / MariaDB 구성
- [x] Nginx Reverse Proxy 구성
- [x] Nginx Access Log 수집 확인
- [x] Suricata 설치 및 EVE JSON 수집 확인
- [x] Suricata `tailscale0` Traffic Capture 확인
- [x] auditd 설치 및 기본 Logging 확인
- [x] Tailscale Team Network 구성
- [x] 팀원별 Linux Account 생성
- [x] 팀원별 SSH Public Key 등록
- [x] 팀원 전원 Tailscale + SSH 접속 검증
- [x] Nginx와 Suricata에서 동일 HTTP Request 확인
- [x] 주요 Service 및 Docker Container Reboot Recovery 검증
- [x] AWS Lab / Team Access / Telemetry 관련 Documentation 정리

다음 단계:

- [ ] Common Event Schema v0.1 확정
- [ ] 정상 Traffic Baseline Dataset 생성
- [ ] Scenario B Ground Truth 형식 확정
- [ ] Scenario B Attack Dataset 생성
- [ ] Nginx / Suricata / auditd Sample Log 확보
- [ ] Scenario-specific auditd Rule 설계
- [ ] Suricata Outbound Traffic Capture 범위 검증
- [ ] Parser / Normalizer 구현
- [ ] PostgreSQL Event Storage 구현
- [ ] Detection Rules v0.1 구현
- [ ] Event Correlation 및 Incident Model 구현
- [ ] FastAPI Backend 구현
- [ ] React Frontend 및 Visualization 구현
- [ ] End-to-End Integration
- [ ] Detection / Correlation Evaluation
- [ ] Final Demo 및 Documentation 정리

---

## Telemetry Sources

### Nginx

Web Request에 대한 Evidence Source로 사용한다.

주요 정보:

```text
Client IP
Timestamp
HTTP Method
Request URI
HTTP Status
User-Agent
Session Correlation Field
Request Time
```

주요 로그:

```text
/var/log/nginx/access.log
```

### Suricata

Network / IDS Evidence Source로 사용한다.

현재 Team PC에서 AWS Lab으로 들어오는 Tailscale Traffic은 `tailscale0`에서 관찰하도록 구성되어 있다.

주요 로그:

```text
/var/log/suricata/eve.json
```

주요 Event Type 후보:

```text
alert
flow
http
dns
```

### auditd

Host-level Activity를 관찰하기 위한 Evidence Source로 사용한다.

주요 로그:

```text
/var/log/audit/audit.log
```

현재 기본 동작과 Logging은 검증되었으며, Scenario-specific Audit Rule은 실제 Dockerized DVWA Activity를 관찰한 후 최소 범위로 설계할 예정이다.

### Authentication / System Logs

Scenario B에서는 보조 Telemetry로 사용하고, SSH Login, sudo, Service Activity 또는 향후 Authentication Scenario에 활용할 수 있다.

---

## Common Event Model

서로 다른 형식의 로그를 공통 Event Schema로 정규화한다.

초기 Schema는 다음과 같은 구조를 기준으로 검토한다.

```json
{
  "event_id": "",
  "timestamp": "",
  "source_type": "",
  "host": "",
  "src_ip": "",
  "src_port": null,
  "dst_ip": "",
  "dst_port": null,
  "user": "",
  "process": "",
  "event_category": "",
  "event_action": "",
  "severity": "",
  "raw_event": {}
}
```

공통 분석에 필요한 Field는 정규화하여 저장하고, Source별 추가 정보와 원본 Event는 `raw_event`에 보존한다.

Timestamp는 Correlation의 일관성을 위해 UTC를 기준으로 처리하는 방향으로 진행한다.

---

## Detection Scope

초기 Detection은 설명 가능성과 재현성을 위해 Rule-based 방식으로 구현한다.

Scenario B 기준 주요 Detection 후보:

```text
DET-001  Network Recon / Port Scan
DET-002  Web Attack Attempt
DET-003  Suspicious Host Activity
DET-004  Outbound Network Event
```

Web Attack Attempt에서는 다음과 같은 Pattern을 우선 검토한다.

```text
SQL Injection
Path Traversal
Command Injection
```

Web Request만으로 공격 성공 여부를 단정하지 않고, Host 및 Network Evidence와의 관계를 통해 Incident를 재구성한다.

---

## Correlation Strategy

Event Correlation은 단순히 동일 IP라는 이유만으로 여러 Event를 하나의 Incident로 묶지 않는다.

다음 정보를 조합하여 관련성을 판단한다.

```text
Temporal Proximity
Source / Destination IP
Target Host
User
Process
Flow / Session
Detection Type
Event Sequence
```

예상 Incident 흐름:

```text
14:01  Network Recon
          ↓
14:04  Web Attack Attempt
          ↓
14:06  Suspicious Host Activity
          ↓
14:08  Outbound Network Event
```

Incident에는 Related Event뿐 아니라 다음 정보를 함께 저장하는 방향으로 설계한다.

```text
Incident ID
Start / End Time
Severity
Confidence
Correlation Reasons
Related Events
Evidence References
```

가능하면 관계를 `Observed`와 `Inferred`로 구분하여 분석 결과가 실제 Log Evidence인지 연관 분석을 통한 추정인지 확인할 수 있도록 한다.

---

## Expected Analysis Architecture

```text
Nginx / Suricata / auditd
          │
          ▼
       Raw Logs
          │
          ▼
    Parser / Normalizer
          │
          ▼
      PostgreSQL
          │
          ▼
   Detection Engine
          │
          ▼
  Correlation Engine
          │
          ▼
   Incident Model
          │
          ▼
       FastAPI
          │
          ▼
    React Frontend
     ├─ Event Viewer
     ├─ Detection View
     ├─ Incident Detail
     ├─ Attack Timeline
     └─ Attack Path
```

---

## Tech Stack

```text
Language          Python
Backend           FastAPI
Database          PostgreSQL
Frontend          React
Visualization     Chart.js / Cytoscape.js

Web Server        Nginx
Host Telemetry    Linux auditd
Network IDS       Suricata

Lab Target        DVWA
Container         Docker / Docker Compose
Cloud             AWS EC2
Private Network   Tailscale

Version Control   Git / GitHub
```

Elasticsearch / OpenSearch, AI/ML Detection, LLM 기반 분석 기능은 MVP의 필수 범위에 포함하지 않는다.

핵심 Pipeline이 안정적으로 완성된 이후 필요성과 개발 여유가 있을 경우 확장 기능으로 검토한다.

---

## Team Roles

프로젝트는 네 개의 주요 역할 영역으로 나누어 진행한다.

### Telemetry / Lab

```text
Lab Environment
Traffic / Attack Scenario
Raw Log Collection
Ground Truth
Telemetry Validation
```

### Detection / Correlation

```text
Detection Rules
Event Correlation
Incident Reconstruction
Correlation Reason / Confidence
Evaluation
```

### Backend / Data

```text
Parser
Normalizer
PostgreSQL
FastAPI
API / Data Pipeline
```

### Frontend / Visualization

```text
Dashboard
Event / Evidence Viewer
Incident Detail
Attack Timeline
Attack Path Visualization
```

각 역할은 완전히 독립적으로 개발하지 않고 Common Event Schema와 API Contract를 기준으로 통합한다.

---

## Repository Structure

현재 Repository의 기본 구조는 다음과 같다.

```text
.
├── backend/
│   └── README.md
│
├── detection-correlation/
│   └── README.md
│
├── docs/
│   ├── infrastructure/
│   │   ├── aws-lab-server-validation.md
│   │   └── team-access-guide.md
│   │
│   ├── roles/
│   │   ├── backend-data-guide.md
│   │   ├── detection-correlation-guide.md
│   │   ├── frontend-visualization-guide.md
│   │   └── telemetry-lab-guide.md
│   │
│   ├── submissions/
│   │   └── capstone-team-plan.hwp
│   │
│   ├── git-github-guide.md
│   ├── project-overview.md
│   ├── project-scope.md
│   └── team-roles.md
│
├── frontend/
│   └── README.md
│
├── lab/
│   └── README.md
│
└── README.md
```

실제 구현이 진행되면서 각 Workspace 내부 구조는 변경될 수 있다.

---

## Development Workflow

기본 Git Workflow:

```text
main
  ↑
Pull Request
  ↑
Task Branch
```

작업은 기능 또는 문서 단위의 Branch에서 진행하고, Commit 후 Pull Request를 통해 `main`에 반영하는 방식을 권장한다.

Branch 예시:

```text
feat/...
fix/...
docs/...
test/...
chore/...
```

팀원별 Git Contribution과 변경 이력을 확인할 수 있도록 가능한 한 각자의 Branch, Commit, Pull Request 기록을 유지한다.

---

## Validation Plan

프로젝트 완료 단계에서는 단순히 기능이 동작하는지만 확인하지 않고 Ground Truth 기반으로 결과를 평가한다.

주요 평가 항목:

```text
Parser Accuracy

Detection
├─ Precision
├─ Recall
├─ F1-score
├─ False Positive
└─ False Negative

Correlation
├─ Correct Incident Grouping
├─ Missing Event
├─ Incorrect Event
└─ Event Sequence

System
├─ End-to-End Pipeline
└─ Processing Stability
```

---

## Security Notes

본 프로젝트의 공격 테스트는 팀이 관리하는 격리된 Lab Environment에서만 수행한다.

DVWA는 의도적으로 취약한 Web Application이므로 Public Internet에 직접 노출하지 않는다.

다음 정보는 Repository에 Commit하지 않는다.

```text
Private SSH Key
Password
Token / Secret
.env
실제 Session ID / Cookie
민감정보가 포함된 Raw Log
```

Sample Log를 Repository에 포함할 경우 실습 환경에서 생성한 데이터를 사용하고 필요한 Sanitization을 수행한다.

---

## Documentation

프로젝트 세부 내용은 다음 문서를 기준으로 관리한다.

- [Project Overview](docs/project-overview.md)
- [Project Scope](docs/project-scope.md)
- [Team Roles](docs/team-roles.md)
- [Git / GitHub Guide](docs/git-github-guide.md)
- [AWS Lab Server Validation](docs/infrastructure/aws-lab-server-validation.md)
- [Team Access Guide](docs/infrastructure/team-access-guide.md)
- [Telemetry / Lab Guide](docs/roles/telemetry-lab-guide.md)
- [Detection / Correlation Guide](docs/roles/detection-correlation-guide.md)
- [Backend / Data Guide](docs/roles/backend-data-guide.md)
- [Frontend / Visualization Guide](docs/roles/frontend-visualization-guide.md)

---

## Future Improvements

MVP 이후 확장 후보:

```text
MITRE ATT&CK Mapping
Additional Attack Scenarios
Detection Rule Management
Risk / Severity Scoring
Incident Report Generation
Elasticsearch / OpenSearch
LLM-based Security Analyst Assistant
```

LLM은 핵심 Detection Engine을 대체하는 용도가 아니라, 완성된 Incident를 기반으로 사고 요약, 분석 보조, 대응 가이드 또는 자연어 질의를 지원하는 선택적 확장 기능으로 고려한다.

---

## Project Success Criteria

프로젝트의 핵심 성공 기준은 다음 Pipeline이 실제 Scenario Data를 이용해 End-to-End로 재현되는 것이다.

```text
Observed Logs
      ↓
Normalized Events
      ↓
Explainable Detection
      ↓
Evidence-based Correlation
      ↓
Incident Reconstruction
      ↓
Attack Timeline / Attack Path
```

화려한 Dashboard 자체보다, 각 Event와 Incident가 어떤 Evidence와 Rule을 기반으로 생성되었는지 설명할 수 있는 시스템을 만드는 것을 우선한다.

---

## Project Information

```text
Project       Incident Log Analysis & Attack Trace Platform
Team Size     4
Semester      2026 Fall
Current Stage Lab Environment Ready / Team Access Verified
Next Stage    Dataset Generation / Schema Definition / MVP Development
```
