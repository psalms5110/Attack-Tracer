# 침해사고 로그 분석 및 공격 추적 플랫폼

Incident Log Analysis & Attack Trace Platform

> 문서 목적: 프로젝트의 기준 방향, 구현 범위, 아키텍처, 검증 방식 및 팀 협업 기준을 정리한다.  
> 예상 기간: 3~4개월  
> 개발 인원: 4명  
> 현재 검증 기준(2026-12-07): 최종 기능 통합 #183, main `439b98b`. 합성 E2E와 제한된 개별 실환경 검증을 완료했다. 실제 전체 Scenario B, 독립 정답 및 운영 배포는 미검증이다. [최종 현황](project-status-2026-12-07.md) · [개발 기록](progress/README.md).

---

## 1. 프로젝트 개요

본 프로젝트는 네트워크, 웹, 호스트 영역에서 발생하는 서로 다른 로그를 수집하고 분석하여 침해사고의 흔적과 공격자의 행동 흐름을 추적하고 시각화하는 보안 분석 플랫폼을 구현하는 것을 목표로 한다.

실제 침해사고에서 공격 흔적은 하나의 로그에 모두 기록되지 않는다. Network Recon은 Network Telemetry에서, Web Attack Attempt는 웹 서버 Access Log에서, Process 또는 Command Activity는 Host Telemetry에서 관찰될 수 있다.

따라서 개별 로그를 독립적으로 조회하는 것만으로는 전체 공격 흐름을 파악하기 어렵다.

본 프로젝트에서는 서로 다른 로그를 공통 Event Schema로 정규화하고, Rule-based Detection으로 의미 있는 Security Event를 생성한 뒤, 시간·IP·Host·Process·Event Order 등의 관계를 이용하여 Event Correlation을 수행한다.

연관된 Event는 하나의 Incident로 구성하고, Incident 내부의 Event를 Attack Timeline과 Reconstructed Attack Path 형태로 표현한다.

```text
Log Generation
      ↓
Log Collection
      ↓
Parsing / Normalization
      ↓
Security Event Detection
      ↓
Event Correlation
      ↓
Incident Reconstruction
      ↓
Attack Timeline / Reconstructed Attack Path
      ↓
Visualization / Evidence Review
```

프로젝트의 핵심은 로그를 많이 수집하는 것이 아니라, 서로 다른 로그에 흩어진 Evidence를 연결하여 설명 가능한 Incident로 재구성하는 것이다.

---

## 2. 프로젝트 방향

### 2.1 설명 가능한 분석

Detection 결과에는 단순한 공격 Label만 저장하지 않고 어떤 Rule이 어떤 Event에 적용되었는지 추적할 수 있도록 한다.

Correlation 역시 Event를 단순히 같은 IP라는 이유만으로 묶지 않는다.

```text
Temporal Proximity
Source / Destination IP
Host
User
Process
Flow / Session
Detection Type
Event Order
```

와 같은 여러 조건을 조합한다.

가능한 경우 Incident에는 다음 정보를 보존한다.

```text
correlation_reason
confidence
evidence_reference
```

### 2.2 Observed와 Inferred의 구분

본 프로젝트의 Attack Path는 완전한 공격 인과관계를 증명하는 기능이 아니다.

```text
Observed
→ 실제 로그에서 직접 확인된 사실

Inferred
→ 여러 Evidence의 관계를 분석하여 재구성한 연결
```

을 구분하여 시스템이 로그에 없는 사실을 확정적으로 표현하지 않도록 한다.

### 2.3 MVP 우선

3~4개월의 프로젝트 기간과 4명의 개발 인원을 고려하여 Enterprise SIEM 전체 기능을 구현하지 않는다.

MVP에서 우선하는 것은 다음이다.

```text
Parsing / Normalization
Detection
Correlation
Incident Reconstruction
Timeline / Attack Path
Evidence Review
```

Elasticsearch/OpenSearch, Kafka, SOAR, AI/ML Detection, LLM 기반 핵심 공격 판정 등은 MVP 완료 이후 필요성이 확인될 때만 확장한다.

---

## 3. 대표 검증 시나리오

현재 대표 검증 시나리오는 `Scenario B. Web-to-Host Activity`이다.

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

Scenario B는 다음처럼 서로 다른 Layer의 Evidence를 연결한다.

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

이 구조는 본 프로젝트의 핵심인 Cross-source Event Correlation을 검증하기에 적합하다.

### Scenario A. Authentication Attack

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

Scenario A는 추가 검증 또는 확장 시나리오로 유지한다.

### Benign / Noise

