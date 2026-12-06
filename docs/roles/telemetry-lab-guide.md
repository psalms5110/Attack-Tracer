# Telemetry / Lab 담당자 진행 지침서

침해사고 로그 분석 및 공격 추적 플랫폼  
Incident Log Analysis & Attack Trace Platform

> v0.7 통합 이후에는 [후속 Phase 지침](v07-followup/telemetry-lab.md) 및 [공통 통합 지침](v07-followup/README.md)을 참고한다. 기존 Phase와 미완료 검증은 유지한다.

## 1. 문서 목적

본 문서는 프로젝트의 Telemetry / Lab 담당자가 실습환경을 설계·구축하고, 정상 및 공격 행위를 재현하여 분석에 필요한 로그를 확보하며, 다른 개발 영역과 통합 검증을 수행하기 위한 기준을 정의한다.

Lab 영역의 목적은 취약한 웹 애플리케이션을 실행하는 것 자체가 아니다. 동일한 행위를 반복해서 재현할 수 있는 환경을 마련하고, 그 행위로 발생한 로그를 검증 가능한 데이터로 제공하는 것이다.

이 문서는 단계별 목표·설계 원칙·수행 범위·완료 기준을 다룬다. 실제 수행 일자, 작업 상태, 명령 출력, 장애 해결 과정과 검증 결과는 `docs/progress/`, `docs/infrastructure/` 및 `lab/scenarios/`의 해당 문서에 기록한다.

---

## 2. 프로젝트 목표와 Lab의 역할

### 2.1 전체 데이터 처리 흐름

```text
[Controlled Lab / Test Clients]
              │
              ▼
[Raw Logs: Nginx / Suricata / auditd]
              │
              ▼
[Parsing & Normalization]
              │
              ▼
[Rule-based Security Event Detection]
              │
              ▼
[Event Correlation]
              │
              ▼
[Incident Reconstruction]
              │
              ▼
[Attack Timeline / Attack Path / Evidence]
              │
              ▼
[Frontend Visualization]
```

Lab 담당자는 파이프라인의 입력 데이터가 발생하는 조건과 관측 가능성을 책임진다. 탐지 규칙·이벤트 연관분석·시각화 기능은 다른 담당자가 개발하지만, 해당 기능이 실제 자료로 검증될 수 있도록 실험 결과와 근거를 제공해야 한다.

### 2.2 Lab 영역의 핵심 책임

1. 접근 범위가 통제되고 반복 재현 가능한 실습환경을 구성한다.
2. 정상 사용·잡음·정찰·웹 공격 시도·호스트 활동·외부 통신 실험을 정의한다.
3. Nginx·Suricata·auditd 등에서 로그가 실제 생성되는지 검증한다.
4. 실험 행위와 로그를 대응시키는 Ground Truth를 작성한다.
5. 원본 로그의 의미를 유지하면서 민감정보가 제거된 개발용 샘플을 제공한다.
6. 다른 담당자의 Parser·Detection·Correlation·Visualization 검증을 지원한다.
7. 실습 구성, 실행 조건, 복구 절차와 관찰 한계를 재현 가능한 형태로 문서화한다.

### 2.3 설계의 핵심 원칙

- 로그가 생성되었다는 사실과 보안 위협이 탐지되었다는 사실을 구분한다.
- 공격 요청이 존재한다는 사실과 공격이 성공했다는 사실을 구분한다.
- 여러 이벤트가 시간상 가까이 발생했다는 이유만으로 인과관계를 확정하지 않는다.
- 공격 자료뿐 아니라 정상·잡음 자료를 확보하여 오탐과 잘못된 연관을 검증한다.
- 실제 관측한 결과, 실험자의 의도, 시스템이 추론한 결과를 서로 구별한다.

---

## 3. 목표 실습환경 및 아키텍처

### 3.1 실습 구성

공용 실습 서버는 AWS EC2 기반 Ubuntu Server를 사용하며, 팀원 장치는 Tailscale을 통해 접근한다. DVWA는 Docker 컨테이너로 운영하고, 웹 요청은 Nginx Reverse Proxy를 경유하게 한다.

```text
      Kali Linux / Windows Test Client
               │
        Tailscale Tailnet
               │
               ▼
       AWS EC2 — Ubuntu Server
       ├── SSH                 팀원별 Linux 계정
       ├── Nginx :80           Reverse Proxy / Access Log
       │     └── 127.0.0.1:8000
       │             └── Docker — DVWA / DB
       ├── Suricata            tailscale0 / EVE JSON
       └── auditd              Host Audit Log
               │
               ▼
     Raw Logs / Ground Truth / Samples
               │
               ▼
   Backend → Detection → Incident → Frontend
```

### 3.2 구성 요소별 역할

| 구성 요소 | 역할 | 확보할 데이터 및 검증 대상 |
| --- | --- | --- |
| AWS EC2 / Ubuntu Server | 공용 실습 호스트 | 운영 상태, 서비스 실행, 접근 제한, 복구 가능성 |
| Tailscale | 팀원 및 실습 장치의 사설 연결 | 장치 연결, 접근 정책, 트래픽 경로 |
| Docker / DVWA | 통제된 정상·취약점 실습 대상 | 실험 조건, 애플리케이션 반응 |
| Nginx | HTTP 요청 전달 및 Web Telemetry | Access Log, Method, URI, Status, Client IP |
| Suricata | Network Telemetry 및 IDS | EVE JSON, HTTP/Flow/Alert, 네트워크 문맥 |
| auditd | Ubuntu 호스트 감사 | 사용자, 프로세스, 실행 파일, 파일·시스템 행위 |

