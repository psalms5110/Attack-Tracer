# Incident Log Analysis & Attack Trace Platform

침해사고 로그 분석 및 공격 추적 플랫폼

> 2026 Fall Semester Capstone Design Project
> Status: Planning & Design

## Overview

본 프로젝트는 Network, Web, Host 등 서로 다른 영역에서 발생하는 로그를 수집·정규화하고, Rule-based Detection과 Event Correlation을 통해 관련 Event를 하나의 Incident 흐름으로 재구성하는 침해사고 분석 플랫폼입니다.

단순히 로그를 수집하거나 개별 탐지 결과를 나열하는 것에 그치지 않고, 서로 다른 시스템에 분산된 Event 사이의 관계를 분석하여 Attack Timeline과 Reconstructed Attack Path 형태로 표현하는 것을 목표로 합니다.

또한 분석 결과가 어떠한 근거를 통해 생성되었는지 확인할 수 있도록 Correlation Reason과 원본 Evidence를 함께 유지하는 구조를 지향합니다.

---

## Core Objective

```text
Raw Logs
    ↓
Parsing
    ↓
Normalization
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

본 프로젝트에서 Attack Path는 로그를 통해 관측된 사실과 Event Correlation 결과를 바탕으로 재구성한 공격 흐름을 의미합니다.

로그만으로 확인할 수 없는 인과관계를 사실로 단정하지 않고, 어떠한 근거를 통해 Event가 연결되었는지를 함께 제공하는 방향으로 설계합니다.

---

## Validation Scenario

현재 프로젝트의 대표 검증 시나리오로 `Scenario B. Web-to-Host Activity`를 사용합니다.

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

Scenario B의 핵심은 특정 공격 기법 하나를 구현하는 것이 아니라 다음과 같이 서로 다른 보안 영역의 Event를 하나의 흐름으로 연결하는 것입니다.

```text
Network
   ↓
Web
   ↓
Host
   ↓
Network
```

세부 공격 방식과 Detection Rule은 실습 환경 및 실제 생성되는 로그를 기준으로 조정할 수 있습니다.

Scenario B 자체를 프로그램 로직에 고정하지 않고, 공통 Event Schema와 Detection / Correlation Rule을 기반으로 향후 다른 Scenario에도 확장할 수 있도록 설계합니다.

---

## Lab Environment

Scenario B를 재현하고 실제 분석 데이터를 생성하기 위해 별도의 실습 환경을 구성합니다.

```text
[Test / Attack Client]
        │
        │ Network / HTTP Traffic
        ▼
[Network Monitoring]
    Suricata
        │
        ▼
[Ubuntu Test Server]
 ├─ Nginx
 ├─ Test Web Application
 └─ auditd
        │
        │ Raw Logs
        ▼
