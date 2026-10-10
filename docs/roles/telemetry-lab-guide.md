# Telemetry / Lab 담당자 진행 지침서

## 1. 문서 목적

본 문서는 「침해사고 로그 분석 및 공격 추적 플랫폼」 프로젝트에서 Telemetry / Lab 담당자가 구축·운영해야 할 실습 환경과 단계별 진행 절차를 정리한 지침서이다.

Lab 담당자의 역할은 단순히 DVWA 서버를 설치하는 데 그치지 않는다. 공격 및 정상 행위를 반복해서 재현할 수 있는 환경을 구성하고, Nginx·Suricata·auditd 등에서 분석 가능한 로그를 확보하여 Backend / Data, Detection / Correlation 담당자에게 전달하는 것이 핵심이다.

현재는 Lab 담당자 PC에서 Ubuntu Server VM을 운영하고 있으며, DVWA 설치 및 원격 접속 확인까지 완료된 상태를 기준으로 한다.

---

## 2. Lab 담당자의 역할

Lab 담당자는 프로젝트 전체 Pipeline에서 실제 데이터가 발생하는 환경을 담당한다.

```text
[Kali / Test Client]
        │
        │ 공격·정상 요청
        ▼
[Ubuntu Server VM]
        │
        ├─ Tailscale
        ├─ Nginx
        ├─ DVWA
        ├─ Suricata
        └─ auditd
        │
        ▼
[Raw Logs]
        │
        ├─ Nginx Access Log
        ├─ Suricata EVE JSON
        └─ auditd Log
        │
        ▼
[Backend / Data]
        │
        ▼
[Detection / Correlation]
        │
        ▼
[Incident Reconstruction]
        │
        ▼
[Frontend / Visualization]
```

따라서 Lab 담당자의 최종 산출물은 단순한 서버가 아니라 다음 세 가지로 정의한다.

```text
1. 반복 재현 가능한 실습 환경
2. 신뢰할 수 있는 Raw Log
3. 로그와 실험 과정에 대한 문서
```

---

## 3. 목표 환경 구조

권장 구조는 Ubuntu Server VM 자체가 Tailscale에 연결되고, 팀원들이 해당 VM에 직접 접근하는 형태이다.

```text
                         Team Members
                ┌───────────┼───────────┐
                │           │           │
              Kali       Team PC     Team PC
                │           │           │
                └───────────┼───────────┘
                            │
                        Tailscale
                            │
                            ▼
                 ┌───────────────────┐
                 │ Ubuntu Server VM  │
                 │                   │
                 │ Tailscale         │
                 │ SSH               │
                 │ Nginx             │
                 │ DVWA              │
                 │ Suricata          │
                 │ auditd            │
                 └─────────┬─────────┘
                           │
                           ▼
                        Raw Logs
```

Lab 담당자 PC에만 Tailscale이 설치되고 VM은 별도의 내부 네트워크에 존재하는 구조는 가능한 한 피한다. 이 경우 Host PC가 중계 역할을 해야 하므로 포트 포워딩이나 라우팅 설정이 추가될 수 있다.

우선 Ubuntu VM에서 다음 명령으로 Tailscale이 직접 설치되어 있는지 확인한다.

```bash
tailscale ip -4
```

`100.x.x.x` 형태의 주소가 출력되면 Ubuntu VM 자체가 Tailscale에 연결된 상태이다.

---

## 4. Phase 1 — 원격 접근 환경 정리

### 4.1 목표

모든 팀원이 동일한 실습 서버에 접근할 수 있어야 하며, 각 사용자의 작업을 구분할 수 있어야 한다.

```text
Tailscale
   │
   ▼
Ubuntu Server VM
   │
   ├─ 사용자 A
   ├─ 사용자 B
   ├─ 사용자 C
   └─ 사용자 D
```

### 4.2 팀원별 Tailscale 접근

하나의 Tailscale 계정을 팀 전체가 공유하지 않는다.

팀원별로 각자의 장치를 Tailscale 네트워크에 연결한다. 현재 사용 중인 초대 방식이 Tailnet 사용자 초대인지, 특정 Ubuntu VM을 공유하는 Device Share 방식인지 확인한 뒤 문서에 기록한다.

실습환경 접근만 필요하다면 Ubuntu VM만 공유하는 방식이 더 단순하다.

