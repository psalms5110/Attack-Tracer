# Project Scope

## 침해사고 로그 분석 및 공격 추적 플랫폼

> 이 문서는 프로젝트가 무엇을 구현하고 무엇을 구현하지 않는지, 어떤 Log Source와 Scenario를 우선 사용할지, 현재 AWS Lab 환경을 어떤 범위로 활용할지를 정의한다.

---

## 1. 프로젝트의 핵심 범위

프로젝트의 목표는 단순한 로그 Viewer를 만드는 것이 아니다.

```text
여러 Log Source
      ↓
Common Event Schema
      ↓
Rule-based Detection
      ↓
Event Correlation
      ↓
Incident Reconstruction
      ↓
Attack Timeline / Reconstructed Attack Path
```

이 흐름이 실제 데이터로 동작하는 것을 구현하고 검증하는 것이 핵심 범위다.

---

## 2. 대표 Scenario

### 2.1 Scenario B. Web-to-Host Activity

MVP의 대표 검증 시나리오다.

```text
Network Recon / Port Scan
        ↓
Web Attack Attempt
        ↓
Suspicious Host Activity
        ↓
Outbound Network Event
        ↓
Incident Reconstruction
```

각 단계에서 사용하는 대표 Source:

```text
Suricata
→ Network

Nginx
→ Web

auditd
→ Host

Suricata
→ Network
```

Scenario B를 프로그램 내부에 고정된 순서로 Hard Coding하지 않는다.

시나리오는 Correlation Engine의 동작을 검증하기 위한 Ground Truth이며, 시스템은 Event의 Field와 Correlation Rule을 기준으로 관계를 판단해야 한다.

### 2.2 Scenario A. Authentication Attack

```text
Repeated SSH Failure
        ↓
Brute Force Detection
        ↓
Login Success
        ↓
sudo / Host Activity
        ↓
Incident Reconstruction
```

Scenario A는 추가 또는 확장 검증용으로 유지한다.

MVP 완료 전에 필수 구현 대상으로 강제하지 않는다.

### 2.3 Benign / Noise

정상 Traffic은 별도 공격 시나리오가 아니라 Detection / Correlation 품질 검증용 데이터다.

예:

```text
Normal Web Request
Normal SSH Activity
Normal DNS / HTTP Connection
Unrelated Source IP Event
```

확인 목적:

- False Positive
- False Correlation
- 지나치게 넓은 Time Window
- 동일 IP만으로 잘못 묶는 Rule

---

## 3. Lab 범위

기존 VMware 중심 계획은 팀 공용 AWS EC2 Lab으로 전환하였다.

현재 기준 Lab:

```text
Team Member / Kali
        │
        │ Tailscale
        ▼
AWS EC2 - capstone-lab
        │
        ├─ Nginx :80
        │      ↓
        │  127.0.0.1:8000
        │      ↓
        │  DVWA Docker
        │      ↓
        │  MariaDB
        │
        ├─ Suricata
        ├─ auditd
        └─ Tailscale
```

현재 환경:

```text
AWS Region      ap-northeast-2
Instance        t3.small
OS              Ubuntu 26.04.1 LTS
Storage         30 GiB
Swap            2 GiB
```

### 포함

- AWS EC2 공용 Lab Server
- Tailscale 기반 Private Team Access
- 개인 Linux Account
- 개인 SSH Key
- Docker / Docker Compose
- DVWA
- Nginx Reverse Proxy
- Suricata
- auditd
- Scenario Traffic 생성
- Raw Log 확보

### 제외

- Public Internet에 DVWA 공개
- 실제 제3자 시스템 대상 공격
- 학교 / 회사 / 외부 운영 시스템 대상 무단 테스트
- Production-grade Cloud HA Architecture
- Kubernetes
- Multi-region Deployment

---

## 4. DVWA의 역할

공격 대상 Web Application을 프로젝트 팀이 직접 새로 개발하지 않는다.

대신 의도적으로 취약하게 만들어진 DVWA를 통제된 Lab Target으로 사용한다.

```text
DVWA
= 프로젝트의 최종 결과물 X

DVWA
= 공격 Traffic과 Log를 생성하기 위한 Test Target O
```

프로젝트의 핵심 개발 시간은 다음에 사용한다.

```text
Log Collection
Parser
Normalization
Detection
Correlation
Incident
Visualization
```

