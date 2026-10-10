# AWS Lab Server Validation

## 1. 문서 목적

본 문서는 캡스톤 프로젝트의 공용 실습 서버를 VMware 기반 환경에서 AWS EC2 기반 환경으로 전환한 뒤, 팀원 초대 전에 서버 상태와 보안 구성을 점검한 결과를 기록한 문서이다.

프로젝트의 실습 환경은 다음 목적을 가진다.

- DVWA를 이용한 통제된 웹 공격 시나리오 생성
- Nginx Access Log 수집
- Suricata EVE JSON 기반 네트워크 이벤트 수집
- auditd 기반 호스트 감사 이벤트 수집
- 이후 Parser → Normalization → Detection → Correlation → Incident Reconstruction 과정의 입력 데이터 생성

현재 서버는 인터넷에 DVWA를 직접 공개하지 않고, Tailscale을 통해 팀원들이 접근하도록 구성하였다.

---

## 2. 현재 Lab 구조

```text
Team Member / Kali
        │
        │ Tailscale
        ▼
AWS EC2: capstone-lab
        │
        ├─ SSH :22
        │
        ├─ Nginx :80
        │      │
        │      ▼
        │  127.0.0.1:8000
        │      │
        │      ▼
        │     DVWA
        │      │
        │      ▼
        │   MariaDB
        │
        ├─ Suricata
        │    └─ tailscale0 monitoring
        │
        └─ auditd
```

DVWA 컨테이너는 호스트의 `127.0.0.1:8000`에만 바인딩되어 있으며, 외부 사용자는 Nginx를 통해서만 접근한다.

---

# 3. 1단계 점검 - 서버 기본 상태

## 3.1 Host

확인 명령:

```bash
hostname
uptime
```

확인 결과:

```text
hostname: capstone-lab
uptime: 2 days 이상
load average: 0.00, 0.00, 0.00
```

판정:

- Hostname 정상
- 장시간 정상 동작 확인
- CPU 부하 문제 없음

## 3.2 Disk

확인 명령:

```bash
df -h /
```

확인 결과:

```text
Filesystem: /dev/root
Size: 28G
Used: 6.8G
Available: 22G
Use: 25%
```

판정:

- 현재 프로젝트 진행에 충분한 여유 공간 존재
- 추후 로그 데이터가 증가할 경우 사용량 재점검 필요

## 3.3 Memory / Swap

확인 명령:

```bash
free -h
swapon --show
```

확인 결과:

```text
RAM total: 1.9 GiB
RAM available: 약 927 MiB

Swap: 2.0 GiB
Swap used: 약 68 MiB
```

Swap 구성:

```text
/swapfile  2G
```

판정:

- 현재 Docker, Nginx, Suricata, auditd, Tailscale 운용 가능
- 서버 메모리가 2 GiB 수준이므로 PostgreSQL, Backend, Frontend까지 동시에 구동한 이후 다시 자원 점검 필요
- 2 GiB Swap 정상 활성화

## 3.4 Time Synchronization

확인 명령:

```bash
timedatectl
```

확인 결과:

```text
Time zone: Etc/UTC
System clock synchronized: yes
NTP service: active
RTC in local TZ: no
```

판정:

- 시간 동기화 정상
- 서버와 보안 로그는 UTC 기준 유지
- Event Correlation 시 UTC를 공통 기준으로 사용하고 필요 시 Frontend에서 KST로 변환

## 3.5 Core Services

확인 대상:

```text
docker
nginx
auditd
suricata
tailscaled
```

확인 결과:

```text
active
active
active
active
active
```

부팅 자동 시작 상태:

```text
enabled
enabled
enabled
enabled
enabled
```

판정:

- 핵심 서비스 모두 실행 중
- 서버 재부팅 후 자동 시작 구성 정상

---

# 4. 2단계 점검 - Docker / DVWA / Nginx / Network

## 4.1 Docker Containers

확인 명령:

```bash
cd /opt/capstone-lab/dvwa
sudo docker compose ps
```

확인 결과:

```text
dvwa-db-1
Image: mariadb:10
Status: Up
Port: 3306/tcp

dvwa-dvwa-1
Image: ghcr.io/digininja/dvwa:latest
Status: Up
Port: 127.0.0.1:8000->80/tcp
```

판정:

- DVWA 정상 실행
- MariaDB 정상 실행
- MariaDB 3306 포트는 호스트 외부에 Publish되지 않음
- DVWA는 `127.0.0.1:8000`으로만 노출되어 외부 직접 접근 차단