### 4.3 Ubuntu 사용자 계정 분리

현재 Lab 담당자의 Ubuntu 계정을 팀원 전체가 공동으로 사용하고 있다면 분리한다.

예시:

```text
/home/member-a
/home/member-b
/home/member-c
/home/member-d
```

계정 생성 예시:

```bash
sudo adduser member-a
sudo adduser member-b
sudo adduser member-c
sudo adduser member-d
```

역할명만 사용하는 것보다 실제 사용자를 구분할 수 있는 이름을 사용하는 것을 권장한다.

접속 예시:

```bash
ssh member-a@100.x.x.x
ssh member-b@100.x.x.x
ssh member-c@100.x.x.x
ssh member-d@100.x.x.x
```

모든 사용자는 동일한 Ubuntu Server IP로 접속하되 각자의 Linux 계정을 사용한다.

### 4.4 권한 관리

모든 계정에 관리자 권한을 부여하지 않는다.

초기 권장 기준:

```text
Lab 담당자
└─ sudo 사용 가능

Backend / Data
Detection / Correlation
Frontend / Visualization
└─ 일반 사용자
```

Nginx, Suricata, auditd, Docker, systemd 등 서버 전체 설정을 변경해야 하는 작업은 Lab 담당자가 관리한다.

필요한 경우에만 특정 사용자에게 제한적으로 권한을 추가한다.

### 완료 기준

```text
[ ] Ubuntu VM 자체에 Tailscale 연결 확인
[ ] 팀원별 Tailscale 접근 확인
[ ] Ubuntu 사용자 계정 4개 분리
[ ] 각 사용자 SSH 접속 확인
[ ] 관리자 권한 범위 정리
```

---

## 5. Phase 2 — Git 작업 환경 분리

Ubuntu Server에서 네 명이 하나의 Repository 작업 디렉터리를 공유하지 않는다.

잘못된 예:

```text
/home/project/
└─ 2026-fall-semester-capstone/
      ↑
   전원 공동 사용
```

권장 구조:

```text
/home/member-a/
└─ 2026-fall-semester-capstone/

/home/member-b/
└─ 2026-fall-semester-capstone/

/home/member-c/
└─ 2026-fall-semester-capstone/

/home/member-d/
└─ 2026-fall-semester-capstone/
```

각 사용자는 자신의 홈 디렉터리에 Repository를 별도로 Clone한다.

GitHub가 프로젝트의 중앙 저장소 역할을 하며, 실제 개발은 작업별 Branch에서 진행한다.

```text
main
 │
 ├─ chore/dvwa-lab-setup
 ├─ chore/nginx-dvwa-proxy
 ├─ chore/suricata-config
 ├─ chore/auditd-rules
 └─ test/scenario-b-log-generation
```

기본 흐름:

```text
main 최신화
   ↓
작업 Branch 생성
   ↓
작업
   ↓
Commit
   ↓
Push
   ↓
Pull Request
   ↓
Review
   ↓
main Merge
```

현재 `chore/dvwa-lab-setup` Branch는 DVWA 설치 및 기본 접속 확인 내용까지 문서화한 뒤 종료하는 것을 권장한다.

---

## 6. Phase 3 — DVWA 환경 정리

### 6.1 목적

DVWA는 실제 웹 취약점 공격 요청을 발생시키기 위한 실습 대상이다.

```text
Kali
  │
  │ Web Attack Attempt
  ▼
DVWA
```

DVWA 자체가 프로젝트의 최종 결과물이 아니라, 공격 및 로그 생성을 위한 실험 대상이라는 점을 명확히 한다.

### 6.2 확인 항목

Lab 담당자는 다음 내용을 확인하고 문서화한다.

```text
- DVWA 설치 방식
- Docker 사용 여부
- Container 이름
- 서비스 포트
- DB 구성
- 실행 명령
- 종료 명령
- 재시작 방법
- 서버 재부팅 후 동작 여부
- 접속 URL
```

### 6.3 외부 노출 제한

DVWA는 의도적으로 취약한 웹 애플리케이션이므로 공인 인터넷에 직접 노출하지 않는다.

```text
Public Internet
      │
      X
     DVWA

Tailscale / Controlled Lab Network
      │
      O
     DVWA
```

### 완료 기준