서비스 버전, 컨테이너 이름, 실제 IP, 포트 바인딩, 실행 파일 경로와 클라우드 구성은 변경될 수 있으므로 인프라 구성 문서에서 관리한다. 본 지침서의 아키텍처는 프로젝트의 기준 연결 관계를 정의한다.

### 3.3 실습 격리 원칙

DVWA는 의도적으로 취약한 애플리케이션이다. 공인 인터넷에 직접 노출하지 않고 팀이 승인한 실습 범위에서만 사용한다.

AWS Security Group, 운영체제 방화벽, Nginx의 수신 범위, Docker 포트 바인딩을 각각 확인해야 한다. Tailscale을 설치하는 것만으로 다른 공개 경로가 자동 차단되지는 않는다.

---

## 4. 진행 단계 개요

| 단계 | 주요 목표 | 주요 산출물 |
| --- | --- | --- |
| Phase 0 | 범위·역할·성공 조건 정의 | 실험 범위, 시나리오 기준 |
| Phase 1 | 공용 Ubuntu 서버 구성 | 서버 구성·복구·보안 점검 문서 |
| Phase 2 | Tailscale·SSH·계정 분리 | 팀원별 접근 및 권한 기준 |
| Phase 3 | Git 및 문서화 체계 정리 | 저장소 구조, 작업 기록 규칙 |
| Phase 4 | Docker/DVWA 실습 대상 구성 | 실행·초기화·접속 절차 |
| Phase 5 | Nginx Web Telemetry 확보 | 설정, Access Log 샘플 |
| Phase 6 | Suricata Network Telemetry 확보 | 인터페이스·EVE JSON 검증 자료 |
| Phase 7 | auditd Host Telemetry 확보 | 감사 규칙, 호스트 이벤트 샘플 |
| Phase 8 | 시간·Ground Truth 규칙 확정 | 시간 기준, 실험 식별 체계 |
| Phase 9 | Baseline·Noise 실험 | 정상·잡음 로그 및 Ground Truth |
| Phase 10 | Scenario B 단계별 재현 | 단계별 공격 시도·호스트·네트워크 자료 |
| Phase 11 | 로그 정제 및 데이터 전달 | 개발용 샘플, 필드 설명 |
| Phase 12 | 탐지·연관분석·시각화 통합 검증 | 검증 결과, Evidence 연결 |

실험과 데이터 전달은 순차적으로만 진행할 필요가 없다. 특정 단계의 로그 샘플과 Ground Truth가 확보되면 Backend와 Detection 담당자가 즉시 활용할 수 있도록 전달한다.

---

## 5. Phase 0 — 실험 범위와 성공 조건 정의

### 목표

실습에서 어떤 행위를 수행하고, 어떤 로그로 이를 입증하며, 무엇을 성공으로 판정할지 먼저 정한다.

### 수행 작업

1. 팀의 실습 자산, 접근 권한, 실험 담당자와 서버 관리자 범위를 정의한다.
2. AWS EC2 및 프로젝트 Tailnet 등 승인된 테스트 대상으로 범위를 제한한다.
3. Nginx·Suricata·auditd를 주요 데이터 소스로 확정하고 예상 관측 범위를 정한다.
4. 대표 검증 시나리오인 Scenario B의 네 단계와 단계별 Evidence를 정의한다.
5. 공격 시도뿐 아니라 정상 Baseline과 Noise가 필요하다는 평가 기준을 수립한다.
6. UTC 시간 기준, 실험 ID, Ground Truth 형식과 익명화 기준을 합의한다.
7. 클라우드 비용, 서비스 중단 위험, 백업·복구 책임을 확인한다.

### 완료 기준

- 승인된 실습 대상·범위·실행 책임이 문서화되어 있다.
- 각 시나리오 단계의 기대 로그와 성공·실패 판정 기준이 정의되어 있다.
- 데이터셋 및 문서의 저장·검토 기준이 정해져 있다.

---

## 6. Phase 1 — AWS Ubuntu 공용 서버 구성

### 목표

팀원들이 독립적으로 접속하고, 실험을 반복하며, 서비스 설정과 로그를 안정적으로 관리할 수 있는 공용 Lab 서버를 구축한다.

### 수행 작업

1. 인스턴스 유형, 저장 공간, 리전, 네트워크, 예상 비용을 정한다.
2. Ubuntu Server 설치 후 운영체제, 사용자, 디스크·메모리, 시간 동기화 상태를 점검한다.
3. SSH 관리 경로와 복구 경로를 확보하고, 불필요한 공인 포트 접근을 제한한다.
4. Docker, Nginx, Suricata, auditd, Tailscale의 설치·실행 방식을 문서화한다.
5. 서비스 재시작·서버 재부팅 후 복구 절차를 마련한다.
6. 설정 파일을 변경할 경우 원본 백업과 되돌리기 방법을 확보한다.

### 검증 항목

- 서버 재부팅 후 필수 서비스가 정상적으로 복구되는가?
- 클라우드 Security Group과 OS 수준에서 공개 노출 범위가 제한되는가?
- 관리자 접속이 실패할 경우 복구할 수 있는 경로가 있는가?
- 로그 저장 공간과 리소스 사용량이 실험 규모를 감당하는가?
- 컨테이너와 로그 보존 정책이 서버 초기화·재배포 절차와 충돌하지 않는가?

### 산출물

서버 구성표, 접속 구조, 서비스별 상태 확인 방법, 재부팅·복구 절차, 노출 검증 결과. 상세 구성 및 검증 내용은 `docs/infrastructure/`에 보관한다.

---

## 7. Phase 2 — Tailscale, 사용자 계정 및 SSH 접근

### 목표

팀원이 자신의 인증 정보와 Linux 계정을 사용하여 공용 서버에 접근하도록 구성하고, 권한을 역할에 맞게 분리한다.

