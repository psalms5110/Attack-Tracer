# 침해사고 로그 분석 및 공격 추적 플랫폼

Incident Log Analysis & Attack Trace Platform

> 문서 목적: 팀 회의, 역할 분담, 구현 범위 확정 및 개발 일정 수립을 위한 프로젝트 기준 문서  
> 예상 기간: 3~4개월  
> 개발 인원: 4명  
> 현재 상태: Planning & Design

---

## 1. 프로젝트 개요

본 프로젝트는 서버, 웹, 네트워크 및 보안 장비에서 발생하는 다양한 로그를 수집하고 분석하여 침해사고의 흔적과 공격자의 행동 흐름을 추적하고 시각화하는 보안 분석 플랫폼을 구현하는 것을 목표로 한다.

실제 침해사고에서는 공격 흔적이 하나의 로그에 모두 남지 않는다. 네트워크 탐색은 IDS나 네트워크 로그에서 확인될 수 있고, 웹 공격 흔적은 웹 서버 접근 로그에 기록될 수 있으며, 로그인이나 권한 사용은 인증 로그에서, 프로세스 실행과 같은 host activity는 Linux audit 로그에서 확인될 수 있다.

따라서 개별 로그만 확인하는 것으로는 전체 공격 흐름을 파악하기 어렵다. 본 프로젝트에서는 서로 다른 로그를 공통된 구조로 정규화하고, 탐지된 이벤트를 시간·IP·Host·User 등의 정보를 기준으로 연관 분석하여 하나의 Incident로 구성한다. 이후 Incident에 포함된 이벤트를 시간 순서와 시스템 간 관계에 따라 재구성하여 Attack Timeline과 Reconstructed Attack Path로 시각화한다.

