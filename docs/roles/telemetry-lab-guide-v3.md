# Telemetry / Lab 담당자 진행 지침서

## 1. 문서 목적

본 문서는 「침해사고 로그 분석 및 공격 추적 플랫폼」 프로젝트에서 Telemetry / Lab 담당자가 프로젝트 시작 단계부터 실습환경을 구축하고, 로그를 확보하며, 다른 담당자와 연계하여 통합 검증까지 진행하기 위한 기준을 정리한 지침서이다.

본 문서는 설치 명령어나 세부 설정값을 나열하는 실행 매뉴얼이 아니라, 각 단계에서 무엇을 구축해야 하는지, 무엇을 확인해야 하는지, 어떤 결과물을 남겨야 하는지를 정의하는 것을 목적으로 한다.

구체적인 설치 방법과 명령어는 각 도구의 공식 문서와 별도 실행 문서를 참고하여 진행한다. 단, 프로젝트 구조나 보안성에 직접 영향을 주는 사항은 본 문서에서 기준을 제시한다.

---

## 2. Lab 담당자의 역할

Telemetry / Lab 담당자는 프로젝트에서 실제 데이터가 발생하는 실습환경을 담당한다.

주요 역할은 다음과 같다.

```text
실습환경 구축
    ↓
공격 및 정상 행위 재현
    ↓
Network / Web / Host 로그 생성
    ↓
로그 구조 및 품질 검증
    ↓
Sample Log + Ground Truth 제공
    ↓
Backend / Detection 개발 지원
    ↓
Scenario 기반 통합 검증
```

Lab 담당자의 최종 목표는 단순히 Ubuntu Server나 DVWA를 실행하는 것이 아니다.

최종적으로 다음 조건을 만족하는 실습환경을 제공해야 한다.

```text
1. 팀원이 공동으로 접근할 수 있는 통제된 실습환경
2. 동일한 시나리오를 반복해서 재현할 수 있는 환경
3. Network / Web / Host 영역의 로그를 함께 확보할 수 있는 환경
4. 어떤 행위가 어떤 로그를 발생시켰는지 설명할 수 있는 환경
5. 다른 담당자가 Parser, Detection, Correlation을 개발할 수 있는 데이터 제공 환경
```

---

## 3. 전체 목표 구조

최종적인 Lab 환경은 다음 구조를 기준으로 한다.

```text
                       Team Members
            ┌──────────────┼──────────────┐
            │              │              │
          Kali          Team PC        Team PC
            │              │              │
            └──────────────┼──────────────┘
                           │
                       Tailscale
                           │
                           ▼
                ┌────────────────────┐
                │ Ubuntu Server VM   │
                │                    │
                │ SSH Access         │
                │                    │
                │ Nginx              │
                │   │                │
                │   ▼                │
                │ DVWA               │
                │                    │
                │ Suricata           │
                │ auditd             │
                └─────────┬──────────┘
                          │
                          ▼
                     Raw Telemetry
                ┌─────────┼─────────┐
                │         │         │
              Nginx    Suricata   auditd
                │         │         │
                └─────────┼─────────┘
                          │
                          ▼
                   Backend / Data
                          │
                          ▼
               Detection / Correlation
                          │
                          ▼
              Incident Reconstruction
                          │
                          ▼
              Frontend / Visualization
```

각 도구의 역할은 다음과 같이 구분한다.

```text
DVWA
→ 공격 및 정상 Web Request를 발생시키기 위한 실습 대상

Nginx
→ HTTP 요청을 관찰하기 위한 Web Telemetry

Suricata
→ Network Flow 및 Alert를 확인하기 위한 Network Telemetry

auditd
→ 서버 내부 Process, User, File 등의 행위를 확인하기 위한 Host Telemetry

Tailscale
→ 팀원이 외부에서 Lab Server에 접근하기 위한 통제된 사설 연결
```

---

# 4. Phase 1 — 가상 실습 서버 구축

## 4.1 목적

팀 프로젝트 전체에서 공통으로 사용할 Linux 기반 실습 서버를 준비한다.

물리 서버를 별도로 운영하지 않는 경우 Lab 담당자의 PC에서 Ubuntu Server VM을 운영할 수 있다.

```text
Lab 담당자 PC
└─ Virtual Machine
   └─ Ubuntu Server
```

Ubuntu Server는 이후 DVWA, Nginx, Suricata, auditd와 원격접속 환경이 설치되는 공통 기반이 된다.

---

## 4.2 수행 작업

- 가상화 환경을 선정한다.
- Ubuntu Server VM을 생성한다.
- 프로젝트 기간 동안 안정적으로 운영할 수 있도록 CPU, Memory, Storage를 할당한다.
- Ubuntu Server 기본 업데이트 및 네트워크 상태를 확인한다.
- 서버 Hostname과 시간대 등 기본 환경을 정리한다.
- 원격 설정 변경으로 문제가 발생했을 때 복구할 수 있도록 Snapshot 정책을 정한다.

---

## 4.3 주의 및 검토 사항

### VM 자원

DVWA만 실행하는 환경이 아니라 이후 Docker, Nginx, Suricata, auditd가 함께 동작한다.

따라서 최소 실행만 가능한 자원보다 로그 수집과 공격 테스트까지 고려한 여유 있는 구성이 필요하다.

### 네트워크 구조

VM의 Network Mode를 선택할 때 이후 Tailscale 및 원격 접근 구조를 고려한다.

필요 이상의 Public Port Forwarding을 구성하지 않는다.

### Snapshot