### 접근 구조

```text
개인 Tailscale 계정
       ↓
프로젝트 Tailnet 멤버십
       ↓
실제 팀원 장치의 Tailnet 등록 및 연결
       ↓
AWS 서버와 사설 통신 확인
       ↓
팀원별 Linux 사용자 계정
       ↓
SSH 공개키 인증 및 권한 검증
```

Tailnet에 사용자로 등록되는 것, PC가 해당 Tailnet에 연결되는 것, Linux 사용자가 존재하는 것, SSH 인증이 성공하는 것은 각각 별개의 조건이다.

### 수행 작업

1. 팀원별 Tailscale 계정으로 프로젝트 Tailnet에 참여하도록 한다.
2. 실제 접속 장치가 프로젝트 Tailnet에 등록되었는지 확인한다.
3. 서버에 팀원별 Linux 계정을 만들고 작업 디렉터리와 그룹을 분리한다.
4. 팀원별 SSH 공개키를 해당 계정의 `authorized_keys`에 등록한다.
5. 개인키는 각 팀원 장치에만 보관하고, 서버 및 GitHub에는 공개키만 사용한다.
6. 서비스 관리 작업과 일반 개발 작업의 권한을 구분한다.
7. `~/.ssh/config`를 사용해 반복 접속 정보를 로컬에 등록할 수 있도록 안내한다.

### 권한 원칙

- 모든 팀원이 서버 관리자 권한을 갖는 구조는 피한다.
- 공용 프로젝트 파일은 필요한 그룹과 경로에 대해서만 접근을 허용한다.
- `docker` 그룹은 높은 시스템 권한을 제공할 수 있으므로 무분별하게 추가하지 않는다.
- 서비스 설정 변경 및 제한된 로그 열람은 승인된 관리자 또는 별도 최소 권한 절차를 거친다.
- Tailscale 사용자 초대와 SSH 키 등록을 계정 공유의 대체 수단으로 혼동하지 않는다.

### 검증 및 완료 기준

- 각 팀원이 자신의 장치와 Linux 계정으로 SSH 접속에 성공한다.
- 일반 사용자가 승인받지 않은 시스템 설정을 변경할 수 없다.
- 멤버십 제거, SSH 키 교체, 장치 재등록 시 수행할 절차가 있다.
- 접근 실패 시 네트워크 연결·사용자 이름·SSH 공개키·디렉터리 권한을 단계적으로 진단할 수 있다.

---

## 8. Phase 3 — GitHub 작업 및 문서화 체계

### 목표

Lab 환경의 구축 정보, 실험 절차, 검증 자료를 팀원이 공유하고 검토할 수 있게 한다.

### Git 운영

각 팀원은 독립적인 작업 공간과 브랜치를 사용한다. 서버에서 개발용 저장소가 필요하다면 각자 홈 디렉터리에 별도 Clone하고, 동일한 작업 디렉터리를 여러 계정이 함께 편집하지 않는다.

```text
main 동기화
   ↓
작업 브랜치 생성
   ↓
범위를 제한한 변경 및 검증
   ↓
Commit / Push
   ↓
Pull Request / Review
   ↓
main Merge
```

브랜치 접두어와 PR 운영 방법은 `docs/git-github-guide.md`를 따른다. 실험 데이터·서비스 설정·문서 변경은 변경 범위를 검토할 수 있는 단위로 나눈다.

### 문서의 역할 구분

| 위치 | 기록 대상 |
| --- | --- |
| `docs/roles/telemetry-lab-guide.md` | 단계별 목표, 기준, 역할, 산출물 |
| `docs/infrastructure/` | AWS·접근 구조·서비스 구성과 검증 |
| `lab/README.md` | Lab 하위 디렉터리와 실습 모듈 소개 |
| `lab/scenarios/<scenario>/README.md` | 실험 조건, 수행 절차, 기대·관찰 결과 |
| `lab/scenarios/<scenario>/ground-truth.csv` | 실제 수행 행위 및 정답 라벨 |
| `lab/samples/<source>/` | 민감정보 제거 후 개발에 사용할 최소 로그 |
| `docs/progress/YYYY-MM-DD/` | 수행자, 작업 내역, 실패·해결, 검증, PR |

역할 가이드는 진행률 관리표나 작업 일지로 사용하지 않는다. 작업 결과를 확인할 때는 해당 시나리오 README와 진행 기록을 참조한다.

### 완료 기준

- README, 인프라 문서, 실험 기록, 샘플 로그의 역할이 구분된다.
- 다른 담당자가 실험 조건과 샘플의 의미를 추적할 수 있다.
- 민감정보가 Git에 포함되지 않도록 검토 절차가 있다.

---

## 9. Phase 4 — Docker 기반 DVWA 실습환경

### 목표

정상 HTTP 사용과 통제된 웹 공격 시도를 재현할 수 있는 취약점 실습 대상을 구성한다.

### 구성 원칙

DVWA와 데이터베이스는 Docker 환경에서 격리하고, DVWA의 호스트 접근 포트는 로컬 주소에만 바인딩한다. 팀원 요청은 Tailscale을 거쳐 Nginx로 들어오고, Nginx가 내부 DVWA로 전달한다.

```text
Tailscale Client
       ↓ HTTP
Nginx :80
       ↓ Reverse Proxy
127.0.0.1:8000
       ↓
Docker — DVWA / Database
```

### 수행 작업

