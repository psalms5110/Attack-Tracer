# Team Roles & Responsibilities

> Historical record — 작성 당시의 개발 계획·검토·검증 기록이다. 현재 사용 및 검증 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

## 침해사고 로그 분석 및 공격 추적 플랫폼

> 본 문서는 4인 팀 프로젝트의 역할 분담과 각 담당 영역의 주요 업무를 정리하기 위한 문서입니다.  
> 각 역할은 완전히 독립적으로 분리되는 것이 아니라, 하나의 분석 Pipeline을 구성하는 방식으로 서로 연결됩니다.

---

## 전체 역할 구조

```text
[1. Telemetry / Lab]
실습 환경 구축 및 실제 로그 생성
        ↓
[3. Backend / Data]
Parsing / Normalization / Database
        ↓
[2. Detection / Correlation]
Detection / Correlation / Incident Reconstruction
        ↓
[3. Backend / Data]
API 제공
        ↓
[4. Frontend / Visualization]
Dashboard / Timeline / Attack Path / Evidence
```

각 담당자는 자신의 주 영역을 중심으로 개발하지만, 다음 항목은 팀 전체가 함께 검토합니다.

- 공통 Event Schema
- Database 구조
- API 규격
- Detection Event 형식
- Correlation 결과 구조
- Incident Model
- Scenario B 전체 동작 흐름

---

# 1. Telemetry / Lab

## 역할 개요

Telemetry / Lab 담당은 공격과 정상 행위가 실제로 발생하고, 그 결과로 분석 가능한 로그가 생성되는 실습 환경을 구축합니다.

쉽게 말하면 다음 질문에 답할 수 있는 환경을 만드는 역할입니다.

```text
어디에서 공격을 발생시킬 것인가?

어떤 서버가 공격 대상이 되는가?

Nginx에는 어떤 로그가 남는가?

auditd에는 어떤 Host Activity가 남는가?

Suricata에는 어떤 Network Event가 남는가?
```

## 주요 업무

### Ubuntu 실습 서버 구축

- Ubuntu 기반 Linux Test Server 구축
- 네트워크 기본 설정
- 테스트 계정 및 서비스 환경 구성
- Scenario B 실행에 필요한 기본 환경 준비

### Test Web Application 준비 및 배포 (현재 DVWA 활용)

초기 역할 설계에서는 간단한 테스트 웹 애플리케이션의 직접 제작도 고려했으나, 확정된 현재 실습 범위에서는 **의도적으로 취약한 DVWA(Docker)를 사용**한다. 별도 테스트 웹 애플리케이션 신규 개발을 필수 과업으로 강제하지 않는다.

Test Web Application은 실제 서비스용 웹사이트가 아니라 다음 목적을 가진 실험 대상이다.

```text
정상 HTTP Request 발생

Web Attack Attempt 재현

Host 내부 Activity 발생

Nginx / auditd Log 생성
```

복잡한 UI나 서비스 기능은 필요하지 않으며, Scenario B 검증에 필요한 최소 기능을 중심으로 구성합니다.

### Nginx 구성

- Nginx 설치
- DVWA 테스트 웹 애플리케이션과 연결 (Nginx Reverse Proxy)
- 필요 시 Reverse Proxy 구성
- Access Log 생성 확인
- HTTP Request / Response 로그 구조 확인
- Scenario B 분석에 필요한 Field 확인

주요 확인 정보:

```text
Timestamp
Source IP
HTTP Method
Request URI
Status Code
User-Agent
```

### auditd 구성

- auditd 설치
- 필요한 Audit Rule 설정
- Host 내부 Process / Command / User Activity 기록 확인
- Scenario B에서 필요한 Host Event가 실제로 남는지 검증

주요 확인 정보:

```text
Process
Command
Executable
User / UID
File Activity
Timestamp
```

### Suricata 구성

- Suricata 설치 및 Network Monitoring 환경 구성
- EVE JSON 생성 확인
- Network Flow 및 Alert 확인
- Network Recon / Port Scan 관련 데이터 확인
- Outbound Network Activity 확인

주요 확인 정보:

```text
Source / Destination IP
Source / Destination Port
Protocol
Flow
Alert
Timestamp
```

### Scenario B 재현