### DVWA 노출 제한

```text
127.0.0.1:8000 -> DVWA Container :80
```

외부 사용자는 Nginx를 통해 접근한다.

AWS Security Group에서 Public `80`, `8000`, `3306`은 허용하지 않는다.

---

## 5. Telemetry 범위

### 5.1 Nginx

원래 역할:

```text
Web Server / Reverse Proxy
```

프로젝트 역할:

```text
Web Request Evidence
```

주요 정보:

- Timestamp
- Client IP
- Method
- URI
- Status
- User-Agent
- Request Time

주요 로그:

```text
/var/log/nginx/access.log
```

Nginx Log는 공격성 Request가 들어왔다는 사실을 제공할 수 있지만 공격 성공 여부까지 단독으로 증명하지 않는다.

### 5.2 auditd

원래 역할:

```text
Linux Security Audit
```

프로젝트 역할:

```text
Host Activity Evidence
```

주요 후보:

- Process / Command
- UID / User
- Executable
- File Activity
- 필요한 System Call

주요 로그:

```text
/var/log/audit/audit.log
```

auditd의 기본 동작뿐 아니라 2026-11-02 최소 감사 규칙 로드 및 호스트 명령 실행 로그 검증도 기록됐다([Lab 검증 기록](progress/2026-11-02/telemetry-lab-auditd-validation.md)). 다만 **Dockerized DVWA 공격 단계와 연결되는 Host Evidence**는 아직 검증되지 않았으므로, 해당 연계 조건은 Scenario B 후속 실험에서 확인한다.

### 5.3 Suricata

원래 역할:

```text
IDS / IPS / Network Security Monitoring
```

프로젝트 역할:

```text
Network Event / Flow / Alert Evidence
```

주요 로그:

```text
/var/log/suricata/eve.json
```

현재 Capture Interface:

```text
tailscale0
```

Kali → AWS HTTP Request가 Nginx와 Suricata에 동일 시간대와 Source IP로 기록되는 것을 검증하였다.

Outbound Network Event를 구현할 때 AWS 기본 Interface 추가 관찰 필요성을 별도로 검증한다.

### 5.4 Authentication / System

Scenario B의 필수 1차 Source로 강제하지 않는다.

다음 경우 사용한다.

- Scenario A
- SSH / sudo Event
- Service State
- Host Evidence 보강

---

## 6. Detection 범위

MVP 우선 후보:

```text
Network Recon / Port Scan
Web Attack Attempt
Suspicious Host Activity
Outbound Network Event
```

Web Attack Attempt 예:

- SQL Injection Pattern
- Path Traversal Pattern
- Command Injection Pattern

Detection Rule은 설명 가능해야 한다.

```text
어떤 Raw Event가
어떤 조건을 만족해서
어떤 Detection Event가 되었는가
```

를 추적할 수 있어야 한다.

---

## 7. Correlation 범위

사용 후보:

```text
Temporal Proximity
Source IP
Destination IP
Host
User
Process
Flow / Session
Event Type
Event Order
```

금지할 단순화:

```text
같은 IP
→ 무조건 같은 Incident
```

Correlation은 여러 Evidence를 함께 사용한다.

가능한 Output:

```json
{
  "incident_id": "INC-001",
  "confidence": "high",
  "correlation_reasons": [
    "same_source_ip",
    "same_target_host",
    "within_time_window",
    "related_process_or_flow"
  ]
}
```

---

## 8. Data / Backend 범위

### 포함

- Raw Log Ingestion
- Parser
- Normalizer
- Common Event Schema
- PostgreSQL
- Detection Result 저장
- Incident / Evidence 저장
- FastAPI
- 조회 API

### 제외 또는 선택적 확장

- Kafka
- Enterprise Streaming
- Elasticsearch / OpenSearch 필수 사용
- 대규모 Cluster
- SIEM 수준의 장기 보관

---

## 9. Frontend 범위

MVP:

- Event / Evidence 조회
- Detection 조회
- Incident 목록 / 상세
- Attack Timeline
- Reconstructed Attack Path
- Correlation Reason / Confidence 표시

선택적 확장:

- MITRE ATT&CK Mapping
- 자동 Incident Report
- LLM Analyst Assistant
- 고급 Dashboard Customization

---