```text
로그 발생
↓
로그 수집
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

본 프로젝트의 핵심은 “로그를 많이 모으는 것”이 아니라 “서로 다른 로그에 흩어진 근거를 연결하여 설명 가능한 침해사고 흐름으로 재구성하는 것”이다.

---

## 2. 프로젝트 방향을 정할 때 보완해야 했던 문제

초기 계획은 전체적인 방향은 적절했지만 실제 구현 단계에서는 몇 가지 문제가 발생할 가능성이 있었다.

첫째, Linux 인증 로그와 웹 로그, IDS 로그만으로는 서버 내부에서 실행된 프로세스나 명령을 충분히 관찰하기 어렵다. 따라서 Command Execution이나 내부 행위를 추적한다고 표현하면서 이를 뒷받침할 telemetry가 부족할 수 있었다.

이를 보완하기 위해 Linux auditd를 host telemetry에 포함한다. auditd 로그를 통해 인증 로그만으로 부족했던 프로세스 실행, 권한 관련 이벤트 등 host-level evidence를 추가로 확보하는 방향으로 설계한다.

둘째, 여러 이벤트가 시간적으로 가깝거나 동일 IP에서 발생했다는 사실만으로 실제 인과관계를 확정할 수는 없다. 따라서 본 시스템의 Attack Path는 완전한 공격 인과관계를 증명하는 기능이 아니라, 관측된 로그와 연관 분석 규칙을 기반으로 공격 흐름을 재구성하는 기능으로 정의한다.

이를 위해 각 Incident에는 어떤 조건 때문에 이벤트가 연결되었는지를 나타내는 correlation reason과 confidence 정보를 함께 저장하는 것을 목표로 한다.

셋째, 프로젝트 범위를 지나치게 확장하면 3~4개월 동안 핵심 기능을 완성하지 못할 가능성이 있다. Elasticsearch, 대규모 스트리밍, MITRE ATT&CK 자동 매핑, LLM 등을 처음부터 필수 기능으로 포함하지 않고, 기본 MVP 완성 이후 추가할 수 있는 확장 기능으로 구분한다.

넷째, 단순히 기능이 동작하는 모습을 보여주는 것만으로는 보안 포트폴리오로서 기술적 깊이를 충분히 증명하기 어렵다. 따라서 프로젝트 후반부에 공격 시나리오와 정상 데이터를 이용한 Detection 및 Correlation 평가 과정을 포함한다.

---

## 3. 프로젝트 목표

본 프로젝트는 다음 네 가지 목표를 중심으로 진행한다.

### 3.1 로그 통합

서로 다른 시스템에서 발생하는 보안 로그를 수집하고 공통된 이벤트 구조로 변환하여 하나의 플랫폼에서 분석할 수 있도록 한다.

### 3.2 설명 가능한 공격 탐지

초기 단계에서는 Machine Learning이나 LLM이 아닌 Rule-based Detection을 사용한다.

탐지 결과에는 단순히 “공격”이라는 결과만 저장하는 것이 아니라 어떤 규칙이 어떤 로그에 적용되었는지 확인할 수 있도록 한다.

### 3.3 이벤트 연관 분석과 Incident 재구성

개별적으로 탐지된 이벤트를 시간, IP 주소, Host, User, Flow 등의 정보를 기준으로 연결한다.

연관된 이벤트를 하나의 Incident로 구성하고, 왜 같은 Incident로 묶였는지 근거를 제공하는 것을 목표로 한다.

### 3.4 공격 흐름 시각화

Incident 내부 이벤트를 시간 순서대로 구성하여 Attack Timeline을 생성하고, 공격자와 대상 시스템 사이의 관계를 Graph 형태로 표현한다.

---

## 4. 구현 범위

### 4.1 MVP에 포함되는 로그 소스

초기 구현에서는 로그 종류를 무리하게 늘리지 않고 다음 네 가지를 핵심 대상으로 한다.

#### Linux Authentication / System Logs

주요 분석 정보:

- SSH 로그인 성공 및 실패
- 사용자 및 인증 관련 이벤트
- sudo 등 권한 사용 이벤트
- 시스템 서비스 관련 일부 이벤트

#### Linux auditd Logs

인증 로그에서 확인하기 어려운 host-level activity를 보완하기 위해 사용한다.

주요 분석 정보:

- 프로세스/명령 실행 관련 이벤트
- 사용자 및 UID 정보
- 파일 또는 시스템 호출 관련 감사 이벤트
- 권한이 필요한 행위에 대한 추가 근거

auditd의 모든 이벤트를 수집하기보다 프로젝트에서 필요한 이벤트를 중심으로 규칙을 최소화하여 로그 폭증을 방지한다.

#### Nginx Access Logs

주요 분석 정보:

- Source IP
- HTTP Method
- Request URI
- HTTP Status Code
- User-Agent
- 요청 시간

웹 로그에서는 공격 패턴을 탐지할 수 있지만, 공격 요청이 존재한다는 사실만으로 실제 서버 침해 성공을 의미하지는 않는다. 이후 auditd 또는 network event와의 연관성을 통해 Incident 흐름을 재구성한다.

#### Suricata EVE JSON

네트워크 및 IDS 정보를 확보하기 위해 Suricata의 EVE JSON을 사용한다.

주요 분석 정보:

- Source / Destination IP
- Source / Destination Port
- Protocol
- Flow 정보
- IDS Alert
- HTTP / DNS 등 일부 application protocol metadata

### 4.2 현재 MVP에서 제외하는 범위

다음 기능은 1차 MVP 완료 전에는 구현하지 않는다.

- Enterprise 규모의 SIEM 성능 또는 고가용성
- Kafka 기반 대규모 Streaming Pipeline
- Elasticsearch/OpenSearch 필수 도입
- 모든 공격 유형 탐지
- 공격 인과관계의 완전 자동 판정
- 자동 방화벽 차단이나 SOAR 기능
- AI/ML 기반 이상 탐지
- LLM 기반 핵심 공격 판정

이 범위를 명확하게 제외함으로써 프로젝트의 핵심인 Detection, Correlation, Incident Reconstruction을 먼저 완성한다.

---

## 5. 공통 이벤트 모델

로그마다 형식이 다르기 때문에 분석 전에 공통 구조로 정규화한다.

예상 공통 스키마는 다음과 같다.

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
  "event_category": "",
  "event_action": "",
  "severity": "",
  "raw_event": {}
}
```

공통 분석에 필요한 정보는 정규화된 필드로 저장하고, 각 로그 소스의 세부 정보와 원본 데이터는 `raw_event`에 보존한다.

PostgreSQL에서는 주요 검색 필드는 일반 컬럼으로 관리하고, 원본 또는 소스별 추가 데이터는 JSONB 형태로 저장하는 방식을 우선 검토한다.

이를 통해 초기 프로젝트에서는 별도의 Elasticsearch 없이도 다음 작업을 수행할 수 있다.