Nginx, Suricata, auditd와 같은 System 설정 변경 전에는 복구 지점을 확보하는 것을 권장한다.

---

## 4.4 완료 확인 항목

- [ ] Ubuntu Server VM이 정상적으로 부팅된다.
- [ ] 외부 Network 통신이 가능하다.
- [ ] 서버 시간 및 Timezone이 정상적으로 설정되어 있다.
- [ ] 프로젝트 기간 동안 사용할 기본 자원이 확보되어 있다.
- [ ] VM 복구 방법 또는 Snapshot 정책이 정리되어 있다.

---

## 4.5 산출물

다음 내용을 Lab 환경 문서에 기록한다.

```text
- 사용한 가상화 환경
- Ubuntu Server 버전
- VM 기본 자원 구성
- Hostname 정책
- Network 구성 개요
- Snapshot / Backup 정책
```

권장 문서:

```text
lab/environment/README.md
```

---

# 5. Phase 2 — 원격 접근 및 사용자 계정 구성

## 5.1 목적

팀원이 동일한 Ubuntu Server에 안전하게 접근하면서도 사용자별 작업을 구분할 수 있도록 한다.

권장 구조는 Ubuntu Server VM 자체가 Tailscale에 연결되는 형태이다.

```text
Team Member
     │
 Tailscale
     │
     ▼
Ubuntu Server VM
```

Lab 담당자의 Host PC만 Tailscale에 연결하고 VM으로 다시 Routing하는 구조는 특별한 이유가 없는 한 피한다.

---

## 5.2 수행 작업

- Ubuntu Server VM에 Tailscale이 직접 연결되어 있는지 확인한다.
- 설치되어 있지 않다면 Ubuntu VM 자체를 Tailnet에 연결한다.
- 팀원별 Tailscale 접근 방식을 결정한다.
- Ubuntu Server에 팀원별 Linux 사용자 계정을 생성한다.
- 각 계정으로 SSH 접속이 가능한지 확인한다.
- 관리자 권한이 필요한 담당자와 일반 사용자 권한을 구분한다.

---

## 5.3 권장 계정 구조

하나의 Ubuntu 계정을 네 명이 공동으로 사용하지 않는다.

```text
Ubuntu Server
├─ User A
├─ User B
├─ User C
└─ User D
```

모든 사용자는 같은 Server IP에 접근하지만 자신의 Linux 계정으로 로그인한다.

이를 통해 파일 소유권, 로그인 기록, 작업 범위를 구분하기 쉽도록 한다.

---

## 5.4 권한 관리

초기 기준은 다음과 같이 설정한다.

```text
Lab 담당자
└─ 서버 설정 및 관리자 작업 담당

그 외 담당자
└─ 일반 사용자 권한
```

Nginx, Suricata, auditd, Docker, System Service 등 서버 전체에 영향을 주는 변경은 Lab 담당자가 중심이 되어 관리한다.

필요한 경우에만 다른 담당자에게 관리자 권한을 추가한다.

---

## 5.5 주의 및 검토 사항

- 하나의 Tailscale 계정을 팀 전체가 공유하지 않는다.
- Tailscale Auth Key, Share Link, 사용자 비밀번호를 Repository에 기록하지 않는다.
- Ubuntu 계정 이름이나 실제 Tailscale IP처럼 환경을 특정할 수 있는 값은 공개 문서에서 필요 이상으로 노출하지 않는다.
- 외부에서 SSH 접근이 가능하더라도 Public Internet에 직접 SSH Port를 노출하는 방식은 기본 구조로 사용하지 않는다.
- 실습 서버 접근과 DVWA Web 접근은 별개의 권한으로 생각한다.

---

## 5.6 완료 확인 항목

- [ ] Ubuntu VM 자체가 Tailscale에 연결되어 있다.
- [ ] 팀원별 Tailscale 접근이 가능하다.
- [ ] 팀원별 Ubuntu 사용자 계정이 존재한다.
- [ ] 각 사용자가 자신의 계정으로 SSH 접속할 수 있다.
- [ ] 관리자 권한 범위가 구분되어 있다.
- [ ] Public Internet에 불필요한 관리 Port가 노출되어 있지 않다.

---

## 5.7 산출물

```text
- Lab 원격접속 구조도
- 사용자 계정 운영 원칙
- 관리자 권한 정책
- 접속 시 필요한 정보의 종류
- 민감정보 관리 기준
```

권장 문서:

```text
lab/access/README.md
```

실제 Password, Auth Key, Invite Link는 문서에 포함하지 않는다.

---

# 6. Phase 3 — DVWA 실습 대상 구축

## 6.1 목적

DVWA를 Web Attack Attempt 및 정상 Web Request를 발생시키기 위한 실습 대상으로 구성한다.

```text
Kali / Test Client
        │
        ▼
       DVWA
```

DVWA는 프로젝트의 분석 대상 환경이며 프로젝트 자체의 최종 시스템은 아니다.

---

## 6.2 수행 작업

- Docker 및 Container 실행 환경을 준비한다.
- 공식 DVWA 환경을 기준으로 DVWA를 구축한다.
- DVWA와 Database가 정상적으로 동작하는지 확인한다.
- 서버 재시작 이후의 실행 정책을 확인한다.
- DVWA의 직접 노출 범위를 확인한다.
- 추후 Nginx Reverse Proxy를 앞에 배치할 수 있는 구조로 유지한다.

---

## 6.3 중요 설계 기준

DVWA는 의도적으로 취약하게 제작된 Web Application이다.

따라서 Public Internet에 직접 노출하지 않는다.