[Analysis Platform]
```

### Test Web Application

Ubuntu 서버에는 Scenario B를 재현하기 위한 간단한 Test Web Application을 구성합니다.

해당 Web Application은 실제 서비스용 웹사이트를 개발하는 것이 목적이 아니라 다음과 같은 실험 환경을 제공하는 역할을 합니다.

```text
정상 HTTP Request 발생
Web Attack Attempt 재현
Host Activity 발생
Nginx / auditd Log 생성
```

따라서 Test Web Application은 필요한 기능만 포함하는 최소한의 형태로 구성합니다.

분석 플랫폼에서 사용하는 Frontend Dashboard와 Test Web Application은 서로 다른 목적의 프로그램입니다.

---

## Core Log Sources

현재 Scenario B를 기준으로 다음 데이터 소스를 중심으로 분석 환경을 구성합니다.

### Suricata

Network 영역의 데이터를 담당합니다.

주요 분석 대상:

```text
Source / Destination IP
Source / Destination Port
Network Flow
IDS Alert
Network Recon
Outbound Network Activity
```

### Nginx

Web 영역의 데이터를 담당합니다.

Access Log를 이용하여 다음과 같은 HTTP Request 정보를 분석합니다.

```text
Timestamp
Source IP
HTTP Method
Request URI
Status Code
User-Agent
```

### auditd

Host 영역의 데이터를 담당합니다.

Scenario B에서 Web Request 이후 실제 서버 내부에서 발생하는 행위를 확인하기 위해 활용합니다.

주요 분석 대상:

```text
Process
Command
Executable
User / UID
File Activity
필요한 System Activity
```

### Linux Authentication / System Logs

Scenario B 구현 과정에서 인증 또는 시스템 상태와 관련된 추가 근거가 필요한 경우 보조 데이터로 활용할 수 있습니다.

현재 핵심 분석 흐름은 Suricata, Nginx, auditd를 중심으로 구성합니다.

---

## Analysis Pipeline

### 1. Log Collection

Nginx, auditd, Suricata 등에서 생성되는 Raw Log를 수집합니다.

```text
Nginx Access Log
auditd Log
Suricata EVE JSON
```

### 2. Parsing

각 로그 형식에 맞는 Parser를 이용하여 분석에 필요한 Field를 추출합니다.

```text
timestamp
src_ip
dst_ip
host
user
process
event_type
...
```

### 3. Normalization

서로 다른 로그에서 추출한 데이터를 공통 Event Schema로 변환합니다.

예를 들어 로그마다 서로 다른 이름으로 표현되는 Source IP 정보를 공통된 `src_ip` Field로 처리합니다.

### 4. Rule-based Detection

정규화된 Event를 대상으로 사전에 정의한 Rule을 이용하여 보안적으로 의미 있는 Event를 탐지합니다.

### 5. Event Correlation

탐지된 Event 사이의 관계를 분석합니다.

주요 판단 요소는 다음과 같습니다.

```text
Temporal Proximity
Source / Destination IP
Host
User
Process
Flow / Session
Event Type
Event Order
```

### 6. Incident Reconstruction

서로 관련성이 있다고 판단된 Event를 하나의 Incident로 구성합니다.

### 7. Visualization

Incident 내부의 Event를 다음 형태로 표현합니다.

```text
Attack Timeline
Reconstructed Attack Path
Evidence Viewer
```

---

## Detection Scope

현재 Scenario B를 기준으로 다음 Event를 우선적으로 검토합니다.

### Network Recon / Port Scan

짧은 시간 동안 동일 Source에서 여러 Port 또는 Service를 탐색하는 Network Activity를 분석합니다.

### Web Attack Attempt

Nginx Access Log에서 공격성이 의심되는 HTTP Request를 탐지합니다.

검토 가능한 예:

```text
SQL Injection Pattern
Path Traversal Pattern
Command Injection Pattern
```

단, 공격성 Request가 관측되었다는 사실만으로 실제 서버 침해 성공을 판단하지 않습니다.

### Suspicious Host Activity

Web Attack Attempt 이후 auditd 등에서 관측되는 Host 내부의 의심스러운 Process 또는 Command Activity를 분석합니다.

### Outbound Network Event

Host Activity 이후 서버에서 외부 시스템으로 발생하는 Network Connection을 분석합니다.

세부 Rule은 실제 실습 환경에서 확보한 로그를 기반으로 설계·조정합니다.

---

## Event Model

핵심 Field는 공통 컬럼으로 정규화하고, 원본 로그와 Source별 추가 정보는 별도로 보존하는 구조를 고려합니다.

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

정규화된 정보만 저장하는 것이 아니라 원본 Event도 함께 보존하여 Detection 및 Correlation 결과에서 실제 Evidence까지 다시 확인할 수 있도록 합니다.

---

## Correlation Strategy

Event Correlation은 단순히 동일 IP라는 이유만으로 여러 Event를 하나의 공격으로 연결하지 않습니다.

다음 정보를 함께 이용하여 Event 사이의 연관성을 판단합니다.

```text
시간적 근접성
Source / Destination IP
Target Host
User
Process
Flow / Session
Detection Type
Event 발생 순서
```

예를 들어 다음 Event가 존재할 수 있습니다.

```text
14:01  Network Recon
14:04  Web Attack Attempt
14:06  Suspicious Host Activity
14:08  Outbound Network Event
```

이때 발생 시간, IP, Host 및 Event Sequence 등을 함께 분석하여 동일 Incident에 포함할 수 있는지를 판단합니다.

Incident에는 연결된 Event뿐만 아니라 `correlation_reason`과 필요 시 `confidence`를 함께 저장하여 분석 근거를 확인할 수 있도록 설계합니다.

---

## Expected Architecture

```text
┌──────────────────────────────────────┐
│          Lab Environment             │
│                                      │
│  Suricata     Nginx       auditd     │
│  Network      Web         Host       │
└──────┬──────────┬──────────┬─────────┘
       │          │          │
       └──────────┼──────────┘
                  ▼
           [Log Collection]
                  │
                  ▼
               [Parser]
                  │
                  ▼
             [Normalizer]
                  │
                  ▼
             [PostgreSQL]
                  │
          ┌───────┴────────┐
          │                │
          ▼                ▼
    [Log Search]     [Detection Engine]
                           │
                           ▼
                    [Correlation Engine]
                           │
                           ▼
                     [Incident Model]
                           │
                           ▼
                        [FastAPI]
                           │
                           ▼
                    [React Dashboard]
                 ┌─────────┼──────────┐
                 ▼         ▼          ▼
              Evidence   Timeline   Attack Path