정상 웹 요청, 일반적인 Network Connection, 관계없는 Source IP의 Event 등을 공격 데이터와 함께 사용한다.

목적은 다음을 확인하는 것이다.

```text
정상 Event가 공격으로 잘못 탐지되는가?

관계없는 Event가 동일 Incident에 포함되는가?

Correlation Rule이 지나치게 넓은가?
```

---

## 4. 현재 AWS Lab 환경

초기 로컬 VMware 중심 실습 계획은 팀원이 동시에 접근하기 어렵고 환경 공유가 번거로운 문제가 있어 팀 공용 AWS EC2 Lab Server 구조로 전환하였다.

현재 구조:

```text
Team Member / Kali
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
        │   DVWA Docker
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

현재 확인된 Lab 환경:

```text
Cloud           AWS EC2
Region          ap-northeast-2
Instance        t3.small
OS              Ubuntu 26.04.1 LTS
Storage         30 GiB
Swap            2 GiB
Private Access  Tailscale
Target Web App  DVWA
Reverse Proxy   Nginx
Network Sensor  Suricata
Host Telemetry  auditd
```

### 4.1 접근 원칙

팀원은 동일한 Linux 계정을 공유하지 않는다.

```text
Tailscale User
      +
Individual Linux Account
      +
Individual SSH Key
```

를 사용한다.

팀원 일반 계정에는 기본적으로 sudo 권한을 부여하지 않고, 서버 관리가 필요한 사용자만 별도 관리자 권한을 가진다.

### 4.2 DVWA 노출 원칙

DVWA는 공격 실습을 위해 의도적으로 취약하게 만들어진 Web Application이므로 인터넷 전체에 공개하지 않는다.

```text
DVWA
127.0.0.1:8000 -> Container :80
```

외부 접근은 다음 흐름을 사용한다.

```text
Tailscale
   ↓
Nginx :80
   ↓
127.0.0.1:8000
   ↓
DVWA
```

AWS Security Group에서 Public `80`, `8000`, `3306`은 허용하지 않는다.

---

## 5. Log / Telemetry Scope

### 5.1 Nginx Access Log

역할:

```text
Web Request Evidence
```

주요 Field:

- Timestamp
- Client IP
- HTTP Method
- Request URI
- HTTP Status
- User-Agent
- Request Time
- 필요한 경우 Session Correlation 정보

주요 로그:

```text
/var/log/nginx/access.log
```

Nginx 로그에서 공격성 Request가 확인되더라도 Web Attack Success로 단정하지 않는다.

### 5.2 Suricata EVE JSON

역할:

```text
Network Evidence
```

주요 Field:

- Source / Destination IP
- Source / Destination Port
- Protocol
- Flow
- HTTP / DNS 등 Application Metadata
- Alert

주요 로그:

```text
/var/log/suricata/eve.json
```

현재 Capture Interface:

```text
tailscale0
```

Kali에서 Tailscale을 통해 전달한 실제 HTTP Request가 Nginx Access Log와 Suricata EVE JSON 양쪽에 동일 시간대와 Source IP로 기록되는 것을 확인하였다.

Scenario B의 Outbound Network Event를 구현할 때는 AWS 기본 Interface에 대한 추가 관찰이 필요한지 실제 Traffic을 기반으로 검토한다.

### 5.3 auditd

역할:

```text
Host-level Evidence
```

주요 로그:

```text
/var/log/audit/audit.log
```

audit subsystem의 기본 동작과 로그 기록은 검증되었다. 2026-11-02에는 Lab 담당자가 최소 감사 규칙(예: `execve`, 중요 파일 변경, 네트워크 소켓 관련)을 적용하고 호스트 명령 실행 시 SYSCALL 로그 생성도 확인했다. [auditd 검증 기록](progress/2026-11-02/telemetry-lab-auditd-validation.md)을 참고한다.

다만 **호스트 수준 `whoami` 이벤트가 관측된 사실과 DVWA Docker 내부 공격 행위의 Host Evidence를 확보한 사실은 다르다.** 컨테이너 내부 행위에 대한 관측 가능성과 실제 공격 단계의 연계는 별도로 검증한다.

### 5.4 Authentication / System Log

Scenario B의 1차 핵심 Source는 Nginx, Suricata, auditd이다.

Authentication / System Log는 다음 경우 보조적으로 활용한다.

- Scenario A
- SSH 관련 분석
- sudo / Service Event 보강
- Incident Evidence 보강

---

## 6. Common Event Model

공통 Event는 관측 사실을 표현하며 Detection의 공격 판단이나 severity와 분리한다. 데이터 계약은 [Common Event Schema v0.1.0](specs/common-event-schema.md)을 기준으로 한다. 아래는 저장소의 BASE-001 Nginx 정규화 기대 예제이다. 실제 실행 결과를 새로 생성한 것이 아니다.

```json
{
  "schema_version": "0.1.0",
  "event_id": "evt_base001_nginx_001",
  "timestamp": "2026-10-14T12:48:02Z",
  "source_type": "nginx",
  "event_category": "web",
  "event_action": "http_request",
  "host": null,
  "user": null,
  "process": null,
  "src_ip": "192.0.2.10",
  "src_port": null,
  "dst_ip": null,
  "dst_port": null,
  "http": {
    "method": "GET",
    "url_path": "/",
    "status_code": 200
  },
  "source_fields": {
    "request_time_seconds": 0.003
  },
  "raw_ref": {
    "source_id": "BASE-001",
    "record_locator": "lab/samples/nginx/baseline-001.log#L1"
  },
  "raw_event": "192.0.2.10 - - [14/Oct/2026:12:48:02 +0000] \"GET / HTTP/1.1\" 200 2444 \"http://192.0.2.20/security.php\" \"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36\" Session:\"REDACTED\" X_Forwarded_For:\"-\" Req_Time:0.003"
}
```

`event_id`는 Event 식별자이며 Suricata flow_id와 다르다. `raw_ref`는 원본 레코드의 참조, `raw_event`는 정제본 또는 null이다. 관측되지 않은 정보는 null로 두며 HTTP 요청과 Flow, process_exec의 출처와 의미를 구분한다. PostgreSQL의 정형 필드와 JSONB로 관측 정보·참조를 보존한다. 자세한 컬럼·제약은 [DB Schema](data/database-schema.md)에서 관리한다.

---

## 7. Log Collection / Parsing / Normalization

초기에는 복잡한 Streaming Architecture를 도입하지 않는다.

```text
Raw Log
   ↓