권장 형태:

```text
Public Internet
     │
     X
    DVWA

Controlled Lab
     │
     O
    DVWA
```

공식 Docker Compose 구성도 기본적으로 Host의 Loopback 주소를 이용하여 DVWA를 외부에 직접 노출하지 않는 방향을 제공한다.

향후 팀원의 Web 접근은 가능한 한 Nginx를 경유하도록 구성한다.

---

## 6.4 주의 및 검토 사항

- DVWA를 실제 서비스처럼 Public Server에 운영하지 않는다.
- DVWA 자체의 취약점 수정이나 기능 확장은 프로젝트의 핵심 범위가 아니다.
- DVWA Container와 Database Container의 관계를 문서화한다.
- Container 재생성 시 테스트 데이터가 어떻게 유지되는지 확인한다.
- 공격 테스트는 팀의 통제된 실습환경 안에서만 수행한다.

---

## 6.5 완료 확인 항목

- [ ] DVWA가 정상적으로 실행된다.
- [ ] Database와 정상적으로 연동된다.
- [ ] 정상 페이지 접근이 가능하다.
- [ ] 재시작 및 복구 방법이 확인되어 있다.
- [ ] Public Internet에 직접 노출되지 않는다.
- [ ] Nginx를 앞단에 연결할 수 있는 구조가 확보되어 있다.

---

## 6.6 산출물

```text
- DVWA 구성 개요
- Container 구조
- 서비스 접근 구조
- 실행 및 복구 방법
- 보안 범위
```

권장 문서:

```text
lab/dvwa/README.md
```

---

# 7. Phase 4 — Nginx Web Telemetry 구성

## 7.1 목적

DVWA로 전달되는 HTTP 요청을 Nginx가 먼저 수신하도록 구성하고, 이를 통해 Web Request에 대한 관측 지점을 확보한다.

최종 구조:

```text
Kali / Test Client
        │
        ▼
      Nginx
        │
        ▼
       DVWA
```

이후 Web Attack Attempt를 분석할 때 DVWA 내부 상태만 보는 것이 아니라 Nginx Access Log를 근거 데이터로 사용할 수 있어야 한다.

---

## 7.2 수행 작업

- Ubuntu Server에 Nginx를 구성한다.
- Nginx를 DVWA의 Reverse Proxy로 배치한다.
- 팀원의 Web 요청이 Nginx를 통해 DVWA로 전달되도록 한다.
- Access Log와 Error Log의 위치를 정리한다.
- Parser 및 Detection에 필요한 Web Field가 실제로 기록되는지 확인한다.
- 정상 요청과 공격성 요청이 모두 동일한 관측 경로를 통과하도록 한다.

---

## 7.3 확인해야 할 주요 정보

Nginx Access Log에서 최소한 다음과 같은 정보의 확보 가능 여부를 확인한다.

```text
Timestamp
Source IP
HTTP Method
Request URI
Status Code
User-Agent
```

프로젝트 진행 중 필요에 따라 추가 Field를 검토할 수 있다.

---

## 7.4 주의 및 검토 사항

### DVWA 직접 접근 우회

테스트 사용자가 Nginx를 우회하여 DVWA Container Port로 직접 접근하면 Web Telemetry가 일관되지 않게 된다.

따라서 정상적인 테스트 경로를 다음과 같이 통일한다.

```text
Client
  ↓
Nginx
  ↓
DVWA
```

### Client IP

Reverse Proxy 구성 이후 Nginx Log에 실제 요청자의 IP가 올바르게 남는지 반드시 확인한다.

### 로그 형식

기본 Access Log만으로 필요한 Field를 충분히 확보할 수 있는지 Backend / Detection 담당자와 함께 검토한다.

필요한 경우 프로젝트용 Log Format을 별도로 설계할 수 있다.

---

## 7.5 협업 지점

### Backend / Data

Nginx Sample Log를 가능한 한 이 단계에서 전달한다.

Backend 담당자는 해당 Sample을 기준으로 Nginx Parser 개발을 시작할 수 있다.

### Detection / Correlation

어떤 Request를 Web Attack Attempt로 분류할 것인지 필요한 Field를 함께 검토한다.

---

## 7.6 완료 확인 항목

- [ ] DVWA 요청이 Nginx를 통해 전달된다.
- [ ] 정상 요청에 대한 Access Log가 생성된다.
- [ ] 실제 Client IP가 확인된다.
- [ ] Method, URI, Status 등 주요 Field가 확인된다.
- [ ] DVWA 직접 접근 우회가 기본 테스트 경로에서 제외되어 있다.
- [ ] Backend 개발용 Sample Log가 확보되어 있다.

---

## 7.7 산출물

```text
- Nginx ↔ DVWA 연결 구조
- 프로젝트용 Nginx 설정 파일 또는 설정 변경 내용
- Access Log Field 설명
- 정상 요청 Sample Log
- Web Attack Attempt Sample Log
```

권장 구조:

```text
lab/nginx/
├─ README.md
└─ config/
```

Sample Log:

```text
tests/fixtures/nginx/
```

---

# 8. Phase 5 — Suricata Network Telemetry 구성

## 8.1 목적

Kali 또는 다른 Test Client에서 Ubuntu Server로 전달되는 Network Activity를 관찰하여 Network Telemetry를 확보한다.

```text
Kali
  │
  │ Network Traffic
  ▼
Ubuntu Server
  │
  ▼
Suricata
  │
  ▼
EVE JSON
```

