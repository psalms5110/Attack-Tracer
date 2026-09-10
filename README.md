# Incident Log Analysis & Attack Trace Platform

침해사고 로그 분석 및 공격 추적 플랫폼

> 2026 Fall Semester Capstone Design Project  
> Status: Planning & Design

## Overview

본 프로젝트는 Linux 서버, 웹 서버, 네트워크/IDS 등 서로 다른 위치에서 발생하는 보안 로그를 수집·정규화하고, 규칙 기반 탐지와 이벤트 연관 분석을 통해 하나의 침해사고(Incident) 흐름으로 재구성하는 보안 분석 플랫폼입니다.

단순히 로그를 모아 검색하거나 그래프로 보여주는 데서 끝나지 않고, 각 탐지 결과의 근거를 유지한 상태에서 관련 이벤트를 연결하여 공격 타임라인과 추정 공격 경로를 시각화하는 것을 핵심 목표로 합니다.

## Core Objective

```text
Log Collection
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

본 프로젝트에서 Attack Path는 로그를 통해 관측된 사실과 연관 분석 결과를 바탕으로 재구성한 공격 흐름을 의미합니다. 로그만으로 확인할 수 없는 인과관계를 사실로 단정하지 않고, 어떤 근거로 이벤트가 연결되었는지 함께 제공하는 방향으로 설계합니다.

## MVP Scope

3~4개월 안에 안정적으로 완성할 기본 범위는 다음과 같습니다.

- 4종의 핵심 로그 소스 수집
  - Linux authentication / system logs
  - Linux auditd logs
  - Nginx access logs
  - Suricata EVE JSON
- 공통 이벤트 스키마 기반 Parsing & Normalization
- 약 5종의 설명 가능한 Rule-based Detection
- 시간, IP, Host, User 등의 정보를 이용한 Event Correlation
- 연관 이벤트의 Incident 단위 구성
- Attack Timeline 생성
- Reconstructed Attack Path / Attack Graph 시각화
- 탐지 및 연관 분석 결과에 대한 테스트와 성능 평가

## Initial Detection Scope

초기 탐지 범위는 지나치게 넓히지 않고 다음 항목을 우선적으로 검토합니다.

- Port Scan
- SSH Brute Force
- Repeated Failure 이후의 Suspicious Login Success
- Web Attack Attempt
  - SQL Injection
  - Path Traversal
  - Command Injection 패턴 등
- Suspicious Host Activity
  - 웹 서비스 계정의 비정상 프로세스/쉘 실행 등

웹 로그만으로 공격 성공 여부를 단정하지 않고, 웹 요청 로그와 host/network telemetry가 함께 확인될 때 Incident의 후속 단계로 연결하는 것을 기본 원칙으로 합니다.

## Expected Architecture

```text
[Lab / Log Sources]

Nginx Web Server
Linux Auth / System
Linux auditd
Suricata IDS
       │
       ▼
[Collector / Ingestion]
       │
       ▼
[Parser / Normalizer]
       │
       ▼
[PostgreSQL]
 Raw Event + Normalized Fields
       │
       ├──────────────┐
       ▼              ▼
[Detection Engine] [Log Search]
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
 ├─ Log / Evidence Viewer
 ├─ Detection Events
 ├─ Incident Timeline
 └─ Attack Graph
```

## Event Model

핵심 필드는 공통 컬럼으로 정규화하고, 원본 로그와 소스별 추가 필드는 JSON 형태로 함께 보존하는 방식을 고려합니다.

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
  "event_category": "",
  "event_action": "",
  "severity": "",
  "raw_event": {}
}
```

## Correlation Strategy

연관 분석은 단순히 동일 IP라는 이유만으로 이벤트를 하나의 공격으로 묶지 않습니다.

다음 정보를 조합하여 연관 점수 또는 규칙을 적용하는 방식을 기본으로 합니다.

- 시간적 근접성
- Source / Destination IP
- Host
- User
- Flow / Session 정보
- 탐지 이벤트의 순서와 유형

Incident에는 연결된 이벤트뿐 아니라 `correlation reason`과 `confidence`를 저장하여 왜 같은 공격 흐름으로 판단했는지 확인할 수 있도록 설계합니다.

## Expected Tech Stack

현재 검토 중인 기술 스택이며 개발 과정에서 변경될 수 있습니다.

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

Elasticsearch/OpenSearch는 기본 범위에 포함하지 않고, PostgreSQL 기반 MVP가 안정적으로 완성된 이후 필요성이 확인될 경우 확장 기능으로 검토합니다.

## Validation

프로젝트 결과는 단순 시연으로 끝내지 않고 재현 가능한 테스트 시나리오를 이용해 검증합니다.

예상 검증 항목:

- Parser 정상 동작 여부
- Detection Precision / Recall / F1-score
- False Positive / False Negative 분석
- Incident에 올바른 이벤트가 포함되는지 여부
- 예상 Attack Timeline과 실제 재구성 결과 비교
- 로그 재생 시 처리 시간 및 탐지 지연 측정

## Roadmap

```text
Weeks 1–2   요구사항 / 실습 환경 / 공통 스키마 확정
Weeks 3–5   로그 수집 / Parser / PostgreSQL 저장
Weeks 6–7   Detection Rules 구현 및 단위 테스트
Weeks 8–9   Correlation Engine / Incident Model
Weeks 10–11 Timeline / Attack Graph / Dashboard
Week 12     MVP 통합 및 기능 동결
Weeks 13–14 공격 시나리오 검증 / 성능 평가 / 문서화
Weeks 15–16 Buffer + 선택적 확장 기능
```

12주 안에 핵심 MVP를 완성하는 것을 우선하고, 남은 기간은 안정화와 평가에 사용합니다. 확장 기능은 핵심 기능이 안정적으로 동작할 때만 추가합니다.

## Future Improvements

- MITRE ATT&CK Mapping
- Risk / Severity Scoring 고도화
- Incident Report Generation
- Elasticsearch / OpenSearch 기반 로그 검색 확장
- Detection Rule 관리 기능
- 추가 Attack Scenario
- LLM-based Security Analyst Assistant

LLM은 공격 탐지의 핵심 엔진이 아니라, 완성된 Incident 데이터를 기반으로 사고 요약·대응 가이드·자연어 질의를 지원하는 선택적 확장 기능으로 고려합니다.

## Project Success Criteria

프로젝트의 성공 기준은 화려한 대시보드가 아니라 다음 흐름이 실제 데이터로 재현되는 것입니다.

```text
Observed Logs
    ↓
Explainable Detection
    ↓
Evidence-based Correlation
    ↓
Incident Reconstruction
    ↓
Timeline / Attack Graph
```

최종 시연에서는 최소 2개의 다단계 공격 시나리오와 정상/잡음 데이터를 이용하여 탐지와 연관 분석 결과를 검증하는 것을 목표로 합니다.

## Documentation

- [Project Overview & Development Plan](docs/project-overview.md)

## Team

```text
Team Size: 4
Semester: 2026 Fall
```