1. DVWA와 DB 구성, 이미지 버전, 컨테이너 이름, 데이터 보존 방식을 문서화한다.
2. 실행·중지·재시작·재부팅 후 복구 방법을 정한다.
3. 초기 데이터 구성과 실습 계정 준비 절차를 문서화한다.
4. 실험마다 DVWA Security Level, 인증 상태, DB 초기 조건을 고정하거나 명시한다.
5. 컨테이너가 공인 네트워크에 직접 노출되지 않는지 검증한다.
6. 초기화가 실험 결과나 다른 팀원의 자료를 삭제하지 않도록 복구 방법을 마련한다.

### 완료 기준

- 승인된 네트워크에서 DVWA에 접속할 수 있다.
- 직접 공개된 취약 서비스 포트가 없고, Nginx 경유 구조가 확인된다.
- 정상 입력과 취약점 실험을 동일 조건으로 재실행할 수 있다.
- 컨테이너·DB 상태를 안전하게 재설정할 수 있다.

---

## 10. Phase 5 — Nginx Web Telemetry

### 목표

클라이언트의 HTTP 요청을 Nginx Access Log로 관측할 수 있게 구성한다.

### 데이터 관찰 범위

대표 필드는 Timestamp, Client IP, HTTP Method, Request URI, Status Code, User-Agent다. 로그 형식은 실제 Nginx 설정과 연동된 Parser의 요구 사항에 맞춰 확인한다.

Nginx는 웹 서버·Reverse Proxy이지 공격을 판정하는 IDS가 아니다. 의심스러운 요청이 기록되더라도 해당 로그만으로 공격 성공을 단정할 수 없다.

또한 기본 Access Log는 `POST` 요청 본문을 자동으로 남기지 않는다. 실험 입력값이 로그에 없을 수 있으므로 Ground Truth에는 실제 수행한 입력과 절차를 별도로 기록한다.

### 수행 작업

1. Nginx의 수신 주소, 서버 블록, Reverse Proxy 대상과 로그 경로를 확인한다.
2. 정상 페이지 접근, 로그인, 폼 전송 등 요청을 만들어 Access Log와 대응시킨다.
3. Timestamp, Client IP, URI, Status 등의 필드를 검증한다.
4. Suricata의 HTTP 이벤트와 동일 요청을 교차 확인한다.
5. 로그 누락·필드 부재·개인정보 포함 여부를 문서화한다.

### 완료 기준

- DVWA 접근 요청이 Nginx를 경유한다.
- 정상·실습 요청에 대응하는 Access Log가 생성된다.
- Backend가 파싱할 수 있는 대표 샘플과 필드 설명이 제공된다.

---

## 11. Phase 6 — Suricata Network Telemetry

### 목표

웹 요청뿐 아니라 네트워크 연결·정찰·외부 통신을 관찰할 수 있도록 Suricata의 EVE JSON 출력을 구성한다.

### 수집 구조

```text
Test Client
     ↓
Tailscale Tunnel
     ↓
Ubuntu tailscale0
     ↓
Suricata
     ↓
/var/log/suricata/eve.json
```

감시 인터페이스는 실제 트래픽 경로로 확인한다. Tailscale 통신에 성공했다고 해서 Suricata가 모든 요청을 기록하거나 IDS 경보를 발생시킨다는 뜻은 아니다.

### 이벤트 의미 구분

- `http`: 네트워크에서 해석된 HTTP 트랜잭션.
- `flow`: 연결·트래픽 흐름을 설명하는 이벤트.
- `alert`: 설정된 IDS 규칙의 탐지 조건이 충족된 경우 발생하는 경보.

대표 필드로 `timestamp`, `event_type`, `src_ip`, `src_port`, `dest_ip`, `dest_port`, `proto`, `flow_id`, HTTP 정보와 실제 발생한 Alert 정보를 확인한다.

### 수행 작업

1. `tailscale0` 등 감시 대상 인터페이스와 패킷 관측 범위를 점검한다.
2. Suricata 규칙·`HOME_NET`·EVE 출력 설정을 확인한다.
3. 정상 HTTP 요청을 발생시켜 로그가 생성되는지 확인한다.
4. 정찰·웹 공격 시도·외부 통신별로 `http`·`flow`·`alert`의 생성 여부를 비교한다.
5. 예상 로그가 없다면 인터페이스·캡처 설정·룰셋·트래픽의 실제 도달 여부를 확인한다.

### 완료 기준

- 프로젝트 실습 트래픽의 필요한 구간이 관측된다.
- 수집된 EVE JSON이 유효하고 필드 의미를 설명할 수 있다.
- 네트워크 이벤트 기록과 침입 탐지 경보를 혼동하지 않는다.

---

## 12. Phase 7 — auditd Host Telemetry

### 목표

웹·네트워크 행위와 연결될 가능성이 있는 호스트 활동을 감사 로그로 관찰한다.

### 주요 관찰 대상

- 프로세스 실행과 실행 파일
- UID, 사용자 계정 및 권한 문맥
- 명령 실행과 관련 메타데이터
- 특정 파일 접근·변경
- 시나리오 단계와 연결할 수 있는 이벤트 시각

대표 로그 위치는 `/var/log/audit/audit.log`이며, 기록 형식과 가용 필드는 커널 및 Audit Rule 구성에 따라 달라진다.

### 수행 작업

1. Detection 담당자와 호스트 이벤트의 필요 필드를 먼저 협의한다.
2. 필요한 이벤트만 수집하도록 최소 Audit Rule을 설계한다.
3. 정상 작업과 통제된 호스트 테스트 행위로 로그 생성 여부를 검증한다.
4. Docker 컨테이너 내부 활동이 호스트 auditd에서 어떤 정보로 관찰되는지 확인한다.
5. 불필요한 이벤트 폭증·성능 영향·권한 문제를 점검한다.
6. 임시 Audit Rule을 제거하거나 승인된 영구 설정으로 전환하는 절차를 마련한다.

### 주의 사항