Suricata는 Network Recon, HTTP Traffic, Network Flow 및 IDS Alert의 근거 데이터로 사용한다.

---

## 8.2 수행 작업

- Ubuntu Server에 Suricata를 구성한다.
- 실제 테스트 Traffic이 통과하는 Network Interface를 확인한다.
- Suricata가 해당 Interface를 감시하도록 구성한다.
- Lab 환경에 맞는 HOME_NET 범위를 정한다.
- EVE JSON 출력 상태를 확인한다.
- Network Flow, HTTP, Alert 등 프로젝트에서 사용할 Event Type을 검토한다.
- 실제 테스트 Traffic을 발생시켜 로그를 확인한다.

---

## 8.3 Tailscale 환경에서의 중요 사항

Tailscale을 사용하는 경우 실제 테스트 Traffic이 일반 Ethernet Interface와 다른 경로에서 관찰될 수 있다.

따라서 Suricata 설정 전에 다음 질문에 먼저 답해야 한다.

```text
"Kali에서 Ubuntu의 Tailscale 주소로 보낸 Traffic이
Ubuntu의 어느 Interface에서 관찰되는가?"
```

Interface를 추측하여 설정하지 않고 실제 Traffic 흐름을 확인한 뒤 감시 대상을 정한다.

---

## 8.4 HOME_NET

Suricata에서 `HOME_NET`은 보호 대상 Network를 정의하는 중요한 기준이다.

Tailscale은 일반적인 `192.168.x.x` 형태가 아닌 주소를 사용할 수 있으므로 기본값을 그대로 사용하는 것이 적절한지 검토해야 한다.

초기에는 Target Ubuntu Server를 명확하게 내부 자산으로 구분할 수 있는 구성을 권장한다.

---

## 8.5 EVE JSON

Suricata의 EVE 출력은 Alert뿐 아니라 Flow, HTTP 등 다양한 Event를 JSON 형식으로 기록할 수 있다.

프로젝트에서는 최소한 다음 정보를 확보할 수 있는지 확인한다.

```text
Timestamp
Source IP
Destination IP
Source Port
Destination Port
Protocol
Event Type
Flow Identifier
Alert 정보
HTTP 관련 정보
```

---

## 8.6 주의 및 검토 사항

Suricata에서 Traffic이 보인다고 해서 반드시 Alert가 발생하는 것은 아니다.

```text
Traffic 관찰
→ Flow / Protocol Event

Detection Rule 일치
→ Alert Event
```

따라서 초기 완료 기준을 "공격마다 Alert가 발생하는 것"으로 잡지 않는다.

먼저 다음 순서로 검증한다.

```text
Traffic 관찰
    ↓
EVE JSON 생성
    ↓
Field 확인
    ↓
필요한 Detection Rule 검토
```

---

## 8.7 협업 지점

### Backend / Data

EVE JSON Sample을 제공하여 Suricata Parser 및 Normalization 개발을 시작할 수 있도록 한다.

### Detection / Correlation

어떤 Network Event를 탐지 대상으로 사용할 것인지 협의한다.

예:

```text
Network Recon
Suspicious HTTP Activity
Outbound Network Event
```

Suricata 자체 Alert와 프로젝트 Detection Rule의 역할을 구분한다.

---

## 8.8 완료 확인 항목

- [ ] 실제 테스트 Traffic이 관찰되는 Interface가 확인되어 있다.
- [ ] Suricata가 해당 Traffic을 수집한다.
- [ ] HOME_NET 기준이 프로젝트 환경과 일치한다.
- [ ] EVE JSON이 생성된다.
- [ ] 주요 Network Field가 확인된다.
- [ ] Backend 개발용 Sample Log가 확보되어 있다.
- [ ] Detection 담당자와 사용할 Event 범위가 논의되어 있다.

---

## 8.9 산출물

```text
- Network 관측 구조도
- 감시 Interface 선정 근거
- HOME_NET 구성 기준
- Suricata 설정 변경 사항
- EVE JSON 주요 Field 설명
- 정상 Traffic Sample
- Network Recon Sample
```

권장 구조:

```text
lab/suricata/
├─ README.md
├─ config/
└─ rules/
```

Sample Log:

```text
tests/fixtures/suricata/
```

---

# 9. Phase 6 — auditd Host Telemetry 구성

## 9.1 목적

Web 또는 Network Event 이후 Ubuntu Host 내부에서 발생한 행위를 기록한다.

```text
Web / Network Activity
          │
          ▼
   Ubuntu Host Activity
          │
          ▼
        auditd
          │
          ▼
      Host Evidence
```

Nginx와 Suricata가 요청과 Network Traffic을 설명한다면 auditd는 Process, User, File, System Activity 등의 Host Evidence를 보완한다.

---

## 9.2 수행 작업

- Ubuntu Server에 Linux Audit 환경을 구성한다.
- 기본 Audit 상태와 기존 Rule을 확인한다.
- Scenario에서 관찰할 Host Activity를 정의한다.
- 필요한 행위만 수집할 수 있도록 프로젝트용 Rule 범위를 설계한다.
- 실제 Host Activity 발생 후 로그가 남는지 확인한다.
- Docker 내부 DVWA Activity가 Host auditd에서 어떤 형태로 관찰되는지 검증한다.
- 로그 양이 지나치게 증가하지 않는지 확인한다.

---

## 9.3 Rule 설계 원칙

처음부터 모든 Process, File, System Call을 기록하려 하지 않는다.

프로젝트에서 실제로 사용할 Evidence를 먼저 정의한다.

예:

```text
Process 실행
Executable
User / UID
특정 File 또는 Directory 변경
특정 System Activity
```

그 후 필요한 Rule만 구성한다.

---

## 9.4 Docker 환경 검증

DVWA가 Container 환경에서 동작하는 경우 Container 내부의 행위가 Host의 auditd에서 프로젝트가 원하는 형태로 기록된다고 가정하지 않는다.

반드시 실제 로그를 확인한다.

```text
DVWA 내부 행위
      ↓
Ubuntu Host
      ↓
auditd
      ↓
필요한 Evidence 존재 여부 확인
```

필요한 정보가 충분하지 않은 경우 다음 사항을 팀과 검토한다.

```text
- auditd Rule 변경
- Host Activity Scenario 조정
- 보조 Host Telemetry 도입
- 실습 구조 변경 필요 여부
```

프로젝트 범위를 변경하는 결정은 Lab 담당자 단독으로 확정하지 않는다.

---

## 9.5 협업 지점

### Detection / Correlation

Detection 담당자가 Host Event를 판단하기 위해 필요한 Field를 먼저 협의한다.

예:

```text
User
Process
Executable
Path
Result
Timestamp
```

### Backend / Data

실제 auditd Sample을 제공하여 Parser와 Event Schema 설계가 Raw Log 구조와 일치하도록 한다.

---

## 9.6 완료 확인 항목

- [ ] auditd가 정상적으로 동작한다.
- [ ] 프로젝트에서 필요한 Host Activity가 정의되어 있다.
- [ ] 필요한 범위의 Audit Rule이 구성되어 있다.
- [ ] 테스트 Host Activity가 로그에 기록된다.
- [ ] Docker 환경에서의 관측 가능성이 검증되어 있다.
- [ ] 불필요한 로그 폭증이 발생하지 않는다.
- [ ] Backend / Detection 개발용 Sample이 확보되어 있다.

---

## 9.7 산출물

```text
- Host Telemetry 대상 정의
- 프로젝트용 Audit Rule
- 주요 auditd Field 설명
- Host Activity Sample Log
- Docker 환경 관측 결과
- 알려진 제약 사항
```

권장 구조:

```text
lab/auditd/
├─ README.md
└─ rules/
```

Sample Log:

```text
tests/fixtures/auditd/
```

---

# 10. Phase 7 — 시간 및 로그 기준 통일

## 10.1 목적

Nginx, Suricata, auditd에서 발생한 Event를 시간 순서대로 연결할 수 있도록 Timestamp 기준을 정리한다.

```text
Network Recon
14:01
   ↓
Web Attack
14:04
   ↓
Host Activity
14:06
   ↓
Outbound Event
14:08
```

Event Correlation에서 시간 정보는 핵심 연결 기준 중 하나이다.

---

## 10.2 수행 작업

- Ubuntu Server와 Test Client의 시간 동기화 상태를 확인한다.
- 각 Log Source가 사용하는 Timestamp 형식을 확인한다.
- Timezone 또는 UTC 변환 기준을 Backend 담당자와 합의한다.
- 원본 로그의 시간 표현과 Normalized Event의 시간 표현을 구분한다.
- 로그 보관 위치와 기본 Rotation 정책을 확인한다.

---

## 10.3 주의 및 검토 사항

각 Log Source가 동일한 형식으로 시간을 기록한다고 가정하지 않는다.

```text
Nginx
Suricata
auditd
```

각각 다른 Timestamp 표현을 사용할 수 있다.

원본 로그를 억지로 수정하지 않고 Backend의 Normalization 단계에서 공통 형식으로 변환하도록 한다.

---

## 10.4 완료 확인 항목

- [ ] Ubuntu Server 시간이 동기화되어 있다.
- [ ] Test Client 시간이 동기화되어 있다.
- [ ] 각 Log Source의 Timestamp 형식이 기록되어 있다.
- [ ] Normalized Event의 시간 기준이 합의되어 있다.
- [ ] 로그 보관 및 Rotation 상태가 확인되어 있다.

---

## 10.5 산출물

```text
- Log Source별 Timestamp 형식
- 프로젝트 공통 시간 기준
- Log 저장 위치 목록
- Log Rotation / 보관 정책
```

권장 문서:

```text
lab/logging/README.md
```

---

# 11. Phase 8 — 정상 동작 Baseline 구축

## 11.1 목적

공격 데이터만 수집하지 않고 정상적인 사용에서 어떤 로그가 발생하는지 먼저 확보한다.

이 데이터는 False Positive와 잘못된 Correlation을 검증할 때 기준이 된다.

---

## 11.2 수행 작업

다음과 같은 정상 행위를 수행한다.

```text
DVWA 정상 페이지 접근
정상 로그인
일반 페이지 이동
일반 HTTP Request
일반 Network Connection
```

같은 시간대에 Nginx, Suricata, auditd에서 어떤 로그가 생성되는지 확인한다.

---

## 11.3 주의 및 검토 사항

정상 데이터와 공격 데이터를 명확히 구분하여 보관한다.

Sample Log에 실제 계정 Password, Session Token, Cookie 등의 민감정보가 포함되지 않았는지 확인한다.

---

## 11.4 협업 지점

### Detection / Correlation

정상 Event가 Detection Rule에 의해 공격으로 오탐지되지 않는지 검증하는 기준으로 사용한다.

### Backend / Data

정상 로그도 Parser가 동일하게 처리할 수 있는지 확인한다.

---

## 11.5 완료 확인 항목