## 4.2 Nginx Configuration

확인 명령:

```bash
sudo nginx -t
```

확인 결과:

```text
syntax is ok
test is successful
```

판정:

- Nginx 설정 문법 정상
- Reverse Proxy 설정 적용 가능 상태

## 4.3 Listening Ports

주요 확인 결과:

```text
0.0.0.0:22
[::]:22
→ SSH

0.0.0.0:80
[::]:80
→ Nginx

127.0.0.1:8000
→ Docker DVWA

UDP 41641
→ Tailscale
```

판정:

- DVWA 8000 포트는 localhost에만 바인딩
- SSH와 Nginx는 호스트 인터페이스에서 Listen 중
- 실제 인터넷 접근 허용 여부는 AWS Security Group에서 별도 통제

## 4.4 DVWA Direct Access

확인 명령:

```bash
curl -I http://127.0.0.1:8000
```

확인 결과:

```text
HTTP/1.1 302 Found
Location: login.php
Server: Apache
```

판정:

- DVWA 컨테이너 내부 Web Server 정상
- 로그인 페이지 Redirect 정상

주의:

실제 점검 출력에 포함된 `PHPSESSID`는 Git 문서에서 제외하였다.

## 4.5 Nginx Reverse Proxy

확인 명령:

```bash
curl -I http://127.0.0.1
```

확인 결과:

```text
HTTP/1.1 302 Found
Server: nginx
Location: login.php
```

판정:

```text
Nginx :80
    ↓
127.0.0.1:8000
    ↓
DVWA
```

Reverse Proxy 흐름 정상 확인.

## 4.6 Tailscale

확인 결과:

```text
capstone-lab
→ Tailscale IPv4 정상 할당

Kali
→ 동일 Tailnet에서 정상 연결
```

기존 VMware 테스트 서버 장치는 AWS 전환 후 더 이상 사용하지 않으므로 Tailscale Admin Console에서 제거 대상으로 분류하였다.

---

# 5. 3단계 점검 - Security Logs

## 5.1 Nginx Access Log

로그 경로:

```text
/var/log/nginx/access.log
```

확인 결과 예시:

```text
100.89.x.x - - [05/Oct/2026:08:16:32 +0000]
"GET / HTTP/1.1" 302 0 "-" "curl/8.21.0"
Session:"-" X_Forwarded_For:"-" Req_Time:0.001
```

판정:

- Kali에서 발생한 Tailscale HTTP 요청 기록 정상
- Client IP, Request Method, URI, HTTP Status, User-Agent, Request Time 기록 정상

## 5.2 Suricata Capture Interface

설정 확인:

```yaml
af-packet:
  - interface: tailscale0
```

판정:

- 현재 Suricata는 Tailscale을 통해 들어오는 프로젝트 실습 트래픽을 `tailscale0`에서 모니터링

주의:

Scenario B의 Outbound Network Event까지 관찰해야 할 경우 AWS 기본 인터페이스인 `ens5` 추가 모니터링 여부를 추후 검토한다.

## 5.3 Suricata Logs

주요 로그:

```text
/var/log/suricata/eve.json
/var/log/suricata/suricata.log
```

확인 당시:

```text
eve.json: 약 4.6 MB
suricata.log: 약 15 KB
```

`eve.json`이 지속적으로 증가하고 있으며 주기적인 `stats` Event도 정상 기록 중이다.

## 5.4 Kali HTTP Request Correlation Test

Kali에서 AWS Lab Server로 HTTP Request를 발생시킨 뒤 Nginx와 Suricata를 비교하였다.

Nginx:

```text
Timestamp: 2026-10-05 08:16:32 UTC
Source IP: 100.89.x.x
Method: GET
URI: /
Status: 302
```

Suricata:

```json
{
  "timestamp": "2026-10-05T08:16:32.933489+0000",
  "in_iface": "tailscale0",
  "src_ip": "100.89.x.x",
  "dest_ip": "100.76.x.x",
  "dest_port": 80,
  "method": "GET",
  "url": "/",
  "status": 302
}
```

검증된 흐름:

```text
Kali
  │
  │ GET /
  ▼
Tailscale
  │
  ├─ Suricata
  │    └─ HTTP Event 생성
  │
  ▼
Nginx
  └─ Access Log 생성
  │
  ▼
DVWA
  └─ HTTP 302
```