```text
[ ] DVWA 정상 실행
[ ] 팀원 원격 접속 확인
[ ] 시작/종료/재시작 방법 확인
[ ] 공인 인터넷 비노출 확인
[ ] 구성 내용을 GitHub 문서에 기록
```

---

## 7. Phase 4 — Nginx Reverse Proxy 구성

### 7.1 목적

모든 웹 요청이 Nginx를 통과하도록 구성하여 Web Telemetry를 확보한다.

권장 구조:

```text
Kali
 │
 │ HTTP Request
 ▼
Nginx
 │
 │ Reverse Proxy
 ▼
DVWA
```

Ubuntu 내부 예시:

```text
Tailscale
    │
    ▼
Nginx :80
    │
    ▼
DVWA :internal-port
```

### 7.2 확인할 로그

Nginx Access Log에서 최소한 다음 정보를 확인한다.

```text
- Timestamp
- Source IP
- HTTP Method
- Request URI
- Status Code
- User-Agent
```

### 7.3 정상 요청부터 확인

공격 요청을 보내기 전에 정상 요청이 기록되는지 먼저 확인한다.

예:

```text
DVWA 메인 페이지 접속
로그인 페이지 접속
일반 입력
페이지 이동
```

확인 흐름:

```text
정상 요청
   ↓
Nginx
   ↓
DVWA
   ↓
Nginx Access Log 생성 확인
```

### 완료 기준

```text
[ ] DVWA 요청이 Nginx를 경유함
[ ] Access Log 생성 확인
[ ] Source IP 및 URI 확인 가능
[ ] 로그 위치 문서화
```

---

## 8. Phase 5 — Suricata 구성

### 8.1 목적

Kali와 Ubuntu 사이의 Network Activity를 관측하고 Suricata EVE JSON을 생성한다.

```text
Kali
 │
 │ Scan / HTTP Traffic
 ▼
Ubuntu
 │
 ▼
Suricata
 │
 ▼
EVE JSON
```

### 8.2 Network Interface 확인

Suricata 설치 후 바로 Rule 작성부터 시작하지 않는다.

먼저 실제 Tailscale 트래픽이 어떤 Interface에서 관측되는지 확인한다.

```bash
ip addr
```

Tailscale을 사용하는 경우 `tailscale0` 등의 Interface를 확인한다.

필요하면 다음과 같이 실제 트래픽이 보이는지 확인한다.

```bash
sudo tcpdump -i tailscale0
```

Kali에서 요청을 보낸 상태에서 패킷이 보이는 Interface를 기준으로 Suricata 감시 구성을 결정한다.

### 8.3 EVE JSON 확인

Suricata가 실제 Network Event를 기록하는지 확인한다.

필요한 대표 정보:

```text
- Timestamp
- Source IP
- Destination IP
- Source Port
- Destination Port
- Protocol
- Alert / Event Type
- Flow 정보
```

### 완료 기준

```text
[ ] Tailscale 트래픽이 관측되는 Interface 확인
[ ] Suricata 감시 Interface 설정
[ ] 실제 요청/스캔에 대한 Event 생성
[ ] EVE JSON 출력 확인
[ ] 주요 Field 정리
```

---

## 9. Phase 6 — auditd 구성

### 9.1 목적

Web 또는 Network Event 이후 발생한 Host Activity를 기록한다.

```text
Web / Network Event
        │
        ▼
Ubuntu Host Activity
        │
        ▼
auditd
        │
        ▼
Host Telemetry
```

### 9.2 Audit Rule 최소화

auditd로 모든 행위를 무작정 기록하지 않는다.

Scenario B에서 필요한 Host Activity를 기준으로 필요한 Rule만 구성한다.

예:

```text
- Process 실행
- Executable
- User / UID
- Command
- 특정 파일 접근
- 특정 시스템 행위
```

### 9.3 Detection 담당자와 공동 검토

auditd Rule은 Detection / Correlation 담당자와 협의하여 정한다.

예:

```text
Detection 담당
"Suspicious Host Activity 탐지에 process와 uid가 필요함"
          │
          ▼
Lab 담당
"해당 Field가 남도록 auditd Rule 구성"
```

### 9.4 Docker 환경 확인

DVWA가 Docker Container 안에서 실행된다면 Container 내부 행위가 Host의 auditd 로그에 어떤 형태로 기록되는지 실제 테스트가 필요하다.

