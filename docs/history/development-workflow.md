# Development Workflow

> Historical record — 작성 당시의 개발 계획·검토·검증 기록이다. 현재 사용 및 검증 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

침해사고 로그 분석 및 공격 추적 플랫폼  
Incident Log Analysis & Attack Trace Platform

> 현재 구축된 AWS Lab 환경을 기준으로 각 담당자가 앞으로 수행해야 할 작업, 선행 조건, 결과물, 협업 및 인계 순서를 정리한다.  
> 명령어와 도구 사용법 자체보다는 "무엇을 어떤 순서로 해야 하는지"와 "어떤 결과가 나와야 다음 작업으로 넘어갈 수 있는지"를 중심으로 작성한다.

---

# 1. 전체 개발 흐름

현재까지 AWS Lab, DVWA, Nginx, Suricata, auditd, Tailscale, 팀원 SSH 접속 환경은 준비되어 있다.

앞으로의 전체 흐름은 다음과 같다.

```text
정상 / 공격 행동 발생
        ↓
Nginx / Suricata / auditd 로그 생성
        ↓
Parser
        ↓
Common Event로 정규화
        ↓
Detection
        ↓
Correlation
        ↓
Incident Reconstruction
        ↓
Database / API
        ↓
Timeline / Attack Path / Evidence
```

각 담당자는 자신의 기능만 완성하는 것이 아니라 다음 담당자가 실제로 사용할 수 있는 결과물을 전달하는 것까지를 한 작업 단위로 본다.

---

# 2. 작업 의존 관계

현재 바로 병렬로 시작할 수 있는 작업은 다음과 같다.

```text
Telemetry / Lab
→ Baseline 및 Scenario Dataset 준비

Backend / Data
→ 실제 로그에서 공통으로 필요한 Field 후보 정리

Detection / Correlation
→ 필요한 Detection 종류와 Rule 입력 Field 후보 정리

Frontend / Visualization
→ 필요한 화면과 Data Field 정리
```

이후 실제 구현은 다음 관계를 따른다.

```text
Telemetry Sample
        ↓
Backend Parser / Normalizer
        ↓
Normalized Event
        ↓
Detection Rule
        ↓
Detection Result
        ↓
Correlation / Incident
        ↓
Backend API
        ↓
Frontend
```

---

# 3. Telemetry / Lab

# 3.1 작업 준비 확인

Dataset 생성을 시작하기 전에 다음 상태만 확인한다.

- DVWA 페이지에 접근할 수 있다.
- Nginx를 통해 DVWA가 정상 표시된다.
- Nginx Access Log가 기록된다.
- Suricata EVE JSON이 기록된다.
- auditd가 동작한다.
- 공격 역할 PC와 Lab Server가 Tailscale을 통해 통신할 수 있다.
- 실험 시간을 UTC 기준으로 기록할 수 있다.

이미 검증된 항목은 다시 처음부터 설정하지 않는다.

---

# 3.2 DVWA 사용 전 확인

## DVWA 기본 로그인

DVWA 기본 계정은 다음과 같다.

```text
Username: admin
Password: password
```

별도의 계정을 새로 만들 필요 없이 우선 이 계정을 사용한다.

로그인이 되면 Baseline과 공격 실험 모두 동일한 계정을 기준으로 진행하는 것이 좋다.

---

## 로그인이 되지 않는 경우

DVWA가 처음 구성된 상태이거나 Database가 초기화되지 않았다면 로그인 전에 Setup이 필요할 수 있다.

DVWA 화면에서 다음 항목을 확인한다.

```text
Setup DVWA
→ Create / Reset Database
```

이 작업은 DVWA 실습용 Database를 생성하거나 초기화한다.

주의:

- 프로젝트 전용 DVWA Lab에서만 수행한다.
- 기존 실험 데이터를 유지해야 하는 시점에는 무작정 Reset하지 않는다.
- Dataset 생성을 본격적으로 시작한 뒤 Reset했다면 Ground Truth에 해당 사실을 기록한다.

Database 초기화가 완료되면 다시:

```text
admin / password
```

로 로그인한다.

---

## DVWA Security Level

공격 Dataset을 처음 만들 때는 DVWA의 Security Level을 확인하고 기록한다.

초기 Scenario B에서는 재현이 쉬운 `Low` 수준을 사용하는 것을 권장한다.

중요한 것은 Low 자체가 아니라 실험 도중 Security Level을 임의로 바꾸지 않는 것이다.

예:

```text
Scenario B-001
Security Level: Low
```

처럼 Ground Truth 또는 Scenario 문서에 남긴다.

나중에 필요하면 Medium 등으로 변경한 별도 Dataset을 만들 수 있지만, 같은 Dataset 안에서 보안 수준을 섞지 않는다.

---

# 3.3 Dataset 구분

Telemetry 담당은 최소 세 종류의 데이터를 만든다.

```text
A. Normal
B. Benign / Noise
C. Attack / Scenario B
```

각 Dataset의 목적은 다르다.

### Normal

실제 정상 사용자가 웹사이트를 이용하는 행동이다.

### Benign / Noise

공격은 아니지만 탐지 Rule이 오해할 가능성이 있는 행동이다.

### Attack

실제 Scenario B 단계에 따라 의도적으로 발생시킨 공격성 행동이다.

Detection 담당은 이 세 종류를 비교하여 Rule을 만든다.

---

# 3.4 Dataset A - Normal Baseline

## 목적

정상적인 DVWA 사용에서 어떤 Web / Network Log가 발생하는지 확보한다.

Attack Dataset만 있으면 Detection 담당이 정상 요청까지 공격으로 판단할 수 있으므로 반드시 먼저 만든다.

---

## 실험 시작 전 기록

다음 정보를 먼저 기록한다.

```text
Dataset ID
실험 날짜
시작 시간 UTC
공격/사용 PC의 Tailscale IP
Lab Server의 Tailscale IP
DVWA Security Level
사용 계정
```

예:

```text
Dataset ID: BASE-001
Security Level: Low
User: admin
Label: normal
```

---

## 실제 수행할 행동

아래 행동을 순서대로 한 번 진행한다.

### 1. DVWA 첫 접속

브라우저로 DVWA에 접속한다.

아직 로그인하지 않고 Login Page가 정상 표시되는지 확인한다.

기록:

```text
Action: open_login_page
Label: normal
```

확인할 로그:

- Nginx에 GET 요청이 기록되는지
- Suricata에 같은 시점의 HTTP / Flow Event가 있는지

---

### 2. 정상 로그인

기본 계정:

```text
admin / password
```

을 사용하여 정상 로그인한다.

기록:

```text
Action: successful_login
Label: normal
```

확인할 내용:

- Login 요청이 Nginx에 기록되는가
- 로그인 이후 Redirect 또는 새로운 Page 요청이 기록되는가
- Suricata에서 같은 흐름의 Network / HTTP Event를 찾을 수 있는가

Password 자체를 Git에 남길 필요는 없다.

DVWA 기본 계정이라는 사실만 Scenario 문서에 적어도 충분하다.

---

### 3. 여러 일반 페이지 이동

로그인 후 공격 기능을 실행하지 말고 여러 메뉴를 정상적으로 이동한다.

예:

- Home
- Instructions
- DVWA Security
- 일반적인 실습 Page 진입 후 아무 공격 없이 화면만 조회

한 페이지에만 머물지 않고 몇 개의 정상 GET Request를 만들어둔다.

기록 예:

```text
Action: normal_page_view
Label: normal
```

---

### 4. 정상 Form 입력

입력값을 받는 DVWA 기능에서 공격 문자열이 아닌 정상 값을 사용한다.

예:

```text
숫자를 요구하는 곳
→ 정상적인 숫자

IP를 요구하는 곳
→ 127.0.0.1 같은 정상적인 값
```

목적은 공격 요청과 동일한 Endpoint에 정상 요청도 만들어두는 것이다.

이 작업이 특히 중요하다.

예를 들어 Command Injection 페이지에서:

```text
정상 입력
→ 127.0.0.1
```

을 먼저 실행해두면 이후 공격 입력과 바로 비교할 수 있다.

---

### 5. 일반적인 반복 조회

같은 페이지를 2~3회 정도 다시 조회한다.

이 행동 자체는 공격이 아니다.

Detection Rule이 단순 반복 요청만으로 공격을 판단하지 않도록 비교 데이터를 만드는 목적이다.

---

### 6. 정상 로그아웃

가능하면 DVWA Logout 기능을 사용하여 로그아웃한다.

기록:

```text
Action: logout
Label: normal
```

---

## Baseline에서 확보해야 하는 Sample

최소 다음 Sample을 확보한다.

```text
Login Page GET
정상 Login
일반 Page GET
정상 Form 요청
Logout
```

각 Sample은 Nginx와 Suricata에서 가능한 범위까지 대응시킨다.

---

# 3.5 Dataset B - Benign / Noise

## 목적

공격은 아니지만 공격처럼 보일 가능성이 있는 데이터를 만든다.

Detection Rule의 False Positive를 확인할 때 사용한다.

---

## 수행할 행동

### 1. 로그인 1~2회 실패

정상 계정 이름을 사용하되 Password를 한두 번 잘못 입력한다.

그 뒤 정상 Password로 로그인한다.

목적:

```text
사용자의 단순 입력 실수
vs
반복적인 공격성 Login 시도
```

를 구분하기 위한 데이터 확보.

한두 번의 실패를 바로 Brute Force로 판단하면 안 된다.

---

### 2. 빠른 새로고침

정상 페이지에서 짧은 시간 동안 몇 차례 새로고침한다.

목적:

단순히 Request 빈도가 높다는 이유만으로 Recon 또는 Attack으로 판단하는 Rule을 방지한다.

---

### 3. 존재하지 않는 Page 요청

DVWA 내부에서 존재하지 않는 URL을 한두 번 요청하여 404 계열 응답을 만들어본다.

목적:

```text
HTTP Error
≠
Attack
```

이라는 정상 비교 데이터 확보.

---

### 4. 특수문자가 포함된 정상 입력

입력 Form에 공격 목적이 아닌 간단한 특수문자나 긴 문자열을 입력해본다.

목적:

특수문자가 있다는 이유만으로 무조건 SQL Injection 또는 Command Injection으로 판단하지 않도록 비교한다.

---

## Noise Dataset 완료 조건

다음 Label을 명확히 붙인다.

```text
noise
```

Attack Dataset과 같은 Folder에 섞어두지 않는다.

---

# 3.6 Dataset C - Scenario B

Scenario B 전체 흐름:

```text
Network Recon
      ↓
Web Attack Attempt
      ↓
Suspicious Host Activity
      ↓
Outbound Network Event
```

목표는 네 단계의 로그가 나중에 하나의 Incident로 연결될 수 있는지를 검증하는 것이다.

첫 실험부터 네 단계를 전부 완성하지 않는다.

권장 진행:

```text
1차
Recon
→ Web Attack Attempt

2차
Recon
→ Web Attack Attempt
→ Host Activity

3차
Recon
→ Web Attack Attempt
→ Host Activity
→ Outbound Event
```

앞 단계의 Log가 정상적으로 확보된 것을 확인한 뒤 다음 단계를 붙인다.

---

# 3.7 Scenario B Step 1 - Network Recon

## 목적

공격자가 Target Server에 어떤 Service가 열려 있는지 조사하는 상황을 만든다.

---

## 실제 수행 방법

공격 역할 PC로 Kali Linux를 사용한다.

Target은 반드시 프로젝트의 AWS Lab Server Tailscale IP 한 대로 제한한다.

Nmap과 같은 Network Scanner를 사용하여 다음 행동을 수행한다.

### 1. Target이 통신 가능한지 확인

Lab Server가 응답하는지 확인한다.

이 행동 자체는 공격 Detection으로 판단할 필요는 없지만 Scenario 시작 시간을 잡는 데 도움이 된다.

---

### 2. 여러 Port를 대상으로 Service 확인

Lab Server의 여러 Port에 짧은 시간 동안 연결을 시도한다.

현재 환경에서 실제로 열려 있을 가능성이 있는:

```text
22 - SSH
80 - Nginx
```

같은 Port와 몇 개의 닫힌 Port가 함께 포함되도록 한다.

목적은:

```text
같은 Source IP
→ 같은 Target
→ 짧은 시간
→ 여러 Destination Port
```

형태의 Network Event를 만드는 것이다.

인터넷 전체나 다른 시스템을 Scan하지 않는다.

---

### 3. 한 번의 Recon으로 끝내기

첫 Dataset에서는 과도하게 반복 Scan하지 않는다.

한 번의 명확한 Recon을 만들고 시작 / 종료 시간을 기록하는 편이 분석하기 쉽다.

예:

```text
14:00:00 Recon 시작
14:00:12 Recon 종료
```

---

## 확인해야 하는 로그

우선 Suricata를 확인한다.

찾을 정보:

```text
timestamp
src_ip
dst_ip
src_port
dst_port
protocol
flow 관련 정보
alert 존재 여부
in_iface
```

Suricata Alert가 반드시 발생해야 성공인 것은 아니다.

Alert가 없더라도 여러 Port에 대한 실제 Network Event가 확인되면 Dataset으로 사용할 수 있다.