- 시간 범위 검색
- IP 또는 Host 기준 검색
- 탐지 이벤트 조회
- Incident 조회
- 원본 이벤트 근거 확인

---

## 6. 로그 수집과 처리 구조

초기에는 복잡한 메시지 큐나 대규모 수집 플랫폼을 도입하지 않는다.

```text
[Log Sources]
    │
    ▼
[Lightweight Collector]
    │
    ▼
[Parser]
    │
    ▼
[Normalizer]
    │
    ▼
[PostgreSQL]
```

Collector는 파일 기반 로그를 읽어 Backend 또는 Ingestion API로 전달하는 단순한 구조로 시작한다.

프로젝트의 핵심은 로그 수집 제품을 만드는 것이 아니기 때문에 수집 계층은 안정성과 재현성을 우선하고, 개발 시간이 과도하게 소모되지 않도록 한다.

---

## 7. Detection Engine

초기 탐지는 Rule-based 방식으로 구현한다.

Rule-based 방식을 사용하는 이유는 다음과 같다.

- 탐지 근거를 명확하게 설명할 수 있다.
- 테스트 결과를 재현하기 쉽다.
- 오탐과 미탐 원인을 분석하기 쉽다.
- 3~4개월 프로젝트에서 구현 범위를 통제하기 좋다.
- 향후 Sigma 또는 다른 탐지 규칙 체계로 확장할 기반을 만들 수 있다.

### 7.1 초기 Detection Rule 후보

#### Rule 1. Port Scan

Suricata event를 이용해 동일 Source IP가 짧은 시간에 다수의 Destination Port 또는 Host에 접근하는 행위를 탐지한다.

#### Rule 2. SSH Brute Force

동일 Source IP에서 일정 시간 내 반복적인 SSH authentication failure가 발생하는 경우 탐지한다.

#### Rule 3. Suspicious Login Success

SSH Brute Force 또는 반복적인 인증 실패 이후 동일 Source IP 또는 계정에서 로그인 성공이 발생한 경우 별도의 보안 이벤트로 생성한다.

이 이벤트 자체를 계정 탈취로 확정하지 않고 “Brute Force 이후 성공한 로그인”이라는 관찰 가능한 사실로 표현한다.

#### Rule 4. Web Attack Attempt

Nginx 요청에서 SQL Injection, Path Traversal, Command Injection 등 명확한 공격 패턴이 확인되는 경우 Web Attack Attempt로 탐지한다.

웹 로그만으로 공격 성공 여부를 판정하지 않는다.

#### Rule 5. Suspicious Host Activity

auditd를 이용하여 웹 서비스 계정에서 비정상적인 shell 또는 command execution이 발생하는 등의 host-level activity를 탐지한다.

이 규칙은 Web Attack Attempt 이후의 host event와 연관 분석하여 실제 침해 가능성을 판단하는 근거로 활용한다.

---

## 8. Event Correlation

본 프로젝트의 가장 중요한 기능 중 하나이다.

Detection Engine이 생성한 개별 탐지 이벤트를 그대로 나열하는 것이 아니라 관련성이 높은 이벤트를 하나의 Incident로 연결한다.

### 8.1 주요 연관 요소

```text
Temporal Proximity
Source IP
Destination IP
Host
User
Flow / Session
Detection Type
Event Order
```

연관 분석은 하나의 조건만 사용하는 것이 아니라 여러 조건을 조합한다.

예를 들어 다음 이벤트를 가정할 수 있다.

```text
14:01 Port Scan
14:04 Web Attack Attempt
14:06 Suspicious Host Activity
14:08 Outbound Network Event
```

Source IP, 대상 Host, 발생 시간, 이벤트 순서가 서로 연결되는 경우 동일 Incident 후보로 구성할 수 있다.

### 8.2 Correlation Score와 근거

가능하다면 각 연관 결과에 점수 또는 Confidence Level을 사용한다.

예:

```json
{
  "incident_id": "INC-001",
  "confidence": "high",
  "correlation_reasons": [
    "same_source_ip",
    "same_target_host",
    "within_time_window",
    "expected_event_sequence"
  ]
}
```

정확한 가중치는 테스트 결과를 토대로 조정하며, 프로젝트 초기에 복잡한 머신러닝 기반 점수 모델을 만들지 않는다.

### 8.3 Observed와 Inferred 구분

시각화에서는 가능하면 다음 두 종류의 관계를 구분한다.