대표 검증 Scenario인 다음 흐름이 실제 환경에서 발생하도록 구성합니다.

```text
Network Recon
    ↓
Web Attack Attempt
    ↓
Suspicious Host Activity
    ↓
Outbound Network Event
```

각 단계에서 실제 로그가 정상적으로 생성되는지 확인하고, Backend / Data 및 Detection / Correlation 담당자가 사용할 수 있도록 Raw Log를 제공합니다.

## 주요 산출물

```text
Ubuntu Test Server
DVWA 테스트 환경 (기존 이미지 활용)
Nginx 설정
auditd 설정
Suricata 설정
Scenario B 실행 환경
Raw Log 샘플
로그 구조 분석 결과
```

---

# 2. Detection / Correlation

## 역할 개요

Detection / Correlation 담당은 정규화된 Event를 분석하여 보안적으로 의미 있는 Event를 탐지하고, 서로 다른 로그에서 발생한 Event 사이의 관계를 분석하여 하나의 Incident로 재구성합니다.

프로젝트의 핵심 분석 로직을 담당하는 역할입니다.

## 주요 업무

### Detection Event 정의

Scenario B를 기준으로 우선적으로 다음 Event를 검토합니다.

```text
Network Recon / Port Scan

Web Attack Attempt

Suspicious Host Activity

Outbound Network Event
```

세부 Detection Event와 Rule은 실제 실습 환경에서 확보한 로그를 기준으로 조정할 수 있습니다.

### Rule-based Detection 구현

정규화된 Event를 대상으로 사람이 정의한 조건을 이용하여 Detection Rule을 구현합니다.

예:

```text
동일 Source IP
+
짧은 시간
+
여러 Destination Port 접근
=
Network Recon / Port Scan
```

Web Attack Attempt의 경우 Nginx Request에서 공격성이 의심되는 Pattern을 분석할 수 있습니다.

예:

```text
SQL Injection Pattern
Path Traversal Pattern
Command Injection Pattern
```

단, 공격성 Request가 확인되었다는 이유만으로 실제 침해 성공으로 판단하지 않습니다.

### Suspicious Host Activity 분석

Web Attack Attempt 이후 Host 내부에서 발생한 Process 또는 Command Activity를 분석합니다.

```text
Web Attack Attempt
        ↓
auditd Event
        ↓
Suspicious Process / Command Activity
```

Nginx에서 확인한 Web Event와 Host Activity는 독립된 Event로 탐지한 후 Correlation 단계에서 관계를 분석합니다.

### Event Correlation

Detection된 Event가 서로 같은 Incident와 관련되어 있는지 분석합니다.

주요 판단 요소:

```text
Timestamp
Source / Destination IP
Target Host
User
Process
Flow / Session
Detection Type
Event Order
```

단순히 동일 IP라는 이유만으로 같은 공격으로 연결하지 않고 여러 조건을 함께 사용합니다.

### Correlation Reason 설계

Event를 연결한 이유를 기록합니다.

예:

```text
same_source_ip
same_target_host
within_time_window
expected_event_sequence
related_process
```

이를 통해 Incident가 왜 구성되었는지 확인할 수 있도록 합니다.

### Confidence 관리

필요한 경우 Correlation 결과의 신뢰 수준을 관리합니다.

```text
Low
Medium
High
```

Confidence는 실제 통계적 확률이 아니라 Rule 기반 점수 또는 등급 방식으로 구현할 수 있습니다.

### Incident Reconstruction

관련성이 확인된 Event를 하나의 Incident로 구성합니다.

```text
14:01 Network Recon
        ↓
14:04 Web Attack Attempt
        ↓
14:06 Suspicious Host Activity
        ↓
14:08 Outbound Network Event
```

Incident에는 다음 정보가 포함될 수 있습니다.

```text
관련 Event
Start / End Time
Source IP
Target Host
Correlation Reason
Confidence
Evidence Reference
```

### False Positive 및 Correlation 검증

공격 데이터뿐 아니라 정상·잡음 데이터를 함께 사용합니다.

확인 항목:

```text
정상 Event가 공격으로 잘못 탐지되는가?

관련 없는 Event가 같은 Incident에 포함되는가?

Correlation Time Window가 지나치게 넓거나 좁지 않은가?

Detection Rule이 실제 로그에서 안정적으로 동작하는가?
```