```text
DVWA 내부 행위
      ↓
Ubuntu auditd
      ↓
필요한 Field가 기록되는가?
```

필요한 정보가 충분하지 않으면 Audit Rule 또는 실습 구조를 조정한다.

### 완료 기준

```text
[ ] Scenario B에 필요한 Host Activity 정의
[ ] 필요한 Audit Rule 적용
[ ] Host Event 생성 확인
[ ] Docker 환경에서 로그 형태 확인
[ ] 불필요한 로그 과다 발생 여부 확인
```

---

## 10. Phase 7 — 시간 동기화

Event Correlation은 여러 로그의 Timestamp를 기준으로 수행되므로 시간 기준을 반드시 통일한다.

예:

```text
14:01 Network Recon
14:04 Web Attack
14:06 Host Activity
14:08 Outbound Network Event
```

Ubuntu에서 확인:

```bash
timedatectl
```

팀 전체에서 다음 중 하나로 기준을 통일한다.

```text
UTC
또는
Asia/Seoul
```

Backend / Data 담당자와 협의하여 Event Schema의 Timestamp 기준도 동일하게 맞춘다.

### 완료 기준

```text
[ ] Ubuntu 시간 확인
[ ] Kali 시간 확인
[ ] 로그 Timestamp 기준 확정
[ ] Backend 담당자와 기준 공유
```

---

## 11. Phase 8 — Scenario B 구성

대표 검증 시나리오는 다음 흐름을 기준으로 한다.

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

Lab 담당자는 각 단계를 실제로 재현할 수 있는 환경을 준비한다.

```text
Phase 1
Kali
→ Network Recon

Phase 2
Kali
→ DVWA Web Attack Attempt

Phase 3
Ubuntu / DVWA
→ Suspicious Host Activity

Phase 4
Ubuntu
→ Outbound Network Activity
```

각 단계는 하나의 프로그램에 하드코딩하는 것이 아니라, 실제 행위를 발생시키고 로그를 수집하는 방식으로 구성한다.

---

## 12. Phase 9 — Ground Truth 작성

Scenario를 실행할 때는 로그만 저장하지 않고 실제 수행 내역을 함께 기록한다.

예:

```text
Scenario B Test #001

13:10:12
Network Recon 시작

13:11:30
DVWA Web Attack Attempt 발생

13:12:45
Host Activity 발생

13:14:03
Outbound Network Event 발생
```

추가 정보:

```text
Source IP
Target IP
Target Host
사용한 서비스
실행한 테스트 단계
예상되는 Event Type
```

Ground Truth는 Detection Rule과 Correlation Logic이 제대로 동작하는지 확인하기 위한 정답 데이터로 사용한다.

---

## 13. Phase 10 — Raw Log 확보

Scenario B 실행 후 최소 다음 로그를 확보한다.

```text
Nginx
└─ Access Log

Suricata
└─ EVE JSON

auditd
└─ audit.log
```

필요한 경우 Linux Authentication/System Log를 보조 데이터로 사용한다.

각 로그에 대해 다음 내용을 정리한다.

```text
- 로그 파일 위치
- 생성 조건
- 로그 형식
- 주요 Field
- 대표 Sample Event
- 어떤 행위 때문에 생성된 로그인지
```

실제 운영 로그 전체를 Git Repository에 저장하지 않는다.

Repository에는 Parser 및 테스트에 필요한 최소한의 샘플만 저장한다.

권장 구조:

```text
tests/
└─ fixtures/
   ├─ nginx/
   ├─ auditd/
   └─ suricata/
```

---

## 14. Backend / Data 담당자와의 협업

Lab 담당자는 Backend 담당자에게 실제 로그와 Field 정보를 제공한다.

```text
Telemetry / Lab
      │
      ├─ Raw Logs
      ├─ Field 정보
      ├─ 발생 조건
      └─ Ground Truth
      │
      ▼
Backend / Data
      │
      ├─ Parser
      ├─ Normalization
      ├─ Common Event Schema
      └─ PostgreSQL
```

전달 대상:

```text
- Nginx 샘플 로그
- Suricata EVE JSON 샘플
- auditd 샘플 로그
- Timestamp
- IP / Port
- Host
- User
- Process
- Request URI
- Event 발생 조건
```