Detection 담당이 이후 이 Event들을 기반으로 Rule을 만들 수 있다.

---

## Ground Truth 기록

예:

```text
Scenario ID: B-001
Stage: network_recon
Actor: Kali
Target: Lab Server
Label: attack
Expected Source: Suricata
```

실제 시작 / 종료 시간을 함께 기록한다.

---

## 완료 조건

다음 질문에 모두 답할 수 있어야 한다.

```text
어느 Source에서 Scan했는가?
어느 Target을 Scan했는가?
몇 시에 수행했는가?
Suricata에서 해당 시간의 Event를 찾을 수 있는가?
여러 Destination Port에 대한 시도가 확인되는가?
```

---

# 3.8 Scenario B Step 2 - Web Attack Attempt

Network Recon 이후 발견한 Web Service를 대상으로 공격성 요청을 발생시킨다.

첫 Scenario에서는 다음 두 가지를 권장한다.

```text
SQL Injection Attempt
Command Injection Attempt
```

둘을 한 번에 섞지 말고 각각 별도 행동으로 기록한다.

---

# 3.9 SQL Injection Attempt

## 사전 준비

DVWA에 정상 로그인한다.

DVWA Security Level을 확인한다.

초기 Dataset에서는 `Low`를 권장한다.

메뉴에서 SQL Injection 실습 기능으로 이동한다.

---

## 먼저 정상 요청 생성

공격 입력부터 넣지 않는다.

먼저 정상적인 User ID 값을 넣는다.

예:

```text
1
```

정상 결과가 표시되는지 확인한다.

Ground Truth:

```text
Action: sql_normal_input
Label: normal
```

이 요청은 공격 요청과 비교하기 위한 기준이다.

---

## 공격성 입력 생성

그 다음 SQL 조건을 조작하는 교육용 입력을 사용한다.

예시 테스트 문자열:

```text
1' OR '1'='1' #
```

DVWA 버전이나 Database 처리 방식에 따라 결과는 다를 수 있다.

중요한 것은 특정 결과 화면을 반드시 만드는 것이 아니라:

```text
SQL 문법 특성이 포함된 HTTP Request
```

를 의도적으로 발생시키는 것이다.

Ground Truth:

```text
Action: sql_injection_attempt
Label: attack
```

---

## 확인할 로그

### Nginx

확인:

```text
Timestamp
HTTP Method
URI
Query Parameter
Status
Client IP
```

Browser에서 입력한 특수문자가 URL Encoding되어 보일 수 있다.

예를 들어 `'`, 공백 등의 문자가 원래 입력 문자열 그대로 보이지 않을 수 있으므로:

```text
화면에서 입력한 값
+
실제 Access Log에 기록된 값
```

을 함께 비교한다.

---

### Suricata

확인:

```text
같은 Timestamp 근처의 HTTP Event
같은 Source / Target
URL / HTTP 관련 Field
Alert 발생 여부
```

Alert가 없다면 실패로 처리하지 않는다.

Nginx에 실제 Request가 있고 Suricata에서도 Traffic을 확인할 수 있으면 우선 Sample로 보관한다.

---

## 이 단계에서 판단하면 안 되는 것

SQL Injection 형태의 Request가 기록됐다는 이유만으로:

```text
Server Compromised
```

라고 기록하지 않는다.

이 단계의 Label은:

```text
Web Attack Attempt
```

이다.

실제 Host Activity Evidence가 있어야 다음 단계로 연결할 수 있다.

---

# 3.10 Command Injection Attempt

## 목적

Web Request 이후 실제 Process Activity까지 이어질 수 있는 테스트를 만든다.

Scenario B에서 Web과 Host를 연결하는 데 특히 중요하다.

---

## 사전 준비

DVWA의 Command Injection 실습 기능으로 이동한다.

먼저 정상 입력을 사용한다.

예:

```text
127.0.0.1
```

정상 기능이 동작하는지 확인한다.

Ground Truth:

```text
Action: command_injection_normal_input
Label: normal
```

---

## 첫 공격 테스트

정상 IP 입력 뒤에 무해한 시스템 정보 확인 동작을 추가한 테스트 입력을 사용한다.

예시:

```text
127.0.0.1 && whoami
```

또는 환경에 따라:

```text
127.0.0.1; whoami
```

를 사용할 수 있다.

첫 테스트는 다음과 같은 무해한 확인 범위로 제한한다.

```text
현재 실행 User 확인
Process / Environment 정보 확인
System 이름 확인
```

파일 삭제, 계정 생성, 권한 변경, 서비스 종료 등은 하지 않는다.

---

## 두 번째 테스트

첫 Process 실행이 확인되면 필요할 경우 테스트용 Marker File 하나를 만드는 정도의 동작을 추가할 수 있다.

목적은:

```text
Web Request
→ Process 실행
→ File Activity
```

같은 Evidence를 확보할 수 있는지 보는 것이다.

파일은 프로젝트 전용 임시 위치에 만들고 Scenario 종료 후 정리한다.

System File을 변경하지 않는다.

---

## 확인할 로그

### Nginx

공격 입력이 포함된 HTTP Request가 기록되는지 확인한다.

확인 정보:

```text
Timestamp
URI / Parameter
Client IP
HTTP Status
```

### Suricata

동일 Request의 Network / HTTP Event를 확인한다.

### auditd

Web Request 시점과 가까운 시간에 실제 Process Activity가 보이는지 확인한다.

확인 후보:

```text
Process
Executable
UID / User
Timestamp
File Activity
Parent / Child Process 관계
```

---

## Docker 환경에서 주의할 점

현재 DVWA는 Docker Container에서 실행된다.

따라서 Command Injection이 성공했다고 해서 auditd에 원하는 형태의 Process Event가 반드시 바로 나타난다고 가정하지 않는다.

진행 순서:

```text
1. 실제 Command Injection 실행
2. 해당 시간의 auditd 확인
3. 어떤 정보가 보이는지 기록
4. 부족하면 필요한 auditd Rule 범위를 결정
5. 동일 Test를 다시 수행
```

처음부터 광범위한 audit Rule을 넣어 Log를 폭증시키지 않는다.

---

# 3.11 Scenario B Step 3 - Suspicious Host Activity

Command Injection과 Host Activity는 분리해서 기록한다.

Web Request는:

```text
공격 시도
```

이고,

실제 Process가 실행된 Evidence는:

```text
Host Activity
```

이다.

---

## 확인할 핵심

예를 들어 `whoami`가 실행되었다면 다음 질문에 답한다.

```text
실제로 Process 실행 흔적이 있는가?
어떤 User Context에서 실행됐는가?
Web Request 직후에 발생했는가?
어떤 Executable이 실행됐는가?
```

Marker File을 만들었다면:

```text
파일 생성 Event가 관찰되는가?
생성 시점이 Web Attack 직후인가?
```

를 확인한다.

---

## Ground Truth 예

```text
Stage: suspicious_host_activity
Action: web_process_spawned_system_command
Label: attack
Expected Source: auditd
```

실제 Process와 File 이름을 Note에 기록한다.

---

## auditd에서 아무것도 보이지 않는 경우

Dataset을 실패로 숨기지 않는다.

다음처럼 기록한다.

```text
Web Attack Request: 확인됨
Command 실행 결과: 확인됨
auditd Evidence: 현재 Rule에서는 충분히 확인되지 않음
```

그 뒤 auditd Rule을 조정하고 다시 동일 행동을 수행한다.

이 과정을 기록하면 어떤 Telemetry가 왜 추가되었는지도 나중에 설명할 수 있다.

---

# 3.12 Scenario B Step 4 - Outbound Network Event

## 목적

Web Attack 이후 Server / Container가 외부 방향으로 Network Connection을 만드는 상황을 안전하게 재현한다.

---

## 테스트 구조

외부의 임의 시스템을 사용하지 않는다.

팀이 통제하는 Kali PC를 Test Receiver로 사용한다.

```text
DVWA / Container
        ↓
Lab Server Network
        ↓
Tailscale
        ↓
Kali Test Receiver
```

---

## 실제 수행 방법

### 1. Kali 측에 테스트 수신 지점 준비

Kali PC에서 단순한 임시 HTTP Receiver를 준비한다.

목적은 실제 데이터를 훔치는 것이 아니라:

```text
Server → Kali
```

방향의 단 한 번의 연결을 만드는 것이다.

Receiver의 Port와 시작 시간을 기록한다.

---

### 2. DVWA Command Injection을 통해 Test Request 발생

Command Injection 기능에서 서버가 Kali의 Tailscale IP에 있는 Test Receiver로 한 번의 HTTP 요청을 보내도록 한다.

요청 경로는 알아보기 쉽게 정한다.

예:

```text
/scenario-b
```

민감한 파일이나 Credential을 전송하지 않는다.

단순한 Test Request만 발생시킨다.

---

### 3. 시간 기록

Ground Truth에 다음을 적는다.

```text
Outbound 시작 시간
Source 역할
Destination Tailscale IP
Destination Port
Test Path
```

---

## 확인할 로그

주요 대상은 Suricata다.

확인:

```text
Source
Destination
Destination Port
Timestamp
Protocol
Interface
Flow
```

현재 Suricata가 `tailscale0`을 관찰하고 있더라도 Outbound Traffic이 기대한 방식으로 보이는지는 실제로 확인해야 한다.

보이지 않으면:

```text
어떤 Interface를 통해 나갔는지
Suricata Capture 범위가 적절한지
```

를 확인한 뒤 설정을 보완한다.

---

## 완료 조건

다음 연결을 실제 Evidence로 설명할 수 있어야 한다.

```text
Web Attack Attempt
        ↓
Host Process Activity
        ↓
Outbound Connection
```

---

# 3.13 Scenario B 반복 실행

Scenario B를 한 번 성공했다고 끝내지 않는다.

최소 다음과 같이 여러 번 실행하는 것이 좋다.

```text
B-001
→ 첫 성공 Dataset

B-002
→ 같은 절차 반복

B-003
→ 시간 간격 또는 정상 Noise를 일부 섞은 Dataset
```

목적은 Detection Rule이 특정 로그 한 번에만 맞춰지는 것을 방지하는 것이다.

---

# 3.14 Ground Truth 작성 방법

실험 중 즉시 기록한다.

나중에 기억으로 작성하지 않는다.

권장 Field:

```text
scenario_id
stage
timestamp_utc
actor
source_ip
target
action
label
expected_log_source
result
note
```

예:

```text
B-001
web_attack
2026-10-10T06:10:12Z
kali
100.x.x.x
dvwa
sql_injection_attempt
attack
nginx|suricata
request_sent
SQL Injection page test
```

실제 IP를 Repository에 공개하기 부담스럽다면 Sample 공개 단계에서 익명화하고, 원본 Ground Truth는 접근 범위를 제한한다.

---

# 3.15 Telemetry Sample 정리 방법

Raw Log 전체를 그대로 Repository에 올리지 않는다.

실험별로 필요한 구간을 추출한다.

권장 예:

```text
lab/
├── scenarios/
│   ├── baseline/
│   │   ├── README.md
│   │   └── ground-truth.csv
│   └── scenario-b/
│       ├── README.md
│       └── ground-truth.csv
│
└── samples/
    ├── nginx/
    │   ├── baseline-001.log
    │   ├── noise-001.log
    │   └── scenario-b-001.log
    ├── suricata/
    │   ├── baseline-001.json
    │   ├── recon-001.json
    │   └── scenario-b-001.json
    └── auditd/
        └── scenario-b-host-001.log
```

Sample에는 다음 정보가 포함되지 않도록 확인한다.

```text
Private SSH Key
Password
Token
Secret
Live Session Cookie
불필요한 개인 정보
```

Session ID는 가능하면 삭제 또는 익명화한다.

---

# 3.16 Telemetry 문서

## `lab/scenarios/baseline/README.md`

Baseline 시작 전에 만든다.

내용:

```md
# Baseline Scenario

## Environment

- Target
- DVWA Security Level
- Time Standard

## Purpose

정상 사용자 행동의 Web / Network Log 확보

## Actions

1. Login Page 접속
2. 정상 Login
3. 일반 Page 이동
4. 정상 Form 요청
5. Logout

## Expected Logs

- Nginx
- Suricata
- auditd

## Result

실제 실행 후 확인된 내용
```

---

## `lab/scenarios/scenario-b/README.md`

Scenario B를 시작하기 전에 만든 뒤, 각 단계 완료 후 Result를 갱신한다.

```md
# Scenario B - Web-to-Host Activity

## Environment

- Target
- Attacker / Test Client
- DVWA Security Level
- Time Standard

## Purpose

Network / Web / Host Event를 하나의 Incident로 연결할 수 있는 Dataset 생성

## Flow

Network Recon
→ Web Attack Attempt
→ Suspicious Host Activity
→ Outbound Network Event

## Step 1 - Network Recon

### Action

### Expected Evidence

### Result

## Step 2 - Web Attack Attempt

### SQL Injection

### Command Injection

### Expected Evidence

### Result

## Step 3 - Suspicious Host Activity

### Action

### Expected Evidence

### Result

## Step 4 - Outbound Network Event

### Action

### Expected Evidence

### Result

## Issues / Notes

실행 중 발견한 문제와 변경 사항
```

---