```

---

## Expected Tech Stack

현재 검토 중인 기술 스택이며 실제 구현 과정에서 변경될 수 있습니다.

```text
Language        Python
Backend         FastAPI
Database        PostgreSQL

Host Telemetry  auditd
Web Server      Nginx
Network IDS     Suricata

Frontend        React
Visualization   Chart.js / Cytoscape.js

Container       Docker / Docker Compose
Version Control Git / GitHub
```

Elasticsearch / OpenSearch는 기본 구현 범위에 포함하지 않습니다.

PostgreSQL 기반 분석 구조가 안정적으로 완성된 이후 필요성이 확인될 경우 확장 기능으로 검토합니다.

---

## Validation

프로젝트 결과는 단순 시연으로 끝내지 않고 Scenario B와 정상·잡음 데이터를 이용하여 검증합니다.

주요 검증 항목은 다음과 같습니다.

```text
Parser 정상 동작 여부

Normalization 결과의 일관성

Detection Rule 동작 여부

False Positive / False Negative 분석

관련 없는 Event가 같은 Incident에 포함되는지 여부

Scenario B의 Event가 올바른 순서로 Correlation되는지 여부

Incident Timeline과 실제 Scenario 진행 순서 비교

Incident에서 원본 Evidence까지 추적 가능한지 여부
```

정상적인 Web Request와 일반적인 Network Traffic 등도 함께 사용하여 Detection과 Correlation이 정상 Event를 공격 흐름으로 잘못 판단하지 않는지 확인합니다.

---

## Roadmap

### September

```text
프로젝트 세부 범위 확정
Scenario B 설계
Ubuntu 실습 서버 구축
Test Web Application 제작
Nginx / auditd / Suricata 환경 구성
실제 로그 생성 및 분석
공통 Event Schema 설계
```

### October

```text
Log Collection
Parser 구현
Normalization 구현
PostgreSQL 저장 구조 개발
Rule-based Detection 구현
Detection 단위 테스트
```

### November

```text
Event Correlation 구현
Incident Model 구현
Incident Reconstruction
FastAPI Backend 개발
Frontend Dashboard 개발
Timeline / Attack Path 구현
```

### December

```text
전체 시스템 통합
Scenario B End-to-End Test
Benign / Noise Test
False Positive 및 Correlation 오류 분석
Detection / Correlation Rule 보완
오류 수정 및 안정화
최종 시연 환경 구성
문서화
```

---

## Project Success Criteria

프로젝트의 성공 기준은 지원하는 로그나 공격 종류의 수가 아니라 다음 분석 흐름이 실제 데이터에서 정상적으로 동작하는지 여부입니다.

```text
Observed Logs
      ↓
Explainable Detection
      ↓
Evidence-based Correlation
      ↓
Incident Reconstruction
      ↓
Timeline / Reconstructed Attack Path
      ↓
Evidence Review
```

최종적으로 Scenario B의 Network → Web → Host → Network 흐름을 재현하고, 서로 다른 데이터 소스에 기록된 Event가 하나의 Incident로 정상적으로 재구성되는지를 확인합니다.

또한 정상·잡음 데이터를 함께 사용하여 관련 없는 Event가 동일 Incident에 잘못 포함되지 않는지도 검증합니다.

---

## Future Improvements

핵심 기능이 안정적으로 완성된 이후 다음 기능을 확장 사항으로 검토할 수 있습니다.

```text
Scenario A. Authentication Attack
추가 Attack Scenario
MITRE ATT&CK Mapping
Risk / Severity Scoring 고도화
Incident Report Generation
Detection Rule 관리 기능
Elasticsearch / OpenSearch 기반 검색 확장
LLM-based Security Analyst Assistant
```

LLM 기능을 추가하는 경우 공격 Detection의 핵심 Engine으로 사용하는 것이 아니라, 완성된 Incident 데이터를 기반으로 사고 요약, 분석 지원, 대응 가이드 또는 자연어 질의 등을 제공하는 보조 기능으로 검토합니다.

---

## Documentation

* [Project Overview & Development Plan](docs/project-overview.md)
* [Project Scope](docs/project-scope.md)

---

## Team

```text
Team Size: 4
Semester: 2026 Fall
```

### Primary Roles

```text
1. Telemetry / Lab
2. Detection / Correlation
3. Backend / Data
4. Frontend / Visualization
```

각 담당자는 주 담당 영역을 중심으로 개발하되 Event Schema, Database, API, Detection / Correlation 결과 구조 등 여러 모듈에 영향을 주는 사항은 공동으로 검토합니다.