- [ ] 정상 Web Request Sample이 존재한다.
- [ ] 정상 Network Event Sample이 존재한다.
- [ ] Host 영역의 정상 로그 형태가 확인되어 있다.
- [ ] 민감정보가 제거된 Test Fixture가 준비되어 있다.
- [ ] 공격 Sample과 정상 Sample이 구분되어 있다.

---

## 11.6 산출물

```text
- 정상 동작 Baseline 문서
- 정상 Nginx Sample
- 정상 Suricata Sample
- 필요한 경우 정상 auditd Sample
```

권장 문서:

```text
lab/scenarios/benign-baseline.md
```

---

# 12. Phase 9 — Scenario B 재현 환경 구축

## 12.1 목적

프로젝트의 핵심 검증 시나리오를 실제 Lab 환경에서 단계별로 재현한다.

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

Lab 담당자의 역할은 이 흐름을 반복해서 실행할 수 있도록 환경과 데이터를 준비하는 것이다.

---

## 12.2 단계별 목표

### Stage 1 — Network Recon

```text
Test Client
    ↓
Network Recon
    ↓
Suricata
```

목표는 Network Recon에 해당하는 Traffic과 관련 Event를 확보하는 것이다.

### Stage 2 — Web Attack Attempt

```text
Test Client
    ↓
Nginx
    ↓
DVWA
```

목표는 동일한 활동이 Nginx Web Log와 Suricata Network Event에 어떻게 나타나는지 확인하는 것이다.

### Stage 3 — Suspicious Host Activity

```text
DVWA / Ubuntu
      ↓
Host Activity
      ↓
auditd
```

목표는 Web Event 이후 발생하는 Host Evidence를 확보하는 것이다.

### Stage 4 — Outbound Network Event

```text
Ubuntu
   ↓
Outbound Connection
   ↓
Suricata
```

외부 무관 시스템을 대상으로 하지 않고 팀이 통제하는 범위의 Test Destination을 사용한다.

---

## 12.3 Ground Truth

Scenario를 실행할 때 실제 행위와 시간을 별도로 기록한다.

Ground Truth에는 최소한 다음 내용이 포함되어야 한다.

```text
Test ID
실행 날짜
Attacker / Test Client
Target Host
각 단계의 시작 시각
사용한 테스트 유형
예상되는 Log Source
예상 Event
실제 생성된 Log
```

Ground Truth는 Detection 및 Correlation 결과가 실제 실험과 일치하는지 확인하기 위한 정답 데이터로 사용한다.

---

## 12.4 주의 및 검토 사항

- 공격 테스트는 반드시 통제된 Lab 환경에서만 수행한다.
- Nginx Request 하나를 실제 침해 성공으로 해석하지 않는다.
- Web Request, Host Activity, Network Event를 서로 다른 Evidence로 구분한다.
- 동일 IP만 존재한다는 이유만으로 모든 Event를 하나의 Incident로 묶지 않는다.
- 시나리오 실행 중 발생한 일반 Background Traffic도 구분하여 기록한다.

---

## 12.5 협업 지점

### Detection / Correlation

Ground Truth와 실제 Detection 결과를 비교한다.

### Backend / Data

각 단계가 Common Event Schema로 정상 변환되는지 확인한다.

### Frontend / Visualization

실제 Scenario의 Event 순서와 Evidence 구조를 전달하여 Timeline / Attack Path 구현에 활용한다.

---

## 12.6 완료 확인 항목

- [ ] Network Recon 단계가 재현된다.
- [ ] Web Attack Attempt 단계가 재현된다.
- [ ] Host Activity 단계가 재현된다.
- [ ] Outbound Network Event 단계가 재현된다.
- [ ] 각 단계에서 필요한 Raw Log가 생성된다.
- [ ] Ground Truth가 작성되어 있다.
- [ ] 동일 Scenario를 다시 실행할 수 있다.

---

## 12.7 산출물

```text
- Scenario B 실행 절차
- Scenario 구조도
- Ground Truth
- 단계별 Raw Log Sample
- Known Limitations
```

권장 문서:

```text
lab/scenarios/scenario-b.md
```

---

# 13. Phase 10 — Data Handoff 및 통합 검증

## 13.1 목적

Lab 환경에서 확보한 데이터가 다른 담당자의 기능으로 실제 전달되는지 확인한다.

Lab 담당자의 업무는 Raw Log 생성에서 끝나지 않는다.

```text
Lab
 ↓
Raw Log
 ↓
Backend Parser
 ↓
Normalization
 ↓
Detection
 ↓
Correlation
 ↓
Incident
 ↓
Frontend
```

전체 흐름에서 Lab Data가 정상적으로 사용되는지 함께 검증한다.

---

## 13.2 Backend / Data로 전달할 내용

```text
- Nginx Sample Log
- Suricata EVE JSON Sample
- auditd Sample Log
- 각 Log Source의 주요 Field
- Timestamp 형식
- Log 생성 조건
- Ground Truth
```

Backend 담당자는 실제 Sample을 기준으로 Parser와 Common Event Schema를 구현한다.

가상의 Log 구조를 먼저 가정하여 구현하지 않도록 실제 Sample을 가능한 한 이른 시점에 제공한다.

---

## 13.3 Detection / Correlation으로 전달할 내용

```text
- Scenario별 실제 행위
- Ground Truth
- 정상 Baseline
- 공격 Sample
- Host / IP / User / Process 관계
- 각 Event를 연결할 수 있는 Field
```

Detection 담당자와 함께 다음 사항을 검증한다.