# 3.17 Telemetry 완료 및 인계

1차 Dataset이 준비되면 다음 담당자에게 전달한다.

Backend / Data에 전달:

```text
Normal Sample
Noise Sample
Attack Sample
Source별 Log Format
Ground Truth
```

요청:

```text
실제 Sample 기준으로 Parser와 Common Event Mapping을 진행해주세요.
추가로 필요한 Log 종류가 있으면 요청해주세요.
```

Detection / Correlation에 전달:

```text
Normal / Noise / Attack Sample
Ground Truth
Scenario B 실행 순서
```

요청:

```text
정상과 공격의 차이를 비교하고 Detection Rule에 필요한 Field를 정리해주세요.
```

---

# 4. Backend / Data

# 4.1 실제 Sample 구조 확인

## 선행 조건

Telemetry 담당에게 최소 다음을 전달받는다.

```text
Nginx Baseline Sample
Nginx Attack Sample
Suricata Baseline Sample
Suricata Recon / Attack Sample
Ground Truth
```

auditd Parser는 Host Activity Sample이 확보된 이후 진행한다.

---

## 해야 할 일

먼저 코드를 작성하기 전에 각 Source에서 실제로 제공되는 Field를 정리한다.

### Nginx

확인 후보:

```text
Timestamp
Client IP
HTTP Method
URI
Query String
Status
User-Agent
Referer
Session 관련 값
Request Time
```

### Suricata

확인 후보:

```text
Timestamp
Event Type
Source IP / Port
Destination IP / Port
Protocol
Flow ID
HTTP 정보
Alert 정보
Interface
```

### auditd

확인 후보:

```text
Timestamp
Event / Record Type
PID / PPID
Executable
UID / AUID
File / Path
System Call
```

실제 Sample에 없는 값을 있다고 가정하지 않는다.

---

# 4.2 Common Event Schema v0.1

## 목적

Source마다 다른 Field 이름을 공통 구조로 맞춘다.

예:

```text
Nginx Client IP
Suricata src_ip
        ↓
Common Event src_ip
```

---

## 처음 정의할 Field 후보

```text
event_id
timestamp
source_type
host
src_ip
src_port
dst_ip
dst_port
user
process
event_category
event_action
severity
raw_event
```

필요하면 Detection 담당과 협의하여 다음 Field를 추가한다.

```text
http_method
url
status_code
flow_id
session_id 또는 session_ref
parent_process
file_path
```

처음부터 Field를 무작정 많이 만들지 않는다.

실제 Detection / Correlation에 필요한지 확인하고 추가한다.

---

## Missing Field 처리

모든 Source에 모든 정보가 있는 것은 아니다.

예:

```text
Nginx
→ Process 정보 없음

auditd
→ HTTP URL 정보 없음
```

없는 값은 비워둔다.

다른 Event를 보고 추정한 값을 원본 Event Field처럼 넣지 않는다.

추정 정보가 필요하면 Correlation 단계에서 별도로 관리한다.

---

## Detection 담당에게 확인할 내용

Schema 초안을 만든 뒤 다음 질문을 전달한다.

```text
Recon Detection에 필요한 Field가 충분한가?
Web Attack Detection에 필요한 URL / HTTP Field가 충분한가?
Host Activity에 필요한 Process / User Field가 충분한가?
Correlation에서 IP / Host / Process를 연결할 수 있는가?
```

검토 후 v0.1을 확정한다.

---

# 4.3 `docs/specs/common-event-schema.md`

Schema를 실제 Sample에 맞춰 작성한다.

권장 구조:

```md
# Common Event Schema

## Version

v0.1

## Fields

| Field | Type | Required | Description |
| --- | --- | --- | --- |

## Source Mapping

### Nginx

원본 Field → Common Field

### Suricata

원본 Field → Common Field

### auditd

원본 Field → Common Field

## Missing Field Policy

## Timestamp Policy

UTC

## Change Log
```

---

# 4.4 Nginx Parser

## 선행 조건

다음 Sample이 있으면 시작한다.

```text
정상 GET
정상 POST
정상 Login
404 또는 Noise
SQL Injection Attempt
Command Injection Attempt
```

---

## Parser가 해야 하는 일

Nginx Log 한 건에서 최소 다음을 읽는다.

```text
언제 요청했는가
어느 Client가 요청했는가
어떤 Method인가
어떤 URI인가
응답 Status는 무엇인가
```

추가 Field가 있으면:

```text
User-Agent
Referer
Request Time
Session Reference
```

등을 읽는다.

---

## 반드시 확인할 Case

특수문자나 URL Encoding이 있는 공격 요청을 Parser가 깨뜨리지 않는지 확인한다.

예:

```text
Browser 입력
→ SQL Injection 문자열

Nginx Log
→ URL Encoding된 문자열
```

Parser가 값 자체를 임의로 공격 문자열로 바꾸지 않는다.

Raw Value를 보존하고 필요하면 별도 Normalization 단계에서 해석한다.

---

# 4.5 Suricata Parser

## 선행 조건

다음 Event가 포함된 Sample을 받는다.

```text
정상 Web Traffic
Recon Traffic
HTTP Event
Alert Event
```

---

## 처음 지원할 Event Type

Scenario B에 필요한 유형부터 지원한다.

예:

```text
flow
http
alert
```

Suricata가 제공하는 모든 Event Type을 처음부터 구현할 필요는 없다.

---

## 확인할 정보

```text
src_ip
src_port
dest_ip
dest_port
protocol
flow_id
timestamp
http
alert
in_iface
```

하나의 Flow와 관련된 여러 Event를 나중에 연결할 수 있도록 `flow_id` 같은 식별 정보는 가능한 범위에서 보존한다.

---

# 4.6 auditd Parser

## 선행 조건

Telemetry 담당이 실제 Host Activity Sample을 확보한 뒤 시작한다.

---

## 주의할 점

auditd는 하나의 실제 행동이 여러 Record로 나뉠 수 있다.

따라서 한 줄을 바로 하나의 완전한 Event라고 가정하지 않는다.

먼저 Sample에서 같은 Audit Event에 속하는 Record가 무엇인지 확인한다.

그 뒤 Detection에 필요한 형태로 구조화한다.

확인 후보:

```text
Process
Parent Process
Executable
User
File
System Call
Timestamp
```

---

# 4.7 Normalization

각 Parser의 결과를 Common Event Schema로 바꾼다.

예:

```text
Nginx
client_ip
→ src_ip

Suricata
src_ip
→ src_ip

auditd
exe
→ process
```

Timestamp는 UTC 기준으로 맞춘다.

Raw Event는 삭제하지 않고 보존한다.

이유:

나중에 Detection 근거를 다시 확인할 때 원본 정보가 필요하다.