Docker 안에서 발생한 행위가 호스트 auditd에 기대하는 사용자·프로세스·명령 형태로 기록된다고 가정하지 않는다. 필요한 정보가 빠졌다면 보강할 텔레메트리 또는 시나리오 변경을 검토한다.

독립적으로 발생시킨 호스트 이벤트를 특정 웹 공격의 직접적 결과라고 기록하려면 이를 뒷받침하는 추가 증거가 필요하다.

### 완료 기준

- 목표 Host Activity에 대응하는 감사 이벤트가 실제 생성된다.
- 이벤트 식별에 필요한 필드의 존재·누락·관측 한계가 정리된다.
- 감사 규칙으로 인한 성능·운영 위험과 복구 방법이 확인된다.

---

## 13. Phase 8 — 시간 기준과 실험 식별 체계

### 목표
서로 다른 로그 소스에서 생성된 이벤트를 동일 실험의 행위와 시간 범위에 연결할 수 있도록 한다.

### 수행 기준 및 메타데이터 표준
1. **타임존 및 포맷 표준**
   - 모든 로그, 이벤트 시각, 그리고 정답표(Ground Truth)는 **전 세계 공통 표준인 UTC(협정 세계시)**를 엄격히 사용합니다.
   - 시간 포맷: **ISO 8601 확장 포맷** (`YYYY-MM-DDTHH:MM:SSZ` 또는 밀리초 포함 `YYYY-MM-DDTHH:MM:SS.ffffff+00:00`)

2. **실험 고유 ID (`run_id`) 네이밍 규칙**
   - **베이스라인/노이즈:** `BASELINE-001`, `NOISE-001` 등
   - **공격 시나리오:** `SCENARIO-B-001`, `ATTACK-SQLI-001` 등

3. **Ground Truth (정답표) 스키마 규격**
   - 모든 실험의 정답표는 `lab/scenarios/[실험이름]/ground-truth.csv` 경로에 위치하며, 다음 7가지 컬럼 구조를 고정으로 사용합니다.

| 컬럼명 | 설명 | 예시 값 |
| :--- | :--- | :--- |
| `run_id` | 실험 고유 식별자 | `NOISE-001` |
| `step_id` | 프로젝트 진행 단계 | `phase-9` |
| `start_time_utc` | 실험 시작 시각 (UTC) | `2026-10-26T14:37:24Z` |
| `end_time_utc` | 실험 종료 시각 (UTC) | `2026-10-26T14:38:37Z` |
| `event_type` | 이벤트 성격 (noise / attack 등) | `noise` |
| `description` | 상세 설명 | `Automated Python requests script` |
| `expected_label` | 탐지 기대값 (benign / malicious) | `benign` |

단순히 Timestamp가 같거나 IP가 같다는 이유만으로 동일 이벤트라고 판정하지 않는다. 메서드, URI, 포트, 연결 흐름, 실행 순서 등 복수의 근거를 비교한다.

### 완료 기준
- 각 실험의 행위·시간·로그가 추적 가능하다.
- 데이터 소스 간 시간대 차이와 정밀도 한계가 정리되어 있다.
- 후속 Correlation이 실험별 이벤트의 실제 대응 관계를 검증할 수 있다.

---

## 14. Phase 9 — 정상 Baseline 및 Noise Dataset

### 14.1 정상 Baseline의 목적

정상적인 서비스 사용 시 어떤 로그가 생성되는지를 먼저 확인해야 공격 시도와의 차이를 평가할 수 있다. 취약점 실습 페이지를 방문했다는 사실만으로 공격으로 분류하지 않는다.

권장 정상 행위는 메인 페이지 이동, 정상 로그인과 로그아웃, 일반 입력, 정상적인 폼 제출 등이다.

### 14.2 Baseline 실험 절차

1. DVWA 및 수집 서비스의 동작과 실험 초기 조건을 확인한다.
2. 실험 ID와 UTC 시작 시각을 기록한다.
3. 정상 HTTP 행위를 순서대로 수행한다.
4. UTC 종료 시각과 실제 입력·응답을 기록한다.
5. Nginx와 Suricata에서 해당 요청에 대응하는 이벤트를 확인한다.
6. 요청 단위 Ground Truth를 작성하고 `normal`로 분류한다.
7. 민감정보를 제거한 샘플과 재현 절차를 저장소에 반영한다.

### 14.3 Noise 실험의 목적과 구성

Noise는 정상 행위와 공격 행위가 혼재하는 환경에서 잘못된 탐지 또는 잘못된 Correlation을 검증하기 위한 데이터다.

- 반복적인 일반 HTTP 요청
- 서로 무관한 페이지 접근
- 정상 로그인·로그아웃 반복
- 허용된 일반 네트워크 연결
- 별도 클라이언트의 독립적인 정상 행위

Noise는 반드시 공격 시도와 구분하여 라벨링한다. 실험용 정상 요청의 반복 횟수, 간격, 출발지와 실행 시간 범위를 기록하고, 실제 로그가 확보되었는지 확인한다.

### 완료 기준

- 정상 Baseline의 행위와 Nginx·Suricata 로그가 대응된다.
- 정상·Noise 자료의 Ground Truth가 명확히 구분된다.
- Detection 담당자가 오탐 및 무관 이벤트 결합을 검증할 수 있다.

---

## 15. Phase 10 — Scenario B 재현

Scenario B는 대표 검증 흐름을 하나의 Incident 후보로 분석할 수 있는지 평가하기 위한 시나리오다. 각 단계는 먼저 독립적으로 재현하고, 이후 전체 흐름을 연결해 검증한다.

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

시나리오 단계와 데이터 처리 파이프라인을 혼동하지 않는다. 플랫폼은 모든 사건이 이 네 단계를 반드시 따르도록 하드코딩하지 않는다.

