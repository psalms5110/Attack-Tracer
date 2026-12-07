# Attack Tracer

Incident Log Analysis & Attack Path Visualization Platform

침해사고 로그 분석 및 공격 추적 플랫폼

Attack Tracer는 웹 서버, 네트워크 및 호스트에서 수집된 보안 로그를 통합 분석하고, 서로 연관된 보안 이벤트를 침해사고 후보로 재구성하는 플랫폼이다. 규칙 기반 탐지와 증거 기반 상관분석을 통해 공격의 흐름을 파악하고, 분석 결과를 Timeline과 Attack Path로 시각화한다.

[Quick Start](#quick-start) · [User Guide](USER_GUIDE.md) · [Documentation](docs/README.md) · [Validation](docs/validation.md)

## Overview

침해사고가 발생했을 때 공격의 흔적은 여러 시스템에 분산되어 기록된다. 네트워크 정찰은 IDS 로그에, 웹 공격 시도는 웹 서버 로그에, 프로세스 실행은 호스트 감사 로그에 남을 수 있다. 개별 로그만으로는 이러한 활동의 연관성과 사건의 전체 맥락을 파악하기 어렵다.

Attack Tracer는 서로 다른 형식의 로그를 공통 이벤트 모델(Common Event Schema)로 정규화하고, 탐지 규칙과 이벤트 간의 관계를 분석하여 침해사고 후보를 구성한다. 분석 과정에서 사용된 이벤트와 증거 참조를 보존하므로, 사용자는 결과뿐 아니라 해당 결과가 도출된 근거도 확인할 수 있다.

핵심 설계 원칙은 관측된 사실(Observed)과 분석에 의해 추론된 관계(Inferred)를 구분하는 것이다. 시간이나 IP가 일치한다는 이유만으로 공격의 인과관계를 확정하지 않으며, 충분한 증거가 없는 관계는 미확정 상태로 유지한다.

## Key Features

| Feature | Description |
| --- | --- |
| Multi-source Log Analysis | Nginx, Suricata EVE JSON, Linux auditd 등 서로 다른 로그 소스의 분석 |
| Event Normalization | 소스별 로그를 공통 이벤트 구조로 변환하고 원본 증거 참조 보존 |
| Rule-based Detection | 네트워크 정찰, 웹 공격 시도, 의심 호스트 활동 및 Outbound 활동 탐지 |
| Event Correlation | 시간·호스트·프로세스·네트워크 Flow 및 검토된 증거에 기반한 관계 분석 |
| Incident Reconstruction | 관련 Event, Detection 및 Correlation Reason을 하나의 Incident 후보로 구성 |
| Attack Timeline | 관측 이벤트의 시각과 순서를 기반으로 사건의 흐름 조회 |
| Attack Path | 노드와 연결 관계를 이용한 추정 공격 경로 시각화 및 근거 추적 |
| Evidence Traceability | 탐지 및 상관분석 결과에서 관련 Event와 Evidence Metadata로 역추적 |
| Analysis Dashboard | 통계, 필터링, 목록 및 상세 조회를 제공하는 웹 기반 분석 인터페이스 |

## System Architecture

```text
  Nginx              Suricata EVE          Linux auditd
  Web Logs           Network / IDS        Host Audit
      │                    │                   │
      └────────────────────┼───────────────────┘
                           ▼
                  Collection & Parsing
                           │
                           ▼
                 Common Event Schema
                           │
                           ▼
                 Rule-based Detection
                           │
                           ▼
          Event Correlation & Evidence Validation
                           │
                           ▼
                 Incident Reconstruction
                           │
                           ▼
                      PostgreSQL
                           │
                           ▼
                  FastAPI (Read-only)
                           │
                           ▼
                       React UI
             ┌─────────────┼─────────────┐
             ▼             ▼             ▼
        Event / Evidence  Timeline    Attack Path
```

로그 수집 및 정규화, 탐지·상관분석, 저장 및 조회, 시각화의 역할을 분리하여 각 모듈을 독립적으로 검증할 수 있도록 구성했다. PostgreSQL에 저장된 분석 결과는 FastAPI를 통해 제공하며, React 인터페이스에서는 이벤트와 탐지 결과, Incident 및 관련 증거를 탐색한다.

세부 처리 구조와 데이터 계약은 [Technical Design](docs/scenario-b-technical-design.md) 및 [Specifications](docs/specs/README.md)을 참고한다.

## Detection & Correlation

### Supported Log Sources

| Source | Analysis Target |
| --- | --- |
| Nginx | HTTP 요청, URI, Method, Status 등 웹 접근 기록 |
| Suricata | Network Flow, HTTP 및 IDS Alert 이벤트 |
| Linux auditd | 프로세스 실행 등 호스트 감사 이벤트 |

인증 및 시스템 로그는 후속 확장 대상이며, 현재 주요 분석 경로는 위 세 로그 소스를 중심으로 구성되어 있다.

### Detection Rules

| Rule ID | Category | Detection Scope |
| --- | --- | --- |
| DET-001 | Network Reconnaissance | TCP Flow의 목적지 포트 분포에 기반한 정찰 의심 활동 |
| DET-002 | Web Attack Attempt | 지정된 웹 요청 경로 및 입력 조건의 SQL Injection 의심 지표 |
| DET-003 | Suspicious Host Activity | 검토된 서비스 실행 문맥에서의 지정 호스트 실행 활동 |
| DET-004 | Outbound Network Activity | 검토된 네트워크 구획과 Endpoint 조건에 해당하는 Outbound Flow |

규칙 일치는 의심 활동에 대한 분석 결과이며 공격 성공 판정이 아니다. 현재 규칙은 검증된 입력 조건과 실습 범위에 맞춰 구현되어 있으며, 모든 공격 유형을 포괄하는 범용 탐지 엔진을 의미하지 않는다.

### Incident Analysis

대표 분석 시나리오는 Web-to-Host Activity(Scenario B)이다.

```text
Network Reconnaissance
          ↓
Web Attack Attempt
          ↓
Suspicious Host Activity
          ↓
Outbound Network Activity
          ↓
Incident Candidate
```

각 단계의 관측 이벤트를 검토된 관계 근거와 연결하여 Incident 후보를 구성한다. Timeline은 이벤트의 시간적 흐름을 제공하고, Attack Path는 관측 또는 추론된 관계를 시각화한다. 위 흐름은 분석 모델이며 실제 전체 공격의 인과관계가 실측으로 확인되었다는 의미는 아니다.

## Analysis Interface

| View | Description |
| --- | --- |
| Dashboard | 전체 분석 결과 및 Log Source·Rule·Severity 분포 |
| Events | 정규화 이벤트 검색, 필터링 및 상세 정보 |
| Detections | 규칙별 탐지 결과와 관련 이벤트 조회 |
| Incidents | 침해사고 후보, 상태 및 Correlation Reason 확인 |
| Timeline | Incident에 연결된 이벤트의 시간 순서 조회 |
| Attack Path | Observed / Inferred 관계 그래프 및 연결 근거 탐색 |
| Evidence | 원본 증거 참조 및 허용된 Metadata 조회 |

화면별 사용 방법과 결과 해석 기준은 [User Guide](USER_GUIDE.md)에 정리되어 있다.

## Quick Start

별도의 AWS 서버나 운영 데이터베이스 없이 개인 PC에서 Attack Tracer의 통합 분석 화면을 실행할 수 있다. 독립 Local Demo는 Docker Compose를 통해 PostgreSQL, FastAPI, React Web 환경을 구성하며, 사전에 준비된 합성 분석 데이터를 사용한다.

Requirements: Git, Docker Engine + Compose v2 또는 Docker Desktop(Linux containers), 이미지 다운로드를 위한 인터넷 연결.

### 1. Clone the repository

```bash
git clone --branch main https://github.com/psalms5110/Attack-Tracer.git
cd Attack-Tracer
```

### 2. Start the local environment

개인 PC의 로컬 Docker context인지 확인하고, 동일 스택 및 18080 포트 충돌이 없는 경우에 실행한다.

```bash
docker context show
docker compose -f demo/compose.yaml config --quiet
docker compose -f demo/compose.yaml ps -a
docker compose -f demo/compose.yaml up --build -d --wait --wait-timeout 180
```

### 3. Open Attack Tracer

[http://127.0.0.1:18080/?source=local](http://127.0.0.1:18080/?source=local)

상단의 Local API (read-only) 모드를 확인한다. 웹 서비스만 Loopback에 게시되며 PostgreSQL과 API의 호스트 포트는 외부에 게시되지 않는다.

기본 합성 데이터에서는 다음 분석 결과를 확인할 수 있다.

| Analysis Result | Expected Value |
| --- | ---: |
| Events | 8 |
| Detections | 5 |
| Incidents | 1 |
| Correlation Reasons | 4 |
| Timeline Events | 8 |
| Attack Path | 9 Nodes / 11 Edges |

### 4. Stop the environment

```bash
docker compose -f demo/compose.yaml down
```

자신이 실행한 독립 스택만 종료한다. 임시 PostgreSQL 데이터는 종료 시 소멸한다.

설치, 오류 대응 및 통합 검증 절차는 [Integration Guide](docs/integration-guide.md)와 [Local Demo](demo/README.md)를 참고한다.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Languages | Python, JavaScript |
| Telemetry | Nginx, Suricata EVE JSON, Linux auditd |
| Host / Network Evidence | Linux procfs, bpftrace/eBPF, conntrack, Netlink |
| Backend | FastAPI, Uvicorn, SQLAlchemy Core, psycopg |
| Database | PostgreSQL, JSONB |
| Frontend | React, React Router, Vite, Tailwind CSS, Phosphor Icons |
| Visualization | React/CSS charts, SVG Attack Path |
| Lab | Linux, AWS EC2, Docker, Tailscale, DVWA |
| Testing & CI | Python unittest, pytest, JSON Schema, Node test, Chromium, GitHub Actions |
| Local Environment | Docker Compose |

## Validation

Attack Tracer는 모듈별 회귀 테스트, 데이터 계약 검사, 제한된 실환경 관측 및 격리 합성 통합 테스트를 통해 검증했다.

| Verification | Result |
| --- | --- |
| Detection / Correlation | 797 Python tests passed |
| Backend / Ingestion | 79 Python tests passed |
| Lab | 31 Python tests passed |
| Data Contracts | JSON Schema 예제 및 Cross-reference 검사 통과 |
| Frontend | Production build 성공, lint 오류 0건(경고 3건) |
| Integration CI | Detection, Quality, PostgreSQL/API, Local Demo 4개 Workflow 성공 ([PR #3](https://github.com/psalms5110/Attack-Tracer/pull/3)) |

Python 회귀 테스트 총 907개는 기록된 로컬 검증 기준의 결과다. 통합 CI와 개별 실환경 관측은 별도의 검증 범위로 구분한다. 테스트 통과율은 탐지 정확도나 공격 식별 성능을 의미하지 않는다.

현재 실제 동일 Run에서의 전체 Scenario B 인과관계, 독립 Ground Truth 기반 정량 탐지 정확도, 운영 인증·인가 및 운영 배포는 검증되지 않았다. Attack Tracer는 연구·분석 목적의 플랫폼이며 완성형 Enterprise SIEM 또는 자동 공격 차단 시스템이 아니다.

상세 검증 근거와 제한 사항은 [Validation & Limitations](docs/validation.md) 및 [Technical Records](docs/technical/README.md)에 정리되어 있다.

## Repository Structure

```text
Attack-Tracer/
├── backend/                 # Parsing, normalization, persistence, API
├── detection-correlation/   # Detection rules, correlation, evaluation
├── frontend/                # React analysis interface
├── lab/                     # Controlled experiments and sanitized samples
├── demo/                    # Standalone synthetic integration environment
├── docs/                    # Architecture, specifications and development records
│   ├── detection/
│   ├── correlation/
│   ├── data/
│   ├── specs/
│   ├── evaluation/
│   ├── progress/
│   ├── technical/
│   └── history/
├── USER_GUIDE.md
└── README.md
```

## Documentation

| Document | Description |
| --- | --- |
| [Documentation Index](docs/README.md) | 전체 기술 문서 안내 |
| [Project Overview](docs/project-overview.md) | 프로젝트 목적 및 전체 시스템 구성 |
| [Project Scope](docs/project-scope.md) | 지원 범위와 보안 경계 |
| [User Guide](USER_GUIDE.md) | 사용자 인터페이스 및 분석 결과 해석 |
| [Integration Guide](docs/integration-guide.md) | 설치, 실행 및 통합 검증 |
| [Technical Design](docs/scenario-b-technical-design.md) | 탐지·상관분석 및 증거 기반 재구성 설계 |
| [Specifications](docs/specs/README.md) | 데이터 모델 및 API 계약 |
| [Validation & Limitations](docs/validation.md) | 검증 결과 및 기술적 한계 |
| [Development Progress](docs/progress/README.md) | 개발 이력 |
| [Technical Records](docs/technical/README.md) | 구현·실험·문제 해결 상세 기록 |

## Security Considerations

Attack Tracer의 공격성 실험은 소유하거나 명시적으로 허가받은 격리 환경에서만 수행한다. 취약 실습 서비스나 Evidence API를 공개 인터넷에 직접 노출하지 않으며, 개인정보·인증정보·민감한 원본 로그는 저장소에 포함하지 않는다.

독립 Local Demo는 합성 자료를 사용한다. 실제 데이터의 분석 및 운영 배포에는 별도의 접근 통제, 데이터 검토 및 검증이 필요하다.

## Future Development

- 추가 로그 소스 및 탐지 규칙 지원
- MITRE ATT&CK Mapping
- 독립 Ground Truth 기반 실측 평가 확대
- 증거 검증 및 공격 경로 분석 고도화
- 운영 환경의 접근 통제와 배포 안정성 개선

위 항목은 향후 확장 방향이며 현재 구현 완료 기능과 구분한다.