Lightweight Collector
   ↓
Parser
   ↓
Normalizer
   ↓
PostgreSQL
```

Parser는 각 로그 형식에서 값을 추출한다.

Normalizer는 서로 다른 Source의 Field를 공통 Schema로 맞춘다.

예:

```text
Nginx remote_addr
Suricata src_ip
        ↓
Common src_ip
```

Detection과 Parsing은 분리한다.

```text
Parser
→ 데이터 구조를 읽는다.

Detection
→ 데이터가 보안적으로 의미가 있는지 판단한다.
```

---

## 8. Detection Engine

초기 Detection은 Rule-based 방식으로 구현한다.

주요 이유:

- 탐지 근거를 설명하기 쉽다.
- 테스트 재현성이 높다.
- False Positive / False Negative 분석이 쉽다.
- 프로젝트 범위를 통제하기 쉽다.

Scenario B 우선 Detection 후보:

### 8.1 Network Recon / Port Scan

짧은 시간에 동일 Source에서 여러 Port 또는 Service로 접근하는 행위를 분석한다.

### 8.2 Web Attack Attempt

Nginx 또는 Suricata의 정규화된 HTTP Event에서 공격성 패턴이 확인되면 DET-002 Detection 후보를 생성한다. 원래 Event는 변경하지 않는다.

예:

```text
SQL Injection Pattern
Path Traversal Pattern
Command Injection Pattern
```

이 Event 자체는 공격 성공 판정이 아니다.

### 8.3 Suspicious Host Activity

auditd에서 웹 서비스 또는 관련 Process의 비정상 Command / Process / File Activity가 관찰되는 경우 분석한다.

DET-003은 검토된 서비스 identity와 auditd process_exec 관측을 기반으로 실행 후보를 판단한다. 실제 컨테이너 내부 행위와 요청의 인과관계는 별도 근거가 필요하다. [DET-003](detection/host-det003.md).

### 8.4 Outbound Network Event

Host Activity 이후 서버에서 외부 Endpoint로 발생한 Network Connection을 분석한다.

DET-004는 검토된 endpoint와 정규화된 Suricata Flow를 기준으로 판단한다. Host 실행과 Flow의 인과관계는 독립 Process/Socket/Flow 근거를 요구한다. [DET-004](detection/outbound-det004.md).

---

## 9. Event Correlation

본 프로젝트의 핵심 기능이다.

Detection Engine이 생성한 Event를 다음 기준으로 연결한다.

```text
Time
Source IP
Destination IP
Host
User
Process
Flow / Session
Detection Type
Event Order
```

예:

```text
14:01 Network Recon
14:04 Web Attack Attempt
14:06 Suspicious Host Activity
14:08 Outbound Network Event
```

이벤트가 시간적으로 가깝다는 이유만으로 연결하지 않는다.

가능한 경우 다음과 같은 Correlation Reason을 저장한다.

```json
{
  "incident_id": "INC-001",
  "confidence": "high",
  "correlation_reasons": [
    "same_source_ip",
    "same_target_host",
    "within_time_window",
    "related_process_or_flow",
    "compatible_event_sequence"
  ]
}
```

---

## 10. Incident Reconstruction

연관된 Event는 하나의 Incident에 포함된다.

Incident에 포함할 후보:

- Incident ID
- Start / End Time
- Source Entity
- Target Host
- Related Detection Events
- Severity
- Confidence
- Correlation Reasons
- Evidence References
- Attack Timeline

사용자가 최종 Timeline이나 Graph만 보는 것이 아니라 근거가 된 Raw Event까지 역추적할 수 있도록 설계한다.

---

## 11. Visualization

### Attack Timeline

```text
14:01 Network Recon
14:04 Web Attack Attempt
14:06 Suspicious Host Activity
14:08 Outbound Network Event
```

### Reconstructed Attack Path

```text
External Source
      │
      │ Web Request
      ▼