### 15.1 Stage 1 — Network Reconnaissance

목표는 승인된 실습 서버에 대한 제한적인 포트 조사를 발생시키고, 서버에서 관측 가능한 네트워크 이벤트를 확인하는 것이다.

1. 테스트 장치의 Tailnet 연결과 서버의 수집 상태를 확인한다.
2. 대상 IP, 조사할 포트와 범위를 제한한다.
3. 승인된 클라이언트에서 Nmap 등의 도구로 제한적인 정찰 테스트를 수행한다.
4. 실행 시각·명령·포트별 응답을 Ground Truth에 기록한다.
5. Suricata의 `flow` 또는 `alert` 등 실제 발생한 이벤트를 확인한다.

Nmap에서 포트가 열려 있다고 표시되는 것과 Suricata가 정찰을 탐지했다는 것은 서로 다른 결과다. HTTP 요청이 없는 단순 TCP 연결은 Nginx Access Log에 기록되지 않을 수 있다.

### 15.2 Stage 2 — Web Attack Attempt

목표는 DVWA에 대한 통제된 SQL Injection 또는 Command Injection 시도를 재현하고, Web·Network Evidence를 확보하는 것이다.

1. 실험 계정, DVWA Security Level, 초기 DB·세션 상태를 기록한다.
2. 정상 입력과 공격 시도를 구분해서 수행한다.
3. 요청의 메서드·URI·응답 및 실험자가 입력한 값을 Ground Truth에 기록한다.
4. Nginx Access Log와 Suricata HTTP·Alert 이벤트를 조회한다.
5. 공격 요청, 애플리케이션 반응, 실제 실행·상태 변화가 각각 관측되었는지 구분한다.

POST 본문 등 로그에 존재하지 않는 입력값을 로그에서 복원했다고 기재하지 않는다. 필요 시 실험자가 별도로 남긴 Ground Truth를 정답 근거로 활용한다. 실습은 프로젝트 소유 DVWA에서만 수행한다.

### 15.3 Stage 3 — Suspicious Host Activity

목표는 제한된 호스트 행위를 발생시키고, auditd를 통해 필요한 프로세스·사용자·파일 정보가 기록되는지 검증하는 것이다.

1. 관찰 대상과 Audit Rule을 Detection 담당자와 합의한다.
2. 정상·의심 테스트 행위를 통제된 환경에서 수행한다.
3. 생성된 이벤트의 UID·PID·실행 파일·시간을 확인한다.
4. Docker 내부 활동과 호스트 감사 이벤트의 관계를 검증한다.
5. 필요한 필드가 없다면 수집 범위와 시나리오를 조정한다.

별개의 테스트로 만든 호스트 이벤트를 특정 웹 요청의 결과로 표현하려면 별도의 연관 근거를 확보해야 한다.

### 15.4 Stage 4 — Outbound Network Event

목표는 실습 서버에서 승인된 대상 장치로 발생한 연결을 관찰하고, 서버의 네트워크 로그에 해당 흐름이 남는지 검증하는 것이다.

1. 목적지 장치와 서비스, 목적 포트, 프로토콜을 승인된 범위로 정한다.
2. 가능한 한 프로젝트 Tailnet 안의 테스트 장치를 이용한다.
3. 서버에서 정상적인 검증용 Outbound 요청을 발생시킨다.
4. Suricata EVE JSON에서 출발지·목적지·포트·시간·이벤트 유형을 확인한다.
5. 테스트용 리스너·임시 포트 등을 실험 종료 후 정리한다.

단순 Outbound 통신만으로 데이터 유출 또는 악성 외부 통신이라고 판정하지 않는다. 이를 의심 이벤트로 분석하려면 목적지 특성, 프로세스, 선행 행위 등 별도의 근거가 필요하다.

### 15.5 통합 Scenario 실행

각 단계의 단독 재현이 확인되면 하나의 `run_id`에서 시나리오를 순서대로 수행한다. 시간 구간과 로그를 정리하고, 단계 간 연결을 지지하거나 반박하는 근거를 평가한다.

통합 실행의 성공은 모든 이벤트가 무조건 하나의 Incident로 묶이는 것이 아니다. 실제 행위와 Ground Truth에 부합하는 이벤트만 연결되고, 무관한 정상·Noise 이벤트는 배제되어야 한다.

### 완료 기준

- 네 단계에 대한 재현 절차와 예상 로그가 정의되어 있다.
- 각 단계의 실제 관찰 로그와 Ground Truth가 확보되어 있다.
- 단계 간 연결이 증거 기반으로 평가되고, 미확인 사항은 구분되어 있다.
- 전체 Scenario를 재실행해 결과를 비교할 수 있다.

---

## 16. Ground Truth 작성 기준

Ground Truth는 탐지 시스템이 만든 예측이 아니라 실험자가 수행한 행위의 정답 기록이다.

| 항목 | 목적 |
| --- | --- |
| `run_id`, `step_id` | 실험과 세부 행위 식별 |
| 실행 시각 또는 시간 구간 | 로그 소스 간 이벤트 대응 |
| 실행자, 출발지, 대상 | 행위 주체 및 네트워크 문맥 식별 |
| 행동·입력·명령 | 재현성과 정답 근거 확보 |
| 정답 라벨 | 정상·Noise·공격 시도 등 분류 |
| 기대 로그 | 수집 검증 대상 지정 |
| 관찰 로그·증거 경로 | 실제 생성 결과 검증 |
| 결과 상태·한계 | 성공·실패·미관측·불명확 구분 |