판정:

- 동일 요청을 Nginx와 Suricata 양쪽에서 확인
- Timestamp, Source/Destination IP, Port, Method, URI, HTTP Status를 기준으로 향후 Event Correlation이 가능함을 확인

## 5.5 auditd

상태 확인:

```text
enabled 1
failure 1
rate_limit 0
backlog_limit 8192
lost 0
backlog 0
```

판정:

- audit subsystem 정상 활성화
- Event loss 없음
- backlog 없음

현재 Audit Rule:

```text
No rules
```

초기 검증 과정에서 사용한 `/tmp/capstone-audit-test` 테스트 Rule은 모두 제거하였다.

현재 `No rules` 상태는 의도된 설정이다.

프로젝트 전용 auditd Rule은 실제 Scenario B 실행 후 다음 항목을 관찰하면서 설계한다.

- DVWA Container 내부 Process Activity
- Host에서 관찰 가능한 Process / File Event
- Docker Container와 Host auditd의 관찰 범위
- Incident Reconstruction에 필요한 최소 Host Telemetry

로그 경로:

```text
/var/log/audit/audit.log
```

PAM / sudo 등의 기본 감사 이벤트가 정상적으로 기록되는 것을 확인하였다.

---

# 6. 4단계 점검 - Users / SSH / Permissions / AWS Security Group

## 6.1 Linux Accounts

현재 프로젝트 사용자:

```text
lkkkxn
kimmin
somin
nagyeong
```

그룹 구조:

```text
lkkkxn
├─ sudo
└─ capstone

kimmin
└─ capstone

somin
└─ capstone

nagyeong
└─ capstone
```

판정:

- 서버 관리자 역할을 수행하는 `lkkkxn`에만 sudo 권한 부여
- 팀원 3명은 `capstone` 그룹만 사용
- Least Privilege 원칙에 맞춰 팀원에게 sudo 권한을 기본 제공하지 않음

## 6.2 Password Status

확인 결과:

```text
lkkkxn   P
kimmin   L
somin    L
nagyeong L
```

의미:

```text
P
→ Linux Account Password 설정 상태

L
→ Password Locked
```

팀원 3명은 `--disabled-password` 방식으로 생성하였다.

팀원 로그인은 비밀번호가 아닌 SSH Public Key Authentication을 사용한다.

## 6.3 SSH Configuration

확인 결과:

```text
usepam yes
permitrootlogin prohibit-password
pubkeyauthentication yes
passwordauthentication no
kbdinteractiveauthentication no
```

판정:

- SSH Password Authentication 비활성화
- Keyboard Interactive Authentication 비활성화
- Public Key Authentication 활성화
- 팀원은 Tailscale + SSH Key 방식으로 접속

`PermitRootLogin`은 현재 `prohibit-password` 상태이다.

향후 모든 사용자 SSH Key 접속이 안정적으로 검증된 뒤 `PermitRootLogin no` 적용 여부를 검토한다.

## 6.4 Home Directory

확인 결과:

```text
/home/member-a
/home/member-b
/home/member-c
/home/member-d
```

각 Home Directory는 소유 사용자 중심으로 접근 권한이 제한되어 있다.

개발 코드는 각자의 Home Directory에서 Git Repository를 Clone하여 작업하는 방식을 기본으로 한다.

## 6.5 Lab Directory Permission

현재 구조:

```text
/opt/capstone-lab
│
├─ dvwa
│   └─ root:root
│      관리자용 Lab Infrastructure
│
└─ shared
    └─ root:capstone
       팀 공용 작업 공간
```

확인 결과:

```text
/opt/capstone-lab
drwxr-sr-x root capstone

/opt/capstone-lab/shared
drwxrwsr-x root capstone

/opt/capstone-lab/dvwa
drwxr-s--- root root
```

설계 목적:

- DVWA / Docker Compose 등의 Lab Infrastructure는 관리자 중심으로 보호
- 팀 공용 파일은 `/opt/capstone-lab/shared` 사용
- Source Code는 GitHub를 이용하여 각 사용자 Home Directory에서 관리
- `shared` 디렉터리는 setgid가 적용되어 새 파일/디렉터리가 `capstone` Group을 상속

---

# 7. AWS Security Group Validation

확인 당시 Inbound Rule:

```text
SSH 22/TCP
→ 관리자 현재 공인 IP /32

SSH 22/TCP
→ AWS EC2 Instance Connect용 Managed Prefix List
```