Backend 담당자는 실제 로그를 기준으로 Parser와 Event Schema를 설계한다.

필드 위치 또는 의미가 불명확할 경우 Lab 담당자가 원본 로그를 확인하여 보완한다.

---

## 15. Detection / Correlation 담당자와의 협업

Detection / Correlation 담당자와는 Scenario 및 로그 품질을 공동 검증한다.

```text
Lab
 │
 ├─ 실제 행위
 ├─ Raw Log
 └─ Ground Truth
 │
 ▼
Detection / Correlation
 │
 ├─ Detection Rule
 ├─ Correlation Rule
 └─ Incident Reconstruction
```

공동으로 확인할 사항:

```text
- 해당 로그만으로 Web Attack Attempt를 판단할 수 있는가
- Host Activity를 설명할 수 있는 Evidence가 존재하는가
- Network와 Web Event를 연결할 공통 정보가 존재하는가
- 동일 IP만으로 Incident가 잘못 연결되지는 않는가
- Time Window 내에서 Event 순서를 검증할 수 있는가
```

Detection 담당자가 요구하는 Field가 현재 로그에 없다면 Lab 환경 또는 Rule 구성을 조정한다.

---

## 16. Frontend / Visualization 담당자와의 협업

Frontend와 Lab의 직접 연동은 상대적으로 적지만 실제 Scenario 흐름과 Evidence 구조를 공유해야 한다.

Lab 담당자가 제공할 정보:

```text
- Scenario 이름
- 공격 단계 순서
- Attacker / Target 관계
- Host 이름
- Timeline 예시
- 실제 Evidence 예시
```

이를 바탕으로 Frontend 담당자는 실제 데이터 구조와 유사한 Mock Data를 구성하고, 이후 Backend API와 연결한다.

---

## 17. 정상·잡음 데이터 생성

공격 데이터만 생성해서는 안 된다.

False Positive와 잘못된 Correlation을 검증하기 위해 정상 및 잡음 데이터도 함께 생성한다.

예:

```text
- 정상 DVWA 페이지 접속
- 정상 로그인
- 일반 HTTP 요청
- 공격과 무관한 별도 요청
- 일반 네트워크 연결
```

목표는 다음과 같다.

```text
공격 Event
→ 탐지되어야 함

정상 Event
→ 탐지되지 않아야 함

서로 무관한 Event
→ 같은 Incident로 연결되지 않아야 함
```

---

## 18. Lab 관련 Repository 구조

권장 구조:

```text
lab/
│
├─ dvwa/
│   ├─ README.md
│   └─ config/
│
├─ nginx/
│   ├─ README.md
│   └─ config/
│
├─ auditd/
│   ├─ README.md
│   └─ rules/
│
├─ suricata/
│   ├─ README.md
│   └─ config/
│
└─ scenarios/
    ├─ scenario-b.md
    └─ benign-noise.md
```

샘플 로그:

```text
tests/
└─ fixtures/
   ├─ nginx/
   ├─ auditd/
   └─ suricata/
```

---

## 19. Git Branch 운영 예시

Lab 담당자의 작업은 하나의 Branch에서 계속 진행하지 않는다.

권장 예시:

```text
chore/dvwa-lab-setup
        ↓
      Merge

chore/nginx-dvwa-proxy
        ↓
      Merge

chore/suricata-config
        ↓
      Merge

chore/auditd-rules
        ↓
      Merge

test/scenario-b-log-generation
        ↓
      Merge
```

각 작업은 Commit과 Pull Request를 통해 main에 반영한다.

이 방식은 작업 범위를 명확하게 하고, GitHub에서 개인별 기여 내용을 확인하기 쉽게 한다.

---

## 20. Repository에 포함하지 말아야 할 정보

다음 정보는 Git Repository에 저장하지 않는다.

```text
- GitHub Personal Access Token
- Tailscale 인증키
- Tailscale 초대 또는 Share 링크
- SSH Private Key
- Ubuntu 사용자 비밀번호
- 개인 인증 정보
- .env
- 서비스 비밀번호
- 불필요한 전체 Raw Log
```

필요한 설정 값은 예제 파일 또는 문서의 Placeholder 형태로 기록한다.

예:

```text
TAILSCALE_IP=<Ubuntu Tailscale IP>
SERVER_USER=<Ubuntu username>
```

---

## 21. 단계별 완료 기준