```text
Observed
실제 로그에서 직접 확인된 연결 또는 이벤트

Inferred
여러 로그의 상관관계를 기반으로 재구성한 연결
```

이 구분을 통해 시스템이 로그에 없는 사실을 확정적으로 표현하는 문제를 줄일 수 있다.

---

## 9. Incident Reconstruction

연관된 이벤트는 하나의 Incident에 포함된다.

예:

```text
Incident #001

Attacker
10.0.0.15

Target
Web-Server-01

14:01 Port Scan
        ↓
14:04 Web Attack Attempt
        ↓
14:06 Suspicious Host Activity
        ↓
14:08 Outbound Network Event
```

Incident에는 다음 정보를 포함하는 것을 고려한다.

- Incident ID
- Start / End Time
- Source Entity
- Target Host
- Related Detection Events
- Severity
- Correlation Confidence
- Correlation Reasons
- Attack Timeline
- Evidence References

이를 통해 사용자가 최종 그래프만 보는 것이 아니라 원본 근거까지 역추적할 수 있도록 한다.

---

## 10. Attack Timeline과 Attack Graph

### 10.1 Attack Timeline

Incident에 포함된 이벤트를 시간 순서대로 정렬하여 공격 흐름을 표현한다.

```text
14:01  Port Scan
14:04  Web Attack Attempt
14:06  Suspicious Process Execution
14:08  External Network Connection
```

### 10.2 Reconstructed Attack Path

Attack Graph의 Node는 다음과 같은 Entity를 표현할 수 있다.

```text
External IP
Host
User
Process
```

Edge는 관찰되거나 연관 분석으로 추정된 행위를 표현한다.

```text
Attacker IP
     │
     │ Web Request
     ▼
Web Server
     │
     │ Suspicious Process
     ▼
Process
     │
     │ Network Connection
     ▼
External IP
```

Graph에서 특정 이벤트를 선택하면 해당 관계를 구성한 로그 또는 Detection 결과를 확인할 수 있도록 만드는 것이 이상적인 최종 형태이다.

---

## 11. 테스트 환경

프로젝트는 실제 운영망이 아니라 격리된 실습 환경에서 검증한다.

예상 구성은 다음과 같다.

```text
[Kali / Test Client]
        │
        ▼
[Ubuntu Web Server]
 Nginx
 auditd
 SSH
        │
        ▼
[Suricata Sensor]
        │
        ▼
[Analysis Platform]
 FastAPI
 PostgreSQL
 React
```

환경 구성은 팀 장비와 네트워크 조건을 고려해 VM과 Docker를 혼합할 수 있다.

Backend, Database, Frontend 등 애플리케이션 구성 요소는 Docker Compose를 사용하여 팀원들이 동일한 환경을 쉽게 재현할 수 있도록 하는 것을 우선 검토한다.

공격 테스트는 반드시 격리된 실습 환경 또는 명시적으로 허가된 환경에서 수행한다.

---

## 12. 검증 시나리오

단순히 공격 탐지가 되는지만 보는 것이 아니라 여러 로그가 연결되는 상황을 검증한다.

### Scenario A. Authentication Attack

```text
Repeated SSH Login Failure
        ↓
Brute Force Detection
        ↓
Login Success
        ↓
sudo / Host Activity
        ↓
Incident Reconstruction
```

확인할 내용:

- 반복 로그인 실패가 정확하게 탐지되는가
- 정상적인 로그인 실패가 과도하게 Brute Force로 판단되지 않는가
- 실패 이후 성공한 로그인이 기존 이벤트와 연결되는가
- 관련 auditd 또는 sudo 이벤트가 같은 Incident에 포함되는가

### Scenario B. Web-to-Host Activity

```text
Port Scan
    ↓
Web Attack Attempt
    ↓
Suspicious Host Activity
    ↓
Outbound Network Event
    ↓
Incident Reconstruction
```

확인할 내용:

- Network, Web, Host 로그가 하나의 흐름으로 연결되는가
- 단순 공격 요청과 실제 host activity를 구분할 수 있는가
- 연관 분석 이유와 Confidence가 기록되는가

### Scenario C. Benign / Noise

정상적인 웹 요청, 로그인 실패, 네트워크 연결 등을 함께 발생시켜 공격 이벤트와 정상 이벤트가 얼마나 잘 분리되는지 확인한다.