Web Server
      │
      │ Suspicious Host Activity
      ▼
Process
      │
      │ Network Connection
      ▼
External Endpoint
```

Node / Edge를 선택했을 때 해당 관계를 구성한 Evidence를 확인할 수 있는 구조를 지향한다.

---

## 12. Current Validation Status

최종 검증 근거는 [Project Status](project-status-2026-12-07.md)에 정리한다. #183의 정확한 head에서 CI 5/5 성공, main 병합 이후 소스 트리 동일성을 확인했다. Kali 797개 회귀와 제한 AWS Witness 10/10은 실행자 보고다. 실제 전체 Run의 독립 관계 근거와 정확도는 미확보이다. 아래 서버 Onboarding 기록은 초기 환경 검증 이력이며, 전체 Scenario B의 실측 성공을 뜻하지 않는다.

팀원 Onboarding 전에 Lab Server를 4단계로 점검하였다.

```text
1. Host / Resource / Time / Core Service
2. Docker / DVWA / Nginx / Network
3. Nginx / Suricata / auditd Logging
4. User / SSH / Permission / AWS Security Group
```

추가로 서버 Reboot 이후 자동 복구를 검증하였다.

검증 결과:

```text
[PASS] Docker
[PASS] DVWA / MariaDB
[PASS] Nginx
[PASS] Suricata
[PASS] auditd
[PASS] Tailscale
[PASS] SSH Public Key Authentication
[PASS] Nginx / Suricata 동일 HTTP Request 기록
[PASS] Reboot Recovery
```

세부 내용:

- [AWS Lab Server Validation](infrastructure/aws-lab-server-validation.md)

---

## 13. Evaluation

실측 판정 단위, 지표 산식, 제외 기준 및 기록 양식은 [실측 평가 및 Demo 계획](evaluation-and-demo-plan.md)을 따른다. 다음 항목은 기존 평가 목표다.

### Parser

- 필수 Field 정상 Parsing
- 비정상 Log Format 처리
- Raw Event 보존

### Detection

- Precision
- Recall
- F1-score
- False Positive
- False Negative

### Correlation

- 필요한 Event가 같은 Incident에 포함되는가
- 관계없는 Event가 잘못 포함되지 않는가
- Event Order가 Ground Truth와 일치하는가
- Correlation Reason이 실제 Rule과 일치하는가

### Ground Truth

Scenario 실행 시 실제 수행 시각과 행위를 기록한다.

```text
Scenario ID
Timestamp
Action
Expected Log Source
Expected Detection
```

이 기록과 독립적으로 검토된 Event membership/labels를 분석 결과와 대조한다. 평가 대상별 P=TP/(TP+FP), R=TP/(TP+FN), F1=2PR/(P+R), FPR=FP/(FP+TN)을 산출하며 분모가 0인 경우 N/A로 처리한다. 실제 동일 Run의 독립 labels가 없어 실측 지표는 N/A다. 자세한 정책은 [종합 기술 설계](scenario-b-technical-design.md) 및 [예측 대조 계약](evaluation/scenario-b-prediction-matching.md)을 따른다.

---

## 14. Tech Stack

```text
Cloud / Lab     AWS EC2
Private Access  Tailscale
Language        Python / JavaScript
Backend         FastAPI / SQLAlchemy / psycopg
Database        PostgreSQL
Host Telemetry  auditd
Web Server      Nginx
Network IDS     Suricata
Witness         bpftrace / procfs / conntrack / Netlink
Test Web App    DVWA
Frontend        React / Vite / Tailwind CSS / React Router
Visualization   React / CSS / SVG Attack Path
Container       Docker / Docker Compose
Version Control Git / GitHub
```

---

## 15. Repository Structure

현재 Repository 구조:

```text
.
├── backend/
├── detection-correlation/
├── frontend/
├── lab/
├── demo/
├── docs/
│   ├── infrastructure/
│   │   ├── aws-lab-server-validation.md
│   │   └── team-access-guide.md
│   ├── roles/
│   │   ├── backend-data-guide.md
│   │   ├── detection-correlation-guide.md
│   │   ├── frontend-visualization-guide.md
│   │   └── telemetry-lab-guide.md
│   ├── progress/
│   ├── technical/
│   ├── evaluation/
│   ├── git-github-guide.md
│   ├── project-overview.md
│   ├── project-scope.md
│   └── team-roles.md
└── README.md
```

Directory 역할:

```text
backend/
→ Parser, Normalization, DB, API 등 Backend / Data 코드