---

# 4.8 Parser Test

각 Parser는 최소 다음 Dataset으로 확인한다.

```text
Normal
Noise
Attack
잘못된 형식 또는 일부 Field가 없는 Sample
```

확인:

```text
Parser Error 없이 처리되는가?
필수 Field가 채워지는가?
없는 값을 임의로 만들지 않는가?
Raw Event가 보존되는가?
```

---

# 4.9 Database

Parser와 Common Event가 안정되기 시작하면 DB를 연결한다.

처음 저장할 것:

```text
Raw Event
Normalized Event
```

Detection 담당 결과가 나오면 추가:

```text
Detection
Incident
Incident ↔ Event
Evidence
```

처음부터 복잡한 최종 Schema를 만들 필요는 없다.

현재 Pipeline에서 실제로 생성되는 데이터를 기준으로 확장한다.

---

# 4.10 API Contract

Frontend와 함께 화면에 필요한 데이터 구조를 정한다.

최소 대상:

```text
Event
Detection
Incident
Timeline
Attack Path
Evidence
```

예를 들어 Incident Detail 화면에서 필요하다면:

```text
incident_id
start_time
end_time
severity
confidence
correlation_reasons
related_events
evidence
```

같은 Field를 합의한다.

---

# 4.11 `docs/specs/api-contract.md`

권장 구조:

```md
# API Contract

## Event

### Fields

### Sample Response

## Detection

### Fields

### Sample Response

## Incident

### Fields

### Sample Response

## Timeline

## Attack Path

## Error Response
```

실제 FastAPI 구현 방법보다 Frontend와 공유할 Data Contract에 집중한다.

---

# 4.12 Backend 인계

Normalized Event가 처음 만들어지면 Detection 담당에게 바로 전달한다.

모든 Parser가 완성될 때까지 기다리지 않는다.

예:

```text
Nginx + Suricata Normalized Event v0.1 완료
→ Detection 담당이 Recon / Web Attack Rule 개발 시작
```

API Contract가 v0.1 수준으로 정리되면 Frontend 담당에게 전달한다.

---

# 5. Detection / Correlation

# 5.1 Dataset 비교

## 선행 조건

Telemetry로부터 다음을 전달받는다.

```text
Normal
Noise
Attack
Ground Truth
```

Backend로부터:

```text
Common Event Schema
Normalized Event Sample
```

을 전달받는다.

---

## 실제로 해야 할 일

같은 기능에 대한 정상 / 공격 Event를 나란히 비교한다.

예:

```text
정상 SQL Injection Page 입력
vs
SQL Injection Attempt

정상 Command Injection Page 입력
vs
Command Injection Attempt

일반 Network Connection
vs
Recon
```

어떤 Field 차이가 탐지에 사용할 수 있는지를 적는다.

---

# 5.2 Detection Result 공통 구조

각 Rule이 제각각 다른 출력 형태를 만들지 않도록 기본 구조를 합의한다.

예:

```text
detection_id
rule_id
timestamp
detection_type
severity
source_event_ids
evidence
description
```

Detection은 반드시 어떤 Event를 근거로 판단했는지 추적 가능해야 한다.

---

# 5.3 DET-001 Network Recon

## 입력

주로 Suricata Normalized Event.

---

## 판단 방향

한 번의 Port 연결만으로 Scan으로 판단하지 않는다.

초기 Rule은 다음 조합을 기준으로 시작할 수 있다.

```text
같은 Source IP
+
같은 Target
+
짧은 Time Window
+
여러 Destination Port
```

예를 들어 첫 Test에서는:

```text
10초 안에 5개 이상의 서로 다른 Port
```

정도를 임시 기준으로 사용한 뒤 실제 Dataset을 보면서 조정할 수 있다.

이 숫자는 최종 기준이 아니라 v0.1 시작점이다.

---

## Evidence

Detection 결과에는 최소 다음을 남긴다.

```text
Source IP
Target
Time Window
시도한 Port 수
관련 Event ID
```

---

## Baseline 검증

정상 Browsing이나 몇 번의 연결만으로 DET-001이 발생하지 않는지 확인한다.

---

# 5.4 DET-002 Web Attack Attempt

## 1차 대상

```text
SQL Injection Attempt
Command Injection Attempt
```

---

## SQL Injection 판단에 사용할 후보

```text
URL / Query Parameter의 SQL 특성
Nginx Request
Suricata HTTP Event
Suricata Alert
HTTP Method
```

특정 문자열 하나만 발견했다고 무조건 확정하는 Rule보다는 가능한 범위에서 여러 근거를 조합한다.

---

## Command Injection 판단 후보

```text
Command Separator 특성
의심 Parameter
Suricata Alert
관련 HTTP Request
```

---

## Detection 이름

이 단계에서는:

```text
Web Attack Attempt
```

로 기록한다.

Host Activity Evidence가 없으면:

```text
Compromise
Successful Exploitation
```

같은 표현을 사용하지 않는다.

---

# 5.5 DET-003 Suspicious Host Activity

## 선행 조건

auditd Normalized Event 확보.

---

## 판단 후보

```text
Web Application Context에서 예상하지 않은 Process 실행
Web Attack 직후 Process 실행
Test Marker File 생성
비정상 Executable 호출
Parent / Child Process 관계
```

단순 Process 실행만으로 공격이라고 판단하지 않는다.

가능하면:

```text
시간
Process
User
Parent Process
직전 Web Attack
```

을 함께 본다.

---

# 5.6 DET-004 Outbound Network Event

## 선행 조건

Telemetry Outbound Sample + Suricata Normalized Event 확보.

---

## 확인 정보

```text
Source Host
Destination
Destination Port
Timestamp
Protocol
Flow
```

단순한 모든 Outbound Connection을 공격으로 판단하지 않는다.

Scenario B에서는 특히:

```text
Suspicious Host Activity 이후
가까운 시간에 발생한 Outbound Connection
```

을 중요하게 본다.

---

# 5.7 `docs/specs/detection-rules.md`

Rule 구현과 동시에 작성한다.

각 Rule은 다음 형식으로 통일한다.

```md
# Detection Rules

## DET-001 Network Recon

### Purpose

### Input Event

### Required Fields

### Condition

### Threshold / Time Window

### Severity

### Evidence

### Test Dataset

### Known Limitations
```

이 문서는 코드 사용법이 아니라 "어떤 조건으로 탐지했는가"를 설명한다.

---

# 5.8 Correlation v0.1

## 선행 조건

최소 다음 두 Detection이 실제로 생성된 뒤 시작한다.

```text
Network Recon
+
Web Attack Attempt
```

처음부터 네 단계를 모두 요구하지 않는다.

---

## 1차 Correlation