실험별 CSV는 프로젝트에서 합의한 열 이름과 인코딩을 사용한다. Backend 및 Detection 담당자와 협의 없이 의미가 다른 필드를 동일한 이름으로 사용하지 않는다.

공격 시도(`attempt`)와 관찰된 효과(`observed_effect`)를 별도 필드 또는 명확한 라벨로 구분한다. 로그에 직접 나타나지 않는 애플리케이션 내부 결과는 다른 자료로 확인하지 않는 한 성공으로 표시하지 않는다.

익명화 이전의 IP·세션 식별자 매핑 정보는 접근이 통제된 영역에서만 관리하며 공개 저장소에 넣지 않는다.

---

## 17. Raw Log 수집과 정제

### 대표 수집 경로

```text
Nginx     /var/log/nginx/access.log
Suricata  /var/log/suricata/eve.json
auditd    /var/log/audit/audit.log
```

실제 설정에서 경로가 다른 경우 서비스 설정을 기준으로 확인한다.

### 수집 절차

```text
서비스·로그 수집 상태 확인
           ↓
실험 조건 및 UTC 시작 시각 기록
           ↓
정상·공격·호스트·네트워크 행위 수행
           ↓
UTC 종료 시각 기록
           ↓
해당 구간 Raw Log 수집
           ↓
누락·중복·로그 간 대응 확인
           ↓
민감정보 제거 및 형식 검증
           ↓
Ground Truth 연결
           ↓
재현 README와 최소 샘플 공유
```

### 정제 원칙

- 원본 로그와 공개용 샘플은 별도의 보관 위치로 관리한다.
- 세션 ID, Cookie, 비밀번호, 인증 헤더 등 민감한 내용은 제거한다.
- 문서용 IP 대역(예: `192.0.2.0/24`)을 이용할 때는 모든 로그에서 동일한 실체를 일관되게 치환한다.
- JSONL 자료는 한 줄이 유효한 JSON 객체인지 확인한다.
- 원본에서 필드를 추렸다면 전체 원본이 아닌 축약 샘플임을 명시한다.
- 경보가 없었던 실험에서 `alert`를 임의로 만들어 실제 관찰값처럼 기록하지 않는다.
- 정상 또는 실험과 무관한 이벤트를 무조건 삭제하지 않고 Noise와 오염 가능성을 검토한다.

### 완료 기준

- 샘플만으로 로그 소스·실험 ID·생성 조건을 설명할 수 있다.
- 원본의 주요 이벤트 의미가 정제 과정에서 왜곡되지 않는다.
- Parser가 필요한 필드와 검증용 Ground Truth를 확보할 수 있다.

---

## 18. Repository 구조와 데이터 산출물

Lab 관련 자료는 아래 구조를 기준으로 관리한다. 실제로 생성되지 않은 시나리오의 파일은 작업 과정에서 추가하며, 예시 구조를 완료된 산출물 목록으로 해석하지 않는다.

```text
lab/
├── README.md
├── dvwa/                 # 실습 대상 구성·운영 문서
├── nginx/                # Reverse Proxy 설정·로그 설명
├── suricata/             # IDS 설정·필드 설명
├── auditd/               # 감사 규칙·필드 설명
├── scenarios/
│   ├── baseline/
│   │   ├── README.md
│   │   └── ground-truth.csv
│   ├── noise/
│   │   ├── README.md
│   │   └── ground-truth.csv
│   └── scenario-b/
│       ├── README.md
│       └── ground-truth.csv
└── samples/
    ├── nginx/
    ├── suricata/
    └── auditd/

docs/
├── roles/
│   └── telemetry-lab-guide.md
├── infrastructure/
└── progress/
    ├── README.md
    ├── TEMPLATE.md
    └── YYYY-MM-DD/
```

실험마다 README에 실행 조건과 재현 절차를 작성하고, 로그 샘플·Ground Truth의 파일 이름과 실험 ID를 연결한다. 날짜별 진행 기록에는 변경·검증 과정과 실제 담당자를 기록한다.

---

## 19. Backend / Data 담당자와의 협업

Lab 담당자는 단순한 파일 묶음이 아니라 Parser와 Event Schema 설계에 필요한 입력 규격을 전달한다.

### 전달 사항

- Nginx·Suricata·auditd의 정제된 대표 로그와 형식 설명
- Timestamp, IP·Port, URI·Method, User·Process, `flow_id` 등 실제 존재하는 필드
- 필드의 의미·누락 조건·자료형·로그 생성 조건
- 실험 ID와 Ground Truth
- 비정상 레코드, 파싱 예외, 익명화로 인한 제약

Backend 담당자는 정규화·저장 모델을 정의하고, Lab 담당자는 원본 로그의 실제 의미와 생성 조건을 검증한다. 스키마 변경이 필요하면 상호 합의하여 샘플과 문서를 함께 수정한다.

---

## 20. Detection / Correlation 담당자와의 협업

대표 탐지 범위는 다음과 같이 구분한다.

```text
DET-001  Network Recon / Port Scan
DET-002  Web Attack Attempt
DET-003  Suspicious Host Activity
DET-004  Outbound Network Event
```

Lab 담당자는 각 탐지 규칙을 검증할 때 정상 자료, Noise, 공격 시도 자료와 Ground Truth를 함께 제공한다.

### 공동 검토 기준

1. 탐지 규칙이 실제 어떤 로그 필드를 근거로 삼는가?
2. 유사한 정상 입력이나 반복 요청에서 오탐이 발생하는가?
3. 공격 요청·IDS Alert·실제 공격 효과를 구분하는가?
4. Nginx와 Suricata 이벤트가 동일 요청임을 뒷받침하는가?
5. Host·Network·Web 이벤트의 연결에 필요한 추가 필드가 있는가?
6. 동일 IP 또는 시간 근접성만으로 무관한 이벤트를 묶지 않는가?
7. `correlation_reason`과 `confidence`에 관찰 사실과 추론 근거가 표현되는가?