이 시나리오는 False Positive를 확인하기 위해 반드시 포함한다.

---

## 13. 평가 방법

포트폴리오에서는 “동작한다”는 시연뿐 아니라 얼마나 잘 동작하는지를 보여주는 것이 중요하다.

### 13.1 Parser 평가

- 테스트 로그가 정상적으로 Parsing되는지 확인
- 필수 필드 누락 여부 확인
- 잘못된 형식의 로그 처리 여부 확인

### 13.2 Detection 평가

공격 시나리오와 정상 데이터를 사전에 라벨링하여 다음 값을 측정한다.

```text
Precision
Recall
F1-score
False Positive
False Negative
```

### 13.3 Correlation 평가

정답 시나리오에서 서로 관련된 이벤트가 동일 Incident에 포함되었는지 비교한다.

확인할 내용:

- 필요한 이벤트가 Incident에 포함되었는가
- 관계없는 이벤트가 잘못 포함되지 않았는가
- 이벤트 순서가 올바르게 재구성되었는가
- Correlation Reason이 실제 규칙과 일치하는가

### 13.4 처리 성능

대규모 SIEM 수준의 성능을 목표로 하지는 않지만, 저장된 테스트 로그를 재생하여 다음 정도는 측정할 수 있다.

- 처리한 Event 수
- 평균 또는 중앙 처리 시간
- Ingestion부터 Detection까지의 지연
- 특정 테스트 규모에서의 처리 안정성

성능 수치는 프로젝트 완료 후 실제 측정 결과만 기록하며, 사전에 과도한 목표 수치를 설정하지 않는다.

---

## 14. 예상 기술 스택

```text
Language        Python
Backend         FastAPI
Database        PostgreSQL
Host Telemetry  Linux auditd
Web Server      Nginx
Network IDS     Suricata
Frontend        React
Visualization   Chart.js / Cytoscape.js
Container       Docker / Docker Compose
Version Control Git / GitHub
```

### PostgreSQL

정규화된 핵심 필드는 일반 컬럼으로 저장하고 원본 또는 소스별 부가 정보는 JSONB 형태로 보존하는 방안을 우선 검토한다.

### Elasticsearch / OpenSearch

프로젝트의 핵심 요구사항은 아니므로 MVP에서는 제외한다.

PostgreSQL 기반 구조에서 검색 성능 또는 로그 규모 문제가 실제로 확인되고 개발 시간이 충분한 경우에만 확장 기능으로 검토한다.

---

## 15. 예상 Repository 구조

세부 구조는 개발 과정에서 변경할 수 있지만 다음과 같은 형태를 기준으로 시작할 수 있다.

```text
.
├── README.md
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── parsers/
│   │   ├── detection/
│   │   ├── correlation/
│   │   ├── models/
│   │   └── services/
│   └── tests/
├── frontend/
├── collector/
├── rules/
├── lab/
│   ├── nginx/
│   ├── auditd/
│   └── suricata/
├── docs/
│   └── project-overview.md
├── docker-compose.yml
└── .gitignore
```

실제 로그 파일, 계정 정보, `.env` 파일과 같은 민감하거나 불필요한 데이터는 Git Repository에 포함하지 않는다.

테스트 데이터가 필요한 경우 실제 운영 로그가 아닌 익명화되거나 실습 환경에서 생성된 데이터를 사용한다.

---

## 16. 팀 역할 분담 방향

역할은 완전히 독립적으로 분리하기보다 각 영역의 주 담당자를 두고 통합 과정에서는 서로 리뷰하는 방식이 적절하다.

| 영역 | 주 담당 업무 |
| --- | --- |
| Telemetry / Lab | Linux, Nginx, auditd, Suricata 환경 및 로그 수집 |
| Detection / Correlation | 탐지 규칙, Event Correlation, Incident Reconstruction |
| Backend / Data | FastAPI, PostgreSQL, API, 공통 Event Model |
| Frontend / Visualization | Dashboard, Timeline, Attack Graph |

모든 팀원은 자신의 영역 외에도 최소한 전체 데이터 흐름과 Incident 생성 과정을 이해해야 한다.

특히 Detection/Correlation 담당자와 Telemetry 담당자는 함께 로그가 실제 공격 행위를 충분히 설명할 수 있는지 검증하고, Backend와 Frontend 담당자는 데이터 모델과 API 계약을 초기에 합의해야 한다.

---

## 17. 3~4개월 개발 일정