예:

```text
Recon Detection
+
같은 External Source
+
같은 Target Server
+
가까운 시간
+
Recon → Web Attack 순서
```

조건을 만족하면 같은 Incident 후보로 묶는다.

---

## Host Activity 추가

Host Detection이 만들어지면 다음을 본다.

```text
Web Attack Target과 같은 Host인가?
Web Attack 직후 발생했는가?
Web Service Context와 연결할 근거가 있는가?
```

External Source IP가 Host Activity Event에 직접 존재하지 않을 수 있으므로 IP 하나만으로 연결하려 하지 않는다.

---

## Outbound Event 추가

다음을 확인한다.

```text
같은 Target Host / Container에서 시작했는가?
Host Activity 이후에 발생했는가?
시간적으로 충분히 가까운가?
```

---

# 5.9 Correlation Reason

Incident에 Event만 묶어놓지 않는다.

왜 묶었는지를 함께 저장한다.

예:

```text
same_external_source
same_target_host
within_time_window
expected_event_sequence
host_activity_after_web_attack
outbound_after_host_activity
```

Frontend가 이 값을 사용하여 사용자에게 연결 근거를 보여줄 수 있다.

---

# 5.10 Confidence

v0.1에서는 복잡한 수학 모델이 필요하지 않다.

예:

```text
Low
→ 시간만 가까움

Medium
→ 시간 + Target 일치 + Detection 순서 일치

High
→ 위 조건 + Host Evidence 또는 Flow / Session 등 강한 추가 근거
```

기준은 `correlation-rules.md`에 명확히 기록한다.

---

# 5.11 Observed / Inferred

둘을 구분한다.

```text
Observed
→ 실제 Log에서 직접 확인된 사실

Inferred
→ 여러 Event를 Correlation하여 추론한 관계
```

예:

```text
Nginx에 SQL Injection Request 존재
→ Observed

그 Request와 30초 뒤 Process 실행이 같은 공격의 일부라고 연결
→ Inferred
```

Frontend에서도 이 차이를 표시할 수 있게 한다.

---

# 5.12 Incident Reconstruction

최종 Incident에는 최소 다음 정보를 포함한다.

```text
Incident ID
Start Time
End Time
Severity
Confidence
Detection 목록
관련 Event
Correlation Reasons
Evidence
Timeline
Attack Path 관계
```

Scenario B 예:

```text
14:00 Recon
14:02 SQL Injection Attempt
14:04 Command Injection Attempt
14:04 Host Process Activity
14:05 Outbound Connection
```

실제로 확인되지 않은 단계는 억지로 포함하지 않는다.

---

# 5.13 Detection 평가

Ground Truth와 결과를 비교한다.

확인:

```text
실제 Attack을 Detection했는가?
Normal / Noise를 잘못 Detection했는가?
실제 Attack을 놓쳤는가?
잘못된 Event를 같은 Incident에 넣었는가?
관련 Event를 Incident에서 놓쳤는가?
```

이 결과를 기준으로 Threshold와 Rule을 조정한다.

---

# 5.14 `docs/specs/correlation-rules.md`

권장 구조:

```md
# Correlation Rules

## Version

## Scenario B

### Input Detection Types

### Required Conditions

### Supporting Conditions

### Event Sequence

### Time Window

### Correlation Reasons

### Confidence

### Observed / Inferred Policy

### Known Limitations
```

---

# 5.15 Detection 인계

Detection Result 구조가 만들어지면 Backend 담당에게 전달한다.

요청:

```text
Detection 저장 구조를 연결해주세요.
```

Incident 구조가 만들어지면 Backend와 Frontend 모두에게 전달한다.

Backend:

```text
Incident DB / API 연결
```

Frontend:

```text
Timeline / Attack Path / Evidence 표현
```

---

# 6. Frontend / Visualization

# 6.1 먼저 정할 화면

다음 흐름을 중심으로 설계한다.

```text
Incident List
      ↓
Incident Detail
      ↓
Timeline
      ↓
Attack Path
      ↓
Evidence
```

Event / Detection List도 필요하지만 Incident 분석 화면을 우선한다.

---

# 6.2 Incident List

최소 표시 후보:

```text
Incident ID
Start Time
End Time
Severity
Confidence
Detection 수
현재 상태
```

사용자가 어떤 Incident를 먼저 볼지 선택할 수 있어야 한다.

---

# 6.3 Incident Detail

표시 후보:

```text
Incident 기본 정보
관련 Detection
Source / Target
Correlation Reasons
Confidence
Evidence
Related Events
```

여기서:

```text
왜 하나의 Incident로 묶였는가?
```

를 사용자가 확인할 수 있어야 한다.

---

# 6.4 Event / Detection Detail

각 Event에서:

```text
Timestamp
Source Type
Source / Destination
Event Category
Raw Event 일부
```

를 확인할 수 있게 한다.

Detection에서는:

```text
Rule ID
Detection Type
Severity
Evidence
관련 Event
```

를 보여준다.

---

# 6.5 Timeline

Incident Event를 시간 순서로 보여준다.

예:

```text
14:00 Recon
     ↓
14:02 Web Attack
     ↓
14:04 Host Activity
     ↓
14:05 Outbound
```

각 항목을 선택하면 관련 Evidence를 확인할 수 있게 한다.

색이나 아이콘만으로 의미를 구분하지 않고 Label도 함께 표시한다.

---

# 6.6 Attack Path

Node 후보:

```text
External Source
Target Host
Web Service
User
Process
Destination
```

Edge는 실제 Event 또는 Correlation 관계를 표현한다.

반드시:

```text
Observed
Inferred
```

를 구분한다.

Graph가 복잡해지면 Node 종류를 무작정 늘리지 않는다.

Scenario B에서 필요한 관계부터 표현한다.

---

# 6.7 Mock Data

Backend API가 실제로 완성되기 전에는 API Contract와 동일한 구조의 Mock JSON을 사용한다.

임의 Field를 Final 구조처럼 확정하지 않는다.

API Contract가 변경되면 Mock Data도 함께 맞춘다.

---

# 6.8 API 연동 순서

Backend Endpoint가 준비되는 순서대로 연결한다.

권장:

```text
Incident List
→ Incident Detail
→ Detection / Event
→ Timeline
→ Attack Path
```

모든 Backend 기능이 끝날 때까지 기다리지 않는다.

---

# 6.9 Frontend 문서

별도 문서를 지나치게 추가하지 않고 기존:

```text
frontend/README.md
```

를 갱신한다.

권장 구조:

```md
# Frontend

## Pages

## Required Data

## Incident View

## Timeline

## Attack Path

## API Dependency

## Current Status
```

---

# 6.10 Frontend 완료 및 인계