## 주요 산출물

```text
Detection Rule
Detection Engine
Detection Event 정의
Correlation Rule
Correlation Engine
Correlation Reason
Confidence Logic
Incident Reconstruction Logic
False Positive 검증 결과
```

---

# 3. Backend / Data

## 역할 개요

Backend / Data 담당은 Raw Log가 분석 플랫폼에서 사용할 수 있는 데이터로 변환되고 저장되며, Detection / Correlation 결과가 Frontend까지 전달될 수 있도록 데이터 처리와 Backend 구조를 담당합니다.

플랫폼의 데이터 흐름을 연결하는 역할입니다.

## 주요 업무

### Parser 구현

각 로그 형식에서 분석에 필요한 Field를 추출합니다.

예를 들어 Nginx Access Log:

```text
203.0.113.10 - - [14/Sep/2026:14:30:11] "GET /admin HTTP/1.1" 404
```

에서 다음 정보를 추출할 수 있습니다.

```text
timestamp
src_ip
method
request_uri
status
```

각 Source에 맞는 Parser가 필요합니다.

```text
Nginx Parser
auditd Parser
Suricata Parser
```

### Normalization 구현

서로 다른 로그에서 같은 의미를 가진 Field를 공통 Event Schema로 통일합니다.

```text
Nginx remote_addr
Suricata src_ip
다른 Log client_ip
        ↓
공통 src_ip
```

### Event Schema 설계

분석 플랫폼에서 사용하는 공통 Event 구조를 설계합니다.

```json
{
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

공통 Field 외의 Source별 추가 정보와 Raw Event도 함께 보존할 수 있도록 설계합니다.

### PostgreSQL Database 설계

다음 데이터를 저장할 수 있도록 Database 구조를 구성합니다.

```text
Raw Event
Normalized Event
Detection Event
Incident
Correlation Reason
Confidence
Evidence Reference
```

### Evidence 관리

Detection 또는 Incident 결과에서 실제 원본 로그까지 다시 확인할 수 있도록 Evidence Reference를 관리합니다.

```text
Incident
   ↓
Detection Event
   ↓
Normalized Event
   ↓
Raw Event
```

형태로 추적 가능한 구조를 목표로 합니다.

### FastAPI Backend 구현

Frontend와 분석 데이터를 연결하기 위한 API를 개발합니다.

예:

```text
GET /events
GET /detections
GET /incidents
GET /incidents/{id}
GET /evidence/{id}
```

실제 API 구조는 개발 과정에서 변경할 수 있습니다.

### 다른 담당 영역과 데이터 구조 연동

Detection / Correlation 담당과 다음 구조를 맞춥니다.

```text
Detection Event Model
Incident Model
Correlation Reason
Confidence
```

Frontend 담당과는 다음을 협의합니다.

```text
API Response Format
Incident Detail Data
Timeline Data
Attack Graph Data
Evidence Data
```

## 주요 산출물

```text
Parser
Normalizer
Event Schema
PostgreSQL Database
Database Schema
Event / Incident Data Model
Evidence 관리 구조
FastAPI Backend
API
```

---

# 4. Frontend / Visualization

## 역할 개요

Frontend / Visualization 담당은 분석 플랫폼에서 생성된 Event, Detection, Incident 및 Evidence 정보를 사용자가 실제로 확인하고 이해할 수 있도록 Dashboard와 시각화 기능을 개발합니다.

Scenario B를 재현하기 위한 DVWA Test Web Application과는 별개의 역할입니다.

```text
Test Web Application
→ 공격 및 로그 생성을 위한 실험 대상