프로젝트는 12주 안에 MVP를 확보하고, 이후 2~4주를 검증·안정화·확장에 사용하는 방향을 권장한다.

| 기간 | 목표 | 핵심 결과물 |
| --- | --- | --- |
| 1주차 | 범위 확정 | 로그 소스, 공격 시나리오, 역할, Git 규칙 확정 |
| 2주차 | Lab 구성 | Nginx, SSH, auditd, Suricata에서 테스트 로그 생성 |
| 3~4주차 | 수집/파싱 | Collector, Parser, 공통 Event Schema |
| 5주차 | DB/API 기초 | PostgreSQL 저장, 조회 API |
| 6~7주차 | Detection | 약 5종 규칙 구현, Detection 근거 저장 |
| 8~9주차 | Correlation | Incident Model, Correlation Reason/Confidence |
| 10주차 | Timeline | Incident Timeline API 및 UI |
| 11주차 | Attack Graph | Node/Edge 시각화와 Evidence 연결 |
| 12주차 | MVP Freeze | 전체 통합, 핵심 기능 동결 |
| 13주차 | Scenario Test | 공격/정상 시나리오 반복 실행 |
| 14주차 | Evaluation | Precision, Recall, F1, Correlation 결과 분석 |
| 15주차 | Documentation | README, 설계 문서, 결과 정리, 시연 준비 |
| 16주차 | Buffer / Extension | 안정화 또는 MITRE ATT&CK/LLM 등 선택적 확장 |

일정이 12주에 가까운 경우 13~16주차 작업 중 문서화와 최소 평가를 12주차까지 병행하고, 확장 기능은 전부 제외한다.

---

## 18. Git / GitHub 협업 방향

GitHub는 단순한 코드 저장소가 아니라 팀 개발 이력을 관리하는 용도로 사용한다.

기본 방식은 다음을 권장한다.

- `main`은 항상 실행 가능한 상태를 유지
- 기능은 짧은 Feature Branch에서 개발
- Merge 전에 Pull Request 사용
- Issue를 이용해 기능 단위 작업 관리
- 주요 설계 변경은 `docs/`에 기록
- 실제 비밀번호, API Key, `.env`, 운영 로그는 Commit 금지
- 기능 구현과 함께 테스트 및 관련 문서도 업데이트

복잡한 Branch 전략보다 4명이 이해하고 계속 지킬 수 있는 단순한 규칙을 우선한다.

---

## 19. 주요 위험 요소와 대응 방향

### Scope Creep

문제:

기능을 계속 추가하다가 핵심 Correlation 기능이 미완성될 수 있다.

대응:

12주차 MVP Freeze를 기준으로 확장 기능을 분리한다.

### Host Visibility 부족

문제:

Web/Authentication 로그만으로 Command Execution과 같은 내부 활동을 설명하기 어렵다.

대응:

auditd를 최소 범위로 사용하여 필요한 host telemetry를 확보한다.

### 과도한 Correlation

문제:

같은 IP 또는 가까운 시간이라는 이유만으로 관계없는 이벤트가 하나의 Incident에 묶일 수 있다.

대응:

여러 Entity와 시간 조건을 조합하고 Correlation Reason과 Confidence를 저장한다.

### 공격 성공 여부 과대 해석

문제:

SQL Injection 문자열이 로그에 있다는 이유만으로 서버가 침해되었다고 판단할 수 있다.

대응:

Web Attack Attempt와 실제 Host Activity를 구분하고, 여러 로그가 뒷받침될 때 Incident의 다음 단계로 연결한다.

### 로그 데이터 과다

문제:

auditd 및 Suricata 설정을 과도하게 활성화하면 프로젝트 규모보다 많은 로그가 생성될 수 있다.

대응:

검증 시나리오에 필요한 이벤트 유형만 우선 수집한다.

---

## 20. 확장 기능

MVP와 평가가 완료된 뒤 일정이 남는 경우에만 다음 기능을 검토한다.

### MITRE ATT&CK Mapping

Detection Event 또는 Incident를 관련 ATT&CK Tactic/Technique과 연결하여 분석 결과를 표준화한다.

### Risk / Severity Scoring

공격 단계, 관련 자산, Detection 결과, Correlation Confidence 등을 이용하여 Incident Severity를 계산한다.

### Incident Report Generation

Incident Timeline과 주요 Evidence를 기반으로 분석 보고서를 자동 생성한다.