실제 Scenario B Incident를 다음 흐름으로 볼 수 있으면 1차 완료다.

```text
Incident 선택
→ Detection 확인
→ Timeline 확인
→ Attack Path 확인
→ Evidence 확인
```

Backend와 실제 API 문제를 확인하고 Detection 담당과 분석 의미가 잘못 표현된 부분이 없는지 검토한다.

---

# 7. 문서 작성 목록

새 문서는 필요한 것만 추가한다.

권장 구조:

```text
docs/
└── specs/
    ├── common-event-schema.md
    ├── detection-rules.md
    ├── correlation-rules.md
    └── api-contract.md

lab/
├── scenarios/
│   ├── baseline/
│   │   ├── README.md
│   │   └── ground-truth.csv
│   └── scenario-b/
│       ├── README.md
│       └── ground-truth.csv
│
└── samples/
    ├── nginx/
    ├── suricata/
    └── auditd/
```

작성 시점:

```text
Baseline 시작 전
→ lab/scenarios/baseline/README.md

실험 진행 중
→ ground-truth.csv

Scenario B 시작 전
→ lab/scenarios/scenario-b/README.md

실제 Sample 확보 후
→ common-event-schema.md

Detection Rule 설계 시작
→ detection-rules.md

2종 이상의 Detection 동작 후
→ correlation-rules.md

Schema / Incident 구조 초안 확정 후
→ api-contract.md
```

---

# 8. 작업 인계 순서

## Stage 1

```text
Telemetry
→ Normal / Noise Dataset 생성

Backend
→ Schema Field 후보 정리

Detection
→ Rule / 필요 Field 후보 정리

Frontend
→ 필요한 화면 / Field 정리
```

---

## Stage 2

```text
Telemetry
→ Recon / Web Attack Sample 생성
→ Backend + Detection 전달
```

Backend:

```text
실제 Sample 기반 Schema 수정
→ Nginx / Suricata Parser
```

Detection:

```text
Normal / Noise / Attack 비교
→ Rule 조건 확정
```

---

## Stage 3

```text
Backend
→ Normalized Event 전달

Detection
→ DET-001 / DET-002 구현
```

Frontend:

```text
API Contract 기반 Mock UI
```

---

## Stage 4

Telemetry:

```text
Host Activity / Outbound Dataset 추가
```

Backend:

```text
auditd / Outbound Event 정규화
```

Detection:

```text
DET-003 / DET-004 추가
```

---

## Stage 5

Detection:

```text
Correlation
→ Incident
```

Backend:

```text
Incident 저장
→ API
```

Frontend:

```text
Timeline
→ Attack Path
→ Evidence
```

---

## Stage 6

전체 팀이 Scenario B를 다시 한 번 실행한다.

```text
실제 행동
→ 실제 Log
→ Parser
→ Detection
→ Correlation
→ Incident
→ API
→ Frontend
```

중간에 수동으로 임의 데이터를 끼워 넣지 않고 처음부터 끝까지 연결되는지 확인한다.

---

# 9. 작업 완료 보고 형식

팀원은 작업 종료 후 다음 내용을 공유한다.

```text
완료
- 어떤 작업을 완료했는지

결과물
- Branch / PR / 파일 위치

검증
- 어떤 Dataset으로 확인했는지

확인 필요
- 다음에 확인해야 할 담당자

다음 작업
- 다음 담당자가 이어서 해야 할 작업

추가 요청
- 필요한 Dataset / Field / API
```

예:

```text
완료
- Scenario B Recon / SQL Injection Sample 생성

결과물
- lab/scenarios/scenario-b/
- lab/samples/nginx/
- lab/samples/suricata/

검증
- B-001 Ground Truth 기준 Timestamp 대조 완료

확인 필요
- Backend / Detection

다음 작업
- Backend: Nginx / Suricata Parsing 및 Mapping
- Detection: Recon / Web Attack Rule 조건 검토

추가 요청
- 필요한 추가 Sample이 있으면 Telemetry 담당에게 요청
```

---

# 10. 현재 각 담당자의 첫 작업

## Telemetry / Lab

```text
1. DVWA Login 상태 확인
2. 필요한 경우 DVWA Database 초기화
3. Security Level 기록
4. Normal Baseline 실행
5. Noise Dataset 실행
6. Ground Truth 작성
7. Scenario B Recon 실행
8. SQL Injection Attempt 실행
9. Command Injection Attempt 실행
10. Nginx / Suricata Sample 정리
11. Backend / Detection에 1차 인계
12. auditd Host Activity 검증
13. Outbound Event 추가
14. Scenario B 전체 반복 Dataset 생성
```

---

## Backend / Data

```text
1. 전달받은 Nginx / Suricata Sample 확인
2. 실제 Field 목록 작성
3. Common Event Schema 초안
4. Detection 담당과 Field 검토
5. Nginx Parser / Normalizer
6. Suricata Parser / Normalizer
7. Normalized Event를 Detection에 인계
8. auditd Sample 확보 후 auditd Parser
9. PostgreSQL 저장
10. API Contract
11. FastAPI 연결
```

---

## Detection / Correlation

```text
1. Normal / Noise / Attack 비교
2. 필요한 Common Event Field 확인
3. DET-001 Recon Rule
4. DET-002 Web Attack Rule
5. Baseline False Positive 확인
6. Host Sample 이후 DET-003
7. Outbound Sample 이후 DET-004
8. 2종 이상의 Detection부터 Correlation v0.1
9. Scenario B 전체 Incident Reconstruction
10. Ground Truth 기반 평가
11. Backend / Frontend에 결과 구조 인계
```

---

## Frontend / Visualization

```text
1. Incident 중심 Page 구조 정리
2. 화면별 필요한 Field 정리
3. Backend API Contract 검토
4. Mock Incident List
5. Mock Incident Detail
6. Detection / Evidence 화면
7. Incident 구조 확보 후 Timeline
8. Correlation 구조 확보 후 Attack Path
9. 실제 API 순차 연동
10. Scenario B End-to-End 결과 검증
```

---

# 11. 최종 확인 기준

프로젝트의 1차 완성은 다음 흐름이 실제 데이터로 연결되는 상태다.

```text
Kali에서 Scenario B 수행
        ↓
AWS Lab에서 Log 발생
        ↓
Nginx / Suricata / auditd
        ↓
Parser / Normalization
        ↓
Detection
        ↓
Correlation
        ↓
Incident Reconstruction
        ↓
PostgreSQL / FastAPI
        ↓
Frontend
        ↓
Timeline / Attack Path / Evidence
```

각 단계에서는 실제로 관찰된 정보와 추론한 정보를 구분하고, 다음 단계가 사용할 수 있는 결과물을 남긴다.