```text
해당 로그로 실제 행위를 설명할 수 있는가?
필요한 Field가 존재하는가?
정상 Event가 오탐지되지 않는가?
서로 무관한 Event가 잘못 연결되지 않는가?
```

---

## 13.4 Frontend / Visualization으로 전달할 내용

```text
- 실제 Scenario Event 순서
- Attacker / Target 관계
- Host 정보
- Timeline Sample
- Evidence Sample
- Incident에 표시할 주요 정보
```

Frontend는 이를 기준으로 Mock Data와 실제 API 연결 구조를 맞춘다.

---

## 13.5 완료 확인 항목

- [ ] 모든 핵심 Log Source의 Sample이 Backend에 전달되어 있다.
- [ ] Parser가 실제 Raw Log를 처리한다.
- [ ] Detection Rule이 실제 Scenario를 대상으로 검증된다.
- [ ] Correlation 결과가 Ground Truth와 비교된다.
- [ ] Frontend에서 Scenario 흐름을 표현할 수 있다.
- [ ] Raw Log에서 Incident Evidence까지 추적할 수 있다.

---

## 13.6 산출물

```text
- Data Handoff 목록
- 통합 테스트 결과
- Ground Truth 대비 결과
- 발견된 문제 및 수정 사항
- 최종 Sample Dataset
```

권장 문서:

```text
lab/integration/README.md
```

---

# 14. Phase 11 — 실습환경 운영 및 유지관리

## 14.1 목적

프로젝트 기간 동안 환경 변경으로 인해 테스트 결과가 달라지거나 Lab 서버가 복구 불가능한 상태가 되는 것을 방지한다.

---

## 14.2 수행 작업

- 주요 환경 변경 내역을 기록한다.
- 필요한 시점에 VM Snapshot을 생성한다.
- Log 용량과 Disk 사용량을 확인한다.
- 서비스 자동 시작 및 재부팅 이후 상태를 확인한다.
- 팀원이 환경을 변경할 때 Lab 담당자와 내용을 공유하도록 한다.
- Scenario 실행 전후의 환경 상태를 일정하게 유지한다.

---

## 14.3 주의 및 검토 사항

다음 변경은 팀 전체 테스트 결과에 영향을 줄 수 있다.

```text
DVWA 설정
Nginx Log Format
Suricata Rule
HOME_NET
Suricata Interface
auditd Rule
Timezone
Network 구조
Docker 구성
```

이러한 변경은 개인 PC 설정처럼 임의로 변경하지 않고 변경 이유와 영향을 기록한다.

---

## 14.4 완료 확인 항목

- [ ] 주요 설정 변경 이력이 남아 있다.
- [ ] 서버 재부팅 후 핵심 서비스 상태를 확인할 수 있다.
- [ ] Log 용량 관리 기준이 존재한다.
- [ ] 복구 가능한 Snapshot 또는 Backup이 존재한다.
- [ ] Scenario 재현 환경이 일정하게 유지된다.

---

## 14.5 산출물

```text
- 환경 변경 기록
- Snapshot / Backup 기준
- 서비스 점검 항목
- 알려진 문제 및 복구 방법
```

권장 문서:

```text
lab/operations/README.md
```

---

# 15. Git / GitHub 운영 방향

Git과 GitHub의 구체적인 사용 방법은 별도의 Git Workflow 문서에서 관리한다.

본 지침서에서는 Lab 작업에 적용할 기본 방향만 정의한다.

## 15.1 기본 원칙

```text
main
→ 검토가 완료된 통합 상태

Task Branch
→ 개별 작업 단위

Commit
→ 의미 있는 변경 단위 기록

Pull Request
→ 변경 내용을 검토하고 main에 반영
```

사람별로 하나의 장기 Branch를 유지하기보다 작업 단위로 Branch를 생성한다.

예:

```text
chore/dvwa-lab-setup
chore/lab-access
chore/nginx-telemetry
chore/suricata-telemetry
chore/auditd-telemetry
test/scenario-b
```

---

## 15.2 Lab 담당자의 Git 기록 대상

Server에서 수행한 모든 작업이 자동으로 Git 기록이 되는 것은 아니다.

따라서 프로젝트 재현에 필요한 다음 항목을 Repository에 남긴다.

```text
- 환경 구성 문서
- 프로젝트용 설정 파일
- Rule 파일
- Scenario 문서
- Ground Truth
- 민감정보가 제거된 Sample Log
- Integration 결과
```

Ubuntu의 `/etc` 아래에 존재하는 배포판 기본 설정 전체를 그대로 복사하는 방식은 지양한다.

프로젝트에서 실제로 변경했거나 재현에 필요한 부분을 선별하여 관리한다.

---

## 15.3 Repository에 포함하지 않을 정보

```text
GitHub Token
Tailscale Auth Key
Tailscale Invite / Share Link
SSH Private Key
Ubuntu Password
Session / Cookie
.env
개인 인증정보
불필요한 전체 Raw Log
```

환경별 값이 필요한 경우 Placeholder 또는 예제 설정으로 기록한다.

---

## 15.4 권장 Repository 구조

```text
lab/
├─ environment/
├─ access/
├─ dvwa/
├─ nginx/
├─ suricata/
├─ auditd/
├─ logging/
├─ scenarios/
├─ integration/
└─ operations/

tests/
└─ fixtures/
   ├─ nginx/
   ├─ suricata/
   └─ auditd/
```

Git 사용 명령, Branch 생성 방법, Pull Request 절차, Commit 규칙의 세부 내용은 별도 `git-workflow.md` 문서에서 정의한다.

---