### Elasticsearch / OpenSearch

로그 규모나 검색 기능이 PostgreSQL만으로 부족하다고 판단될 경우 추가한다.

### LLM-based Security Analyst Assistant

LLM은 원본 로그 전체를 직접 판정하는 핵심 탐지 엔진으로 사용하지 않는다.

```text
Detection / Correlation Result
          ↓
Structured Incident Data
          ↓
LLM
          ↓
Incident Summary
Response Recommendation
Natural Language Query
Report Draft
```

즉, 이미 검증된 분석 결과를 사람이 이해하기 쉽게 설명하는 분석 지원 계층으로만 추가하는 것을 기본 방향으로 한다.

---

## 21. 프로젝트 성공 기준

본 프로젝트는 다음 조건을 충족하면 핵심 목표를 달성한 것으로 본다.

1. Linux Auth/System, auditd, Nginx, Suricata 로그를 정상적으로 수집할 수 있다.
2. 서로 다른 로그를 공통 이벤트 구조로 정규화할 수 있다.
3. 약 5종의 Detection Rule이 동작하며 탐지 이유를 확인할 수 있다.
4. 서로 다른 소스의 Detection Event를 하나의 Incident로 연관 분석할 수 있다.
5. Correlation Reason 또는 Confidence를 통해 연결 근거를 설명할 수 있다.
6. Incident를 Attack Timeline과 Graph로 표현할 수 있다.
7. Graph 또는 Timeline에서 원본 Evidence까지 확인할 수 있다.
8. 최소 2개의 다단계 공격 시나리오를 재구성할 수 있다.
9. 정상/잡음 데이터를 포함해 False Positive를 검증한다.
10. Detection 및 Correlation 결과를 수치 또는 재현 가능한 테스트 결과로 제시한다.

UI의 화려함이나 기능의 개수보다 위 조건의 완성도를 우선한다.

---

## 22. 첫 팀 회의에서 확정할 사항

첫 회의에서는 다음 순서로 결정하는 것이 좋다.

1. MVP 범위에 대한 팀원 합의
2. 실제 사용할 Linux 배포판과 실습 환경
3. Nginx / auditd / Suricata 로그 확보 방법
4. 최종 Detection Rule 약 5종
5. 검증할 다단계 공격 시나리오 2종 이상
6. 공통 Event Schema
7. Correlation 기준의 초기안
8. 각 팀원의 주 담당 영역
9. Git/GitHub 협업 규칙
10. 12주 MVP 일정과 중간 통합 일정

프로젝트 초반에는 기술 스택을 늘리기보다 실제 로그를 확보하고 하나의 간단한 공격 흐름을 처음부터 끝까지 연결하는 Vertical Slice를 빠르게 만드는 것이 중요하다.

예를 들어 초기에 다음 흐름 하나가 완성되면 이후 확장이 쉬워진다.

```text
SSH Failure Logs
      ↓
Parser
      ↓
Normalized Events
      ↓
Brute Force Detection
      ↓
Incident
      ↓
Timeline
      ↓
Dashboard
```

이 Vertical Slice를 먼저 완성한 뒤 Web, auditd, Suricata를 추가하면서 다중 로그 Correlation으로 확장하는 방식이 가장 안전하다.

---

## 23. 최종 방향

본 프로젝트는 완전한 상용 SIEM을 개발하는 것을 목표로 하지 않는다.

대신 보안관제와 침해사고 대응에서 중요한 다음 과정을 직접 설계하고 구현하는 것을 목표로 한다.

```text
Telemetry
    ↓
Detection
    ↓
Correlation
    ↓
Incident Reconstruction
    ↓
Evidence-based Attack Tracking
```

이 구조를 실제 실습 로그와 검증 시나리오를 이용해 끝까지 구현하고, 탐지 및 연관 분석 결과를 평가할 수 있다면 보안 전공에서 충분한 기술적 가치를 가진 프로젝트가 될 수 있다.

---

## Technical References

- [MITRE ATT&CK](https://attack.mitre.org/)
- [Suricata EVE JSON Output](https://docs.suricata.io/en/latest/output/eve/eve-json-output.html)
- [Linux auditd manual](https://man7.org/linux/man-pages/man8/auditd.8.html)
- [PostgreSQL JSON Types](https://www.postgresql.org/docs/current/datatype-json.html)