단일 탐지 규칙의 성공이 Incident Reconstruction의 성공을 의미하지 않는다. 정답 라벨과 연관분석 결과를 비교해 잘못된 탐지·누락·연결을 구분해야 한다.

---

## 21. Frontend / Visualization 담당자와의 협업

Frontend 담당자에게는 사건의 단계별 시각, 행위 주체와 대상, 관련 로그, 각 단계의 탐지 및 연관 근거를 제공한다.

- Timeline: 이벤트 순서, 시각, 탐지 종류, 근거 로그
- Attack Path: 실제 관찰된 연결과 분석 결과에서 추정한 연결의 구분
- Evidence View: 원본 데이터 출처, 주요 필드, Ground Truth 참조
- Scenario View: 단계별 검증 가능 여부와 불확실성

실제 로그 기반 예시와 UI 설계용 Mock Data는 명확히 구분한다. 화면에 연결선을 표시했다는 이유만으로 기술적 인과관계가 입증된 것은 아니다.

---

## 22. 통합 검증 및 최종 완료 기준

### 22.1 통합 검증 순서

```text
실험 재현 가능
       ↓
기대한 로그의 실제 생성
       ↓
Parser의 정상 해석 및 정규화
       ↓
Detection과 Ground Truth 대조
       ↓
Correlation의 사건 연결·무관 이벤트 배제
       ↓
Incident Reconstruction의 근거 확인
       ↓
Timeline / Attack Path / Evidence 시각화
```

### 22.2 Lab 영역 완료 조건

- [ ] 공용 Lab 서버가 안정적으로 운영되고 승인된 장치만 접근할 수 있다.
- [ ] 팀원별 계정과 권한이 분리되어 있다.
- [ ] DVWA와 Nginx가 의도한 프록시·격리 구조로 동작한다.
- [ ] Suricata와 auditd가 목적에 맞는 텔레메트리를 제공한다.
- [ ] 정상 Baseline과 Noise가 재현되고 검증용 자료가 확보되어 있다.
- [ ] Scenario B의 네 단계가 각각 재현 가능하다.
- [ ] 각 단계의 로그·Ground Truth·관찰 한계가 기록되어 있다.
- [ ] 민감정보가 제거된 개발용 샘플을 다른 담당자에게 전달할 수 있다.
- [ ] 단일 단계와 통합 Scenario 검증에 필요한 자료가 준비되어 있다.
- [ ] 설정 변경·서버 재시작·실험 종료 후 복구 절차가 정리되어 있다.

완료 여부의 근거는 체크 표시 자체가 아니라 실제 서비스 출력, 실험 자료, 관련 검증 기록과 연동 테스트 결과다.

---

## 23. 보안 및 운영 관리 원칙

### 23.1 Repository에 포함하지 않을 자료

- SSH Private Key, 비밀번호, API Token, 인증 헤더
- Tailscale 인증키 및 팀원 초대·공유 링크
- 실제 Cookie, 세션 ID, 민감한 계정 정보
- 운영 환경 `.env`, DB 비밀번호, 전체 원본 로그
- 실험과 무관한 개인 정보 및 공개가 불필요한 네트워크 매핑

공유 가능한 설정은 `.example` 파일이나 플레이스홀더 형태로 제공한다.

### 23.2 변경 및 복구

1. 변경 대상과 팀원 접속·서비스·데이터에 대한 영향을 확인한다.
2. 변경 전 설정 백업 및 되돌리기 수단을 확보한다.
3. 적용 후 최소 검증을 수행하고 실제 결과를 기록한다.
4. 실험 종료 시 임시 리스너·포트·방화벽 예외·감사 규칙을 정리한다.
5. 장기 운영에 필요한 서비스 설정과 테스트용 일시 변경을 구분한다.

### 23.3 장애 진단 기준

| 현상 | 우선 확인할 영역 |
| --- | --- |
| 서버에 연결되지 않음 | Tailnet 가입·장치 등록·접근 정책·Tailscale 통신 |
| SSH 공개키 인증 실패 | Linux 사용자·개인키/공개키 대응·권한·SSH 설정 |
| DVWA 접근 실패 | Tailscale → Nginx → Reverse Proxy → Docker/DVWA |
| Nginx 로그 누락 | 요청 경로·서버 블록·Access Log 설정·시각 |
| Suricata 로그 누락 | 서비스 상태·감시 인터페이스·EVE 설정·실제 패킷 |
| IDS Alert 미발생 | 트래픽 관측과 룰 매칭의 구분·룰셋·`HOME_NET` |
| auditd 이벤트 누락 | 감사 규칙·시스템 호출·Docker 관찰 범위 |
| 이벤트 연관 실패 | UTC·시간 정밀도·IP/Port·URI·Flow·익명화 영향 |

서버나 계정, SSH 키를 반복해서 삭제·재생성하기 전에 실제 상태를 먼저 확인한다.

---

## 참고 문서

- [Project README](../../README.md) — 프로젝트 목표 및 전체 파이프라인
- [Project Overview](../project-overview.md) — 전체 구조 및 역할 연계
- [Project Scope](../project-scope.md) — 범위와 대표 시나리오
- [Git / GitHub Guide](../history/git-github-guide.md) — 브랜치·PR 운영 규칙
- [Infrastructure Docs](../infrastructure/) — 서버 구성, 접근 방식, 검증 결과
- [Lab Scenario Docs](../../lab/scenarios/) — 실험별 재현 절차, Ground Truth, 관찰 결과
- [Development Progress](../progress/README.md) — 날짜별 작업 기록