### Phase 1 — Remote Access

```text
[ ] Ubuntu VM 자체의 Tailscale 연결 확인
[ ] 팀원별 Tailscale 접근 확인
[ ] 팀원별 Ubuntu 계정 생성
[ ] 각 계정 SSH 접속 확인
```

### Phase 2 — DVWA

```text
[ ] DVWA 정상 실행
[ ] 원격 접근 확인
[ ] 실행/종료/재시작 방법 기록
[ ] 공인 인터넷 비노출 확인
```

### Phase 3 — Nginx

```text
[ ] DVWA 요청이 Nginx를 통과
[ ] Access Log 생성
[ ] Source IP / URI 확인
```

### Phase 4 — Suricata

```text
[ ] 감시 Interface 확인
[ ] Network Traffic 관측
[ ] EVE JSON 생성
```

### Phase 5 — auditd

```text
[ ] 필요한 Audit Rule 적용
[ ] Host Activity 기록 확인
[ ] 필요한 Field 확보
```

### Phase 6 — Scenario B

```text
[ ] Network Recon
[ ] Web Attack Attempt
[ ] Suspicious Host Activity
[ ] Outbound Network Event
[ ] 전체 흐름 재현 가능
```

### Phase 7 — Data Handoff

```text
[ ] Raw Log Sample 확보
[ ] Ground Truth 작성
[ ] Field 설명 작성
[ ] Backend / Detection 담당자 전달
```

### Phase 8 — Integration

```text
Scenario B
    ↓
Raw Log
    ↓
Parser
    ↓
Normalization
    ↓
Detection
    ↓
Correlation
    ↓
Incident Reconstruction
    ↓
Timeline / Attack Path
```

전체 Pipeline을 통해 하나의 Scenario가 Incident로 재구성되는지 확인한다.

---

## 22. 전체 진행 순서

```text
[1. Ubuntu VM 확인]
        │
        ├─ VM 상태
        ├─ Network
        └─ Time
        │
        ▼
[2. Remote Access]
        │
        ├─ Tailscale
        ├─ 팀원별 접근
        ├─ Ubuntu 계정 분리
        └─ SSH
        │
        ▼
[3. DVWA]
        │
        ├─ 실행 환경 정리
        ├─ 원격 접속
        └─ 보안 범위 확인
        │
        ▼
[4. Nginx]
        │
        ├─ Reverse Proxy
        └─ Access Log
        │
        ▼
[5. Suricata]
        │
        ├─ Interface 확인
        ├─ Network Traffic
        └─ EVE JSON
        │
        ▼
[6. auditd]
        │
        ├─ Audit Rule
        └─ Host Activity
        │
        ▼
[7. Scenario B]
        │
        ├─ Network Recon
        ├─ Web Attack Attempt
        ├─ Suspicious Host Activity
        └─ Outbound Network Event
        │
        ▼
[8. Ground Truth]
        │
        ├─ Timestamp
        ├─ Source / Target
        └─ Expected Event
        │
        ▼
[9. Raw Data]
        │
        ├─ Nginx
        ├─ Suricata
        └─ auditd
        │
        ▼
[10. Backend / Data 전달]
        │
        ├─ Parser
        └─ Event Schema
        │
        ▼
[11. Detection / Correlation 전달]
        │
        ├─ Detection Rule
        └─ Correlation 검증
        │
        ▼
[12. 전체 통합 테스트]
        │
        ▼
Incident Reconstruction
        │
        ▼
Timeline / Attack Path
```

---

## 23. Lab 담당자 최종 산출물

Lab 담당 업무의 완료 기준은 DVWA 설치 여부가 아니다.

최종적으로 다음 항목이 확보되어야 한다.

```text
1. 팀원이 공동으로 사용할 수 있는 Ubuntu 실습 서버
2. 팀원별 분리된 원격 접근 환경
3. DVWA 기반 Web Attack 실습 환경
4. Nginx Web Telemetry
5. Suricata Network Telemetry
6. auditd Host Telemetry
7. Scenario B 재현 절차
8. Ground Truth
9. Parser 및 Detection 개발용 Sample Log
10. 환경 구성 및 운영 문서
```

이 환경은 이후 Backend / Data, Detection / Correlation, Frontend / Visualization 개발의 기준 실험환경으로 사용한다.