## 10. AI / LLM 범위

LLM은 핵심 Detection Engine으로 사용하지 않는다.

가능한 확장 역할:

```text
Incident Summary
Evidence 설명
Analyst Q&A
Response Guide 초안
```

LLM Output을 보안 Event 자체의 Ground Truth로 사용하지 않는다.

---

## 11. Ground Truth와 평가 범위

Scenario 실행 시 실제 행위를 기록한다.

예:

```text
Scenario ID: B-001

10:00:00 Normal Request
10:02:10 Network Recon
10:04:20 Web Attack Attempt
10:06:30 Host Activity
10:08:40 Outbound Connection
```

검증:

- 해당 시간대 Raw Log 존재
- Parser Field 정상
- Detection 정확성
- Correlation 정확성
- Incident Event 구성
- Timeline 순서
- Evidence 역추적

정량 평가 후보:

```text
Precision
Recall
F1-score
False Positive
False Negative
Processing Time
Detection Delay
```

---

## 12. 보안 경계

허용:

```text
본인 Kali
팀원 PC
팀 프로젝트 AWS EC2
DVWA
명시적으로 통제되는 Test Environment
```

금지:

```text
제3자 Website
학교 운영 시스템
외부 Public Service
허가받지 않은 IP / Host
```

DVWA가 의도적으로 취약한 서비스이므로 Public Internet Exposure를 만들지 않는다.

---

## 13. Repository Scope

현재 구조:

```text
.
├── backend/
├── detection-correlation/
├── frontend/
├── lab/
├── docs/
│   ├── infrastructure/
│   ├── roles/
│   ├── submissions/
│   ├── git-github-guide.md
│   ├── project-overview.md
│   ├── project-scope.md
│   └── team-roles.md
└── README.md
```

### backend/

Parser, Normalization, DB, API.

### detection-correlation/

Rule-based Detection, Correlation, Incident Reconstruction.

### frontend/

Dashboard, Timeline, Attack Path.

### lab/

Scenario 재현에 필요한 Script / Config / Sample 환경 정의.

운영 서버의 Secret이나 Private Key를 복사해 넣지 않는다.

### docs/

설계, 역할, Infrastructure Validation, 협업 및 기술 문서.

---

## 14. Git에 포함하지 않는 범위

```text
SSH Private Key
AWS PEM Private Key
Password
Tailscale Auth Key
Access Token
Secret Key
.env
PHP Session ID
Authentication Cookie
민감한 Raw Log
```

Sample Log는 익명화하거나 실습 환경에서 생성된 데이터를 사용하고 인증 관련 값은 제거한다.

---

## 15. 현재 Scope 결론

현재 MVP는 다음 한 문장으로 정의한다.

> AWS 기반 격리 Lab에서 생성한 Network / Web / Host 로그를 공통 Event로 정규화하고, 설명 가능한 Rule-based Detection과 Event Correlation을 통해 Scenario B의 여러 Evidence를 하나의 Incident로 재구성하여 Timeline과 Reconstructed Attack Path로 보여주는 시스템을 구현한다.

이 범위를 먼저 완성한 뒤 Scenario A, MITRE ATT&CK, LLM, 추가 Log Source를 확장한다.

## 16. MVP 완료 기준 검토 (2026-11-25)

기존 Scope를 확대하지 않는다. [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95)의 합성 전체 후보·DB/API·관계 목록 표시와 [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96)의 독립 auditd 합성 검증은 개발 성과이며 전체 실측 완료가 아니다. 그래프 캔버스와 추가 분석 기능은 필수 여부를 팀이 결정하고, 실제 원본부터 검증 가능한 하나의 후보·권한·저장 정책·실측 평가를 우선한다. [당시 검증 기준선](history/project-status-2026-11-25.md) / [과거 통합 계획](history/release-readiness.md).

## 17. 최종 구현 범위 (2026-12-07)

[최종 통합 #183](https://github.com/psalms5110/2026-fall-semester-capstone/pull/183)으로 합성 Scenario B 분석·저장·조회·시각화 및 제한 Witness 진단 구현을 main에 반영했다. 실제 단일 Run의 전체 관계 입증, 정량 평가 및 운영 배포는 범위 확대 없이 후속 검증으로 유지한다. [최종 검증 현황](validation.md). 위 16절은 당시 검토 기준이다.