# 16. 단계별 진행 흐름

```text
[1. Ubuntu Server VM]
        │
        ├─ 기본 Server
        ├─ Network
        └─ Snapshot
        │
        ▼
[2. Remote Access]
        │
        ├─ Tailscale
        ├─ Team Access
        ├─ User Account
        └─ SSH
        │
        ▼
[3. DVWA]
        │
        ├─ Docker
        ├─ DVWA
        └─ Controlled Target
        │
        ▼
[4. Nginx]
        │
        ├─ Reverse Proxy
        └─ Web Telemetry
        │
        ▼
[5. Suricata]
        │
        ├─ Network Interface
        ├─ HOME_NET
        └─ EVE JSON
        │
        ▼
[6. auditd]
        │
        ├─ Host Activity
        └─ Host Evidence
        │
        ▼
[7. Logging Standard]
        │
        ├─ Timestamp
        ├─ Storage
        └─ Rotation
        │
        ▼
[8. Normal Baseline]
        │
        └─ Benign / Noise Data
        │
        ▼
[9. Scenario B]
        │
        ├─ Network Recon
        ├─ Web Attack Attempt
        ├─ Host Activity
        └─ Outbound Event
        │
        ▼
[10. Ground Truth + Sample Data]
        │
        ▼
[11. Backend / Detection Handoff]
        │
        ▼
[12. Integration Test]
        │
        ▼
Incident Reconstruction
        │
        ▼
Timeline / Attack Path
```

---

# 17. 역할 간 협업 흐름

Lab 담당자는 모든 Lab 작업을 완성한 뒤 다른 담당자에게 한 번에 전달하는 방식으로 진행하지 않는다.

각 Telemetry가 준비되는 시점부터 필요한 데이터를 순차적으로 공유하여 병렬 개발이 가능하도록 한다.

```text
Nginx Log 확보
      │
      ├──────────────→ Backend
      │                 Nginx Parser
      │
      └──────────────→ Detection
                        Web Rule 검토


Suricata EVE 확보
      │
      ├──────────────→ Backend
      │                 Suricata Parser
      │
      └──────────────→ Detection
                        Network Detection


auditd Log 확보
      │
      ├──────────────→ Backend
      │                 Host Parser
      │
      └──────────────→ Detection
                        Host Detection


Scenario B + Ground Truth
      │
      ├──────────────→ Detection / Correlation
      │                 Incident 검증
      │
      └──────────────→ Frontend
                        Timeline / Path
```

---

# 18. Lab 담당자 최종 산출물

프로젝트 종료 시 Lab 영역에서 최소 다음 결과물이 확보되어 있어야 한다.

```text
01. Ubuntu Server 기반 실습환경
02. 팀원용 원격 접근 구조
03. 팀원별 사용자 계정 운영 기준
04. DVWA Web 실습 대상
05. Nginx Web Telemetry
06. Suricata Network Telemetry
07. auditd Host Telemetry
08. Log Source별 Field 및 Timestamp 설명
09. 정상 동작 Baseline
10. Scenario B 재현 절차
11. Ground Truth
12. 민감정보가 제거된 Sample Log
13. Backend / Detection Data Handoff 자료
14. Lab 설정 및 운영 문서
15. 통합 테스트 결과
```

최종적으로 Lab 환경은 다음 질문에 답할 수 있어야 한다.

```text
어떤 행위가 발생했는가?
       ↓
어느 Log Source에서 관찰되었는가?
       ↓
어떤 Field가 그 행위를 설명하는가?
       ↓
다른 Event와 어떤 근거로 연결할 수 있는가?
       ↓
최종 Incident에서 원본 Evidence까지 추적할 수 있는가?
```

---

# 19. 권장 문서 및 결과물 구조

```text
lab/
│
├─ environment/
│  └─ README.md
│
├─ access/
│  └─ README.md
│
├─ dvwa/
│  ├─ README.md
│  └─ config/
│
├─ nginx/
│  ├─ README.md
│  └─ config/
│
├─ suricata/
│  ├─ README.md
│  ├─ config/
│  └─ rules/
│
├─ auditd/
│  ├─ README.md
│  └─ rules/
│
├─ logging/
│  └─ README.md
│
├─ scenarios/
│  ├─ benign-baseline.md
│  └─ scenario-b.md
│
├─ integration/
│  └─ README.md
│
└─ operations/
   └─ README.md

tests/
└─ fixtures/
   ├─ nginx/
   ├─ suricata/
   └─ auditd/
```

실제 프로젝트 진행 과정에서 필요성이 없는 디렉터리는 억지로 생성하지 않는다.

해당 단계에서 문서나 설정 파일이 실제로 발생할 때 추가한다.

---

# 20. 참고 자료

구체적인 설치 및 설정 방법은 각 도구의 공식 문서를 우선 참고한다.

- [Tailscale — Install Tailscale on Linux](https://tailscale.com/docs/install/linux)
- [DVWA — Official Repository](https://github.com/digininja/DVWA)
- [NGINX — Reverse Proxy](https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/)
- [Suricata — Official Documentation](https://docs.suricata.io/)
- [Linux Audit — auditd Manual](https://man7.org/linux/man-pages/man8/auditd.8.html)

배포판 버전, 도구 버전, 가상화 환경에 따라 세부 설치 방법과 기본 설정은 달라질 수 있다.

따라서 실제 적용 시에는 본 지침서의 목표와 완료 기준을 기준으로 삼고, 구체적인 구현 방법은 해당 시점의 공식 문서와 팀 환경을 확인하여 결정한다.