detection-correlation/
→ Detection Rule, Correlation, Incident Reconstruction 관련 코드

frontend/
→ Dashboard, Timeline, Attack Path UI

lab/
→ 실습 환경과 재현에 필요한 Script / Config

docs/
→ 프로젝트 설계, 역할, 검증, 협업 문서
```

실제 Secret, Private Key, `.env`, 인증 Cookie, 민감한 Raw Log는 Repository에 포함하지 않는다.

---

## 16. Team Collaboration

역할:

```text
Telemetry / Lab
Detection / Correlation
Backend / Data
Frontend / Visualization
```

각 담당자는 자신의 영역을 주도하지만 전체 Pipeline의 Input / Output 계약을 함께 이해해야 한다.

특히 다음 협업이 중요하다.

```text
Telemetry ↔ Detection
→ 실제 Log가 Detection에 필요한 Evidence를 제공하는지 확인

Detection ↔ Backend
→ Event / Detection / Incident Schema 합의

Backend ↔ Frontend
→ API Contract 합의

All
→ Scenario B Ground Truth와 최종 Pipeline 검증
```

---

## 17. Development Plan

최종 통합 결과 및 후속 인수 조건은 [릴리스 기록](release-readiness.md)을 참고한다. 아래는 초기 계획의 역사적 단계다.

초기 Lab 구축·Onboarding과 독립적인 실험 기록은 확보했다. 2026-11-04 현재 정규화·저장소·초기 탐지/상관분석 구현이 진행됐으나, 아래 목록은 **최초 개발 계획의 단계 순서**이며 개별 항목의 현재 완료 상태를 뜻하지 않는다. 최신 구현·검증 상태는 루트 [README](../README.md)와 [Development Progress](progress/README.md)를 참고한다.

이후 우선순위:

```text
1. Team Tailscale / SSH Onboarding
2. Normal / Benign Traffic Generation
3. Scenario B Vertical Slice 생성
4. Raw Log Sample 확보
5. Common Event Schema 확정
6. Parser / Normalization
7. PostgreSQL / API
8. Detection Rule
9. Correlation / Incident
10. Timeline / Attack Path
11. Evaluation
12. Documentation / Demo
```

처음부터 모든 Attack Type을 구현하지 않고 Scenario B의 한 Vertical Slice가 끝까지 동작하도록 만든 뒤 범위를 확장한다.

---

## 18. Security / Repository Rules

Commit 금지:

```text
SSH Private Key
AWS PEM Private Key
Password
Tailscale Auth Key
API / Access Token
Secret Key
.env
PHP Session ID
Authentication Cookie
```

Sample Log를 Repository에 추가할 경우 인증 및 Session 관련 값을 제거하거나 마스킹한다.

---

## 19. References

- [MITRE ATT&CK](https://attack.mitre.org/)
- [Suricata EVE JSON Output](https://docs.suricata.io/en/latest/output/eve/eve-json-output.html)
- [Linux auditd manual](https://man7.org/linux/man-pages/man8/auditd.8.html)
- [PostgreSQL JSON Types](https://www.postgresql.org/docs/current/datatype-json.html)
- [DVWA](https://github.com/digininja/DVWA)
- [Tailscale Documentation](https://tailscale.com/docs/)
- [AWS EC2 Documentation](https://docs.aws.amazon.com/ec2/)