확인되지 않은 Public Inbound Port:

```text
80/TCP
8000/TCP
3306/TCP
```

즉 다음 서비스는 인터넷에 직접 공개되지 않는다.

```text
Nginx / DVWA HTTP
DVWA Docker Port
MariaDB
```

현재 접근 구조:

```text
Internet
   │
   ├─ HTTP :80
   │    └─ Blocked by Security Group
   │
   ├─ DVWA :8000
   │    └─ Blocked
   │
   └─ SSH :22
        ├─ 특정 관리자 공인 IP /32
        └─ EC2 Instance Connect

Team Member
   │
   ▼
Tailscale
   │
   ├─ SSH :22
   └─ Nginx :80
```

팀원들의 Tailscale + SSH Key 접속이 모두 검증된 이후 관리자 공인 IP에 대한 Public SSH Rule 제거를 검토한다.

---

# 8. Reboot Validation

서버 재부팅 이후 다음 서비스를 다시 확인하였다.

```text
docker      active
nginx       active
auditd      active
suricata    active
tailscaled  active
```

DVWA / MariaDB:

```text
Status: Up
```

Nginx → DVWA:

```text
HTTP Status: 302
```

Tailscale:

```text
Tailscale IPv4 정상 복구
```

auditd:

```text
enabled 1
lost 0
backlog 0
No rules
```

판정:

- EC2 재부팅 후 핵심 서비스 자동 복구 정상
- Tailscale을 이용한 SSH Key 접속 정상
- DVWA 및 MariaDB 자동 복구 정상
- Nginx Reverse Proxy 정상
- Security Logging Service 정상

---

# 9. 최종 점검 결과

현재 AWS Lab Server는 팀원 참여 전 기준으로 정상 동작하는 것을 확인하였다.

```text
[PASS] AWS EC2 기본 상태
[PASS] Disk / Memory / Swap
[PASS] UTC / NTP
[PASS] Docker
[PASS] DVWA
[PASS] MariaDB
[PASS] Nginx Reverse Proxy
[PASS] DVWA localhost-only Binding
[PASS] Nginx Access Log
[PASS] Suricata tailscale0 Capture
[PASS] Suricata EVE JSON
[PASS] Nginx ↔ Suricata 동일 HTTP Event 확인
[PASS] auditd
[PASS] audit Event Loss 0
[PASS] 테스트용 audit Rule 제거
[PASS] Linux Team Accounts
[PASS] capstone Group
[PASS] Team Member sudo 제한
[PASS] SSH Password Login 차단
[PASS] SSH Public Key Login
[PASS] Tailscale
[PASS] AWS Security Group
[PASS] Public HTTP / DVWA / DB 미노출
[PASS] Reboot Recovery
```

---

# 10. 팀원 Onboarding 이후 작업

팀원 Tailscale 초대 및 SSH Key 등록 후 다음 단계를 진행한다.

```text
Tailscale Join
      ↓
SSH Public Key Registration
      ↓
Team Member SSH Test
      ↓
Normal Traffic Generation
      ↓
Controlled Attack Scenario
      ↓
Raw Log Collection
      ↓
Parser
      ↓
Normalization
      ↓
Rule-based Detection
      ↓
Event Correlation
      ↓
Incident Reconstruction
      ↓
Attack Timeline / Path Visualization
```

팀원 접속이 모두 검증된 이후에는 다음 보안 설정을 다시 검토한다.

- AWS Security Group의 관리자 Public SSH `/32` Rule 제거
- Root SSH Login 완전 비활성화 여부
- Tailscale Access Control 정책
- auditd Scenario-specific Rule
- Suricata `ens5` 추가 Monitoring 여부
- Log Rotation 및 장기 보관 정책

---

# 11. Git Repository 기록 시 주의사항

본 문서에 포함되는 출력은 Git 저장소에 올릴 수 있도록 일부 정보를 축약 또는 마스킹한다.

Git에 포함하지 않아야 하는 정보:

```text
SSH Private Key
AWS PEM Private Key
Tailscale Auth Key
Password
Database Secret
PHP Session ID
Access Token
Secret Key
```

공개키는 비밀정보는 아니지만 저장소에 굳이 포함하지 않는다.

실제 로그를 Sample Data로 추가할 경우 Session ID, Token, Cookie 등 인증 관련 값은 반드시 제거하거나 마스킹한다.