Frontend Dashboard
→ 분석 결과를 확인하기 위한 플랫폼 화면
```

## 주요 업무

### Dashboard 구성

플랫폼의 전체 상태와 주요 분석 정보를 확인할 수 있는 기본 Dashboard를 개발합니다.

### Event / Log Viewer

수집 및 정규화된 Event를 조회할 수 있는 화면을 개발합니다.

확인 가능한 정보 예:

```text
Timestamp
Source Type
Source / Destination IP
Host
Event Category
Raw Evidence
```

### Detection Viewer

Detection Engine에서 생성된 보안 Event를 조회합니다.

```text
Network Recon
Web Attack Attempt
Suspicious Host Activity
Outbound Network Event
```

### Incident 목록 및 상세 화면

생성된 Incident를 조회하고 상세 정보를 확인할 수 있도록 합니다.

```text
Incident ID
Start / End Time
Source IP
Target Host
Severity
관련 Detection Event
Correlation Reason
Confidence
Evidence
```

### Attack Timeline

Incident 내부 Event를 시간 순서대로 표현합니다.

```text
14:01 Network Recon
14:04 Web Attack Attempt
14:06 Suspicious Host Activity
14:08 Outbound Network Event
```

### Reconstructed Attack Path

주요 Entity 사이의 관계를 Graph 형태로 표현합니다.

```text
External IP
     ↓
Web Server
     ↓
Process
     ↓
External Host
```

Cytoscape.js 등의 Graph Visualization Library를 검토할 수 있습니다.

### Evidence Viewer

Incident 또는 Detection 결과에서 원본 Evidence를 확인할 수 있도록 합니다.

```text
Suricata Event
Nginx Access Log
auditd Event
```

분석 결과와 실제 로그를 함께 확인할 수 있도록 구성합니다.

### Backend API 연동

Backend 담당이 제공하는 API를 이용하여 실제 분석 데이터를 화면에 표시합니다.

Backend 개발이 완료되기 전에는 Mock Data를 이용하여 UI 개발을 먼저 진행할 수 있습니다.

```json
{
  "incident_id": 1,
  "source_ip": "203.0.113.10",
  "events": [
    "NETWORK_RECON",
    "WEB_ATTACK_ATTEMPT",
    "SUSPICIOUS_HOST_ACTIVITY"
  ]
}
```

## 주요 산출물

```text
React Dashboard
Event / Log Viewer
Detection Viewer
Incident List
Incident Detail UI
Attack Timeline
Reconstructed Attack Path
Evidence Viewer
Backend API 연동
```

---

# 역할 간 연결 관계

네 역할은 각각 독립적인 결과물을 만드는 것이 아니라 하나의 Pipeline을 분담합니다.

```text
Telemetry / Lab
실제 환경 및 로그 생성
        ↓
Backend / Data
Parsing / Normalization / Storage
        ↓
Detection / Correlation
Detection / Correlation / Incident Reconstruction
        ↓
Backend / Data
API 제공
        ↓
Frontend / Visualization
Dashboard / Timeline / Attack Path / Evidence
```

실제 개발에서는 모든 역할이 완전히 순차적으로 진행되지는 않습니다.

예를 들어:

- Frontend 담당은 Backend 완성 전 Mock Data로 UI 개발 가능
- Detection 담당은 Raw Log 샘플이 확보되면 Rule 설계 시작 가능
- Backend 담당은 초기 Event Schema를 기준으로 Database와 API 구조 설계 가능
- Telemetry 담당은 다른 기능 개발 중에도 Scenario와 로그 품질을 지속적으로 검증

따라서 각 담당자는 주 담당 영역을 책임지되, 전체 Pipeline의 연결을 기준으로 서로 협업하는 것을 원칙으로 합니다.

---

# 역할별 핵심 요약

| 역할                     | 핵심 책임                                                    |
| ------------------------ | ------------------------------------------------------------ |
| Telemetry / Lab          | 실습 환경 구축, Test Web App, Nginx·auditd·Suricata 구성, Scenario B 재현 및 Raw Log 생성 |
| Detection / Correlation  | Detection Rule, Event Correlation, Correlation Reason, Incident Reconstruction 및 검증 |
| Backend / Data           | Parser, Normalization, Event Schema, PostgreSQL, Evidence 구조, FastAPI API |
| Frontend / Visualization | Dashboard, Event/Detection/Incident UI, Timeline, Attack Path, Evidence Visualization |

---

## 공통 원칙

> 각 담당자의 목표는 자신의 모듈만 완성하는 것이 아니라, 실습 환경에서 발생한 Raw Log가 최종 Incident 분석 화면까지 정상적으로 전달되고 하나의 침해사고 흐름으로 재구성되도록 만드는 것입니다.
