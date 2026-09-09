# 2026-fall-semester-capstone
2026 Fall Semester Capstone Design Project 

# Incident Log Analysis & Attack Trace Platform

침해사고 로그 분석 및 공격 추적 플랫폼

## Overview

본 프로젝트는 서버, 웹, 네트워크 및 보안 장비에서 발생하는 다양한 로그를 수집하고 분석하여 침해사고의 흔적과 공격자의 행동 흐름을 추적하고 시각화하는 보안 분석 플랫폼입니다.

단순히 개별 로그를 조회하는 것을 넘어, 서로 다른 로그에서 발생한 이벤트를 연결하여 하나의 Incident로 구성하고 공격의 전체 흐름을 재구성하는 것을 목표로 합니다.

## Project Goal

실제 침해사고에서는 공격 흔적이 하나의 로그에만 남지 않고 여러 시스템에 분산되어 기록될 수 있습니다.

본 프로젝트는 다음과 같은 과정을 통해 분산된 로그를 하나의 공격 흐름으로 분석하는 것을 목표로 합니다.

```text
Log Collection
      ↓
Parsing & Normalization
      ↓
Security Event Detection
      ↓
Event Correlation
      ↓
Incident Reconstruction
      ↓
Attack Timeline / Attack Path
      ↓
Visualization
```

## Core Features

현재 고려 중인 주요 기능은 다음과 같습니다.

- Log Collection
  - 서버, 웹, 네트워크 및 보안 로그 수집
- Log Parsing & Normalization
  - 서로 다른 로그 형식을 공통된 형태로 변환
- Security Event Detection
  - 주요 공격 및 이상 행위 탐지
- Event Correlation
  - 시간, IP, Host, User 등의 정보를 기반으로 관련 이벤트 연결
- Incident Reconstruction
  - 연관된 이벤트를 하나의 침해사고 단위로 구성
- Attack Timeline
  - 공격자의 행동을 시간 순서대로 재구성
- Attack Path Visualization
  - 공격자가 어떤 시스템을 거쳐 이동했는지 시각화
- MITRE ATT&CK Mapping
  - 탐지된 공격 이벤트를 MITRE ATT&CK Technique과 연계

## Target Log Sources

현재 다음과 같은 로그를 우선적으로 고려하고 있습니다.

```text
Linux System / Authentication Logs
Web Server Logs
Network / IDS Logs
```

예상 대상:

- Linux
- Nginx / Apache
- Suricata IDS

분석 대상은 프로젝트 진행 상황에 따라 변경되거나 확장될 수 있습니다.

## Detection Scope

초기 단계에서는 다음과 같은 공격 및 이상 행위를 탐지 대상으로 고려하고 있습니다.

- Port Scan
- SSH Brute Force
- Abnormal Login
- SQL Injection
- Command Injection

탐지 방식과 대상 공격은 추후 테스트 환경 및 구현 범위에 따라 확정할 예정입니다.

## Core Concept

본 프로젝트의 핵심은 단순한 Log Monitoring 또는 Dashboard 구축이 아닙니다.

다음과 같은 분석 흐름을 구현하는 것을 핵심 목표로 합니다.

```text
Detection
    ↓
Correlation
    ↓
Incident Reconstruction
    ↓
Attack Tracking
```

즉,

```text
"What happened?"
```

뿐만 아니라

```text
"How did the attack progress?"
```

까지 분석할 수 있는 시스템을 목표로 합니다.

## Expected Architecture

현재 구상 중인 전체 구조는 다음과 같습니다.

```text
[Log Sources]

Linux Server
Web Server
Suricata IDS

      ↓

[Log Collection]

      ↓

[Parsing / Normalization]

      ↓

[Detection Engine]

      ↓

[Correlation Engine]

      ↓

[Incident Management]

      ↓

[Database / Backend]

      ↓

[Dashboard]

 ├─ Log Viewer
 ├─ Security Events
 ├─ Incidents
 ├─ Attack Timeline
 └─ Attack Graph
```

세부 구조는 팀 회의 및 개발 과정에서 변경될 수 있습니다.

## Expected Tech Stack

현재 검토 중인 기술 스택입니다.

```text
Language        Python
Backend         FastAPI
Database        PostgreSQL
Web Server      Nginx
Network IDS     Suricata
Frontend        React
Container       Docker
Version Control Git / GitHub
```

위 기술 스택은 확정 사항이 아니며 프로젝트 설계 및 팀원별 역할에 따라 변경될 수 있습니다.

## MVP

프로젝트의 기본 목표는 다음 기능까지 구현하는 것입니다.

```text
Log Collection
      ↓
Log Parsing / Normalization
      ↓
4~5 Security Event Detection Rules
      ↓
Event Correlation
      ↓
Incident Generation
      ↓
Attack Timeline
      ↓
Attack Path Visualization
```

## Future Improvements

핵심 기능 개발이 원활하게 진행될 경우 다음 기능을 추가적으로 고려합니다.

- MITRE ATT&CK Auto Mapping
- Risk / Severity Scoring
- Incident Report Generation
- Detection Performance Evaluation
- Elasticsearch 기반 로그 검색
- Attack Scenario Expansion
- LLM-based Security Analysis Assistant

LLM 기능은 기본 구현 범위가 아닌 Optional / Future Feature로 고려합니다.

## Project Status

```text
Status: Planning & Design
```

현재 프로젝트 초기 기획 및 설계 단계입니다.

세부 기능, 기술 스택, 역할 분담, 테스트 환경 및 개발 일정은 팀 회의를 통해 확정할 예정입니다.

## Team

```text
Team Size: 4
```

2026 Fall Semester  
Industry-Academic Capstone Design Project
