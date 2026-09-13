# Project Scope

## 침해사고 로그 분석 및 공격 추적 플랫폼

> 이 문서는 프로젝트의 구현 범위를 단순히 나열하기 위한 문서가 아니다.  
> 팀원 모두가 “왜 이 로그와 프로그램을 사용하는지”, “원래 어떤 목적으로 존재하는 기술인지”, “그 기술이 어떤 방식으로 동작하고 어떤 기록을 남기는지”, “그 기록을 우리 프로젝트에서 어떻게 보안 분석에 활용하는지”까지 이해할 수 있도록 작성한다.
>
> 현재 프로젝트는 `Scenario B. Web-to-Host Activity`를 대표 검증 시나리오로 사용하지만, 시스템 전체가 Scenario B에만 종속되도록 구현하는 것은 목표가 아니다.

---

# 1. 프로젝트를 처음 선정했을 때의 방향

처음 선정한 주제는 다음과 같다.

> 침해사고 로그 분석 및 공격 추적 플랫폼

처음 이 주제를 선택했을 때의 범위는 지금보다 훨씬 넓었다.

서버, 웹, 네트워크 등 여러 환경에서 발생하는 다양한 로그를 수집하고, 각각의 로그에 남은 보안 흔적을 분석하여 공격자의 행동 흐름을 추적하고 시각화하는 시스템을 생각했다.

중요한 것은 단순히 여러 로그를 한 화면에 보여주는 시스템을 만들려는 것이 아니었다는 점이다.

예를 들어 다음과 같은 기록이 각각 존재한다고 가정한다.

```text
Nginx
→ 특정 IP가 /admin 페이지에 접근함

Suricata
→ 동일 IP에서 여러 Port로 연결 시도가 발생함

auditd
→ 웹 서버 내부에서 의심스러운 명령이 실행됨
```

각 로그를 따로 검색하는 기능만 있다면 사용자는 세 기록을 직접 찾아 비교해야 한다.

우리 프로젝트가 처음부터 목표로 했던 것은 여기서 한 단계 더 나아가는 것이다.

```text
네트워크에서 먼저 탐색이 발생했고
        ↓
그 IP가 웹 서버로 공격성 요청을 보냈으며
        ↓
이후 서버 내부에서 의심스러운 행위가 발생했다
```

처럼 서로 다른 위치의 기록을 하나의 공격 흐름으로 연결하는 것이다.

즉, 프로젝트의 핵심은 다음과 같다.

```text
여러 종류의 로그 수집
        ↓
공통된 Event 구조로 변환
        ↓
공격 또는 이상 행위 탐지
        ↓
서로 관련된 Event 분석
        ↓
Incident 구성
        ↓
Attack Timeline / Attack Path 재구성
```

---

# 2. 왜 여러 시나리오 중 Scenario B를 선택했는가

처음 프로젝트 주제를 정했을 때는 특정 공격 시나리오 하나만 구현하는 방향이 아니었다.

원래 주제 자체가

```text
서버
웹
네트워크
인증
Host Activity
```

등 여러 영역에서 발생하는 로그를 수집하고, 서로 다른 Event를 연관 분석하여 하나의 침해사고 흐름으로 재구성하는 것이었기 때문에, 시간과 인력이 충분하다면 여러 종류의 공격 시나리오를 반복해서 만들어 시스템을 검증하는 것이 가장 이상적이다.

예를 들어 다음처럼 서로 성격이 다른 시나리오를 여러 개 준비할 수 있다.

```text
인증 공격 시나리오
웹 공격 시나리오
네트워크 탐색 시나리오
Host 내부 행위 시나리오
여러 Layer가 이어지는 다단계 공격 시나리오
```

하지만 현재 프로젝트의 현실적인 조건은 다음과 같다.

```text
팀원       4명
개발 기간   약 3~4개월
목표       핵심 기능이 실제로 동작하는 완성된 시스템 구현
```

따라서 공격 종류를 많이 늘리기보다, 프로젝트의 핵심 기능인

```text
Detection
    ↓
Event Correlation
    ↓
Incident Reconstruction
```

을 충분히 검증할 수 있는 대표 시나리오를 우선 선정하는 것이 더 현실적이라고 판단했다.

그 과정에서 대표 후보를 두 가지로 좁혔다.

---

## 2.1 Scenario A. Authentication Attack

첫 번째 후보는 인증 공격을 중심으로 한 Scenario A였다.

기본 흐름은 다음과 같다.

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

상황으로 풀면 다음과 같다.

```text
공격자가 SSH 로그인을 반복해서 시도한다.
        ↓
여러 번의 인증 실패가 발생한다.
        ↓
시스템이 Brute Force 가능성을 탐지한다.
        ↓
이후 같은 Source IP 또는 관련 계정에서 로그인 성공이 발생한다.
        ↓
로그인 이후 sudo 사용 또는 Host 내부 행위가 발생한다.
        ↓
각 Event를 하나의 Incident로 연결할 수 있는지 확인한다.
```

Scenario A에서 핵심이 되는 데이터는 주로 다음과 같다.

```text
Linux Authentication / System Log
        +
auditd
```

이 시나리오의 장점은 흐름이 비교적 명확하다는 것이다.

반복적인 로그인 실패, 로그인 성공, sudo 또는 Host Activity처럼 Event의 의미를 이해하기 쉽고, 처음부터 끝까지 하나의 Vertical Slice를 구현하기에도 비교적 적합하다.

예를 들어 다음 질문을 검증할 수 있다.

```text
반복 로그인 실패를 정확히 탐지할 수 있는가?

정상적인 몇 번의 로그인 실패를 Brute Force로 과도하게 판단하지 않는가?

Brute Force 이후 발생한 로그인 성공을 기존 Event와 연결할 수 있는가?

로그인 이후 sudo 또는 Host Activity를 같은 Incident에 포함할 수 있는가?
```

다만 프로젝트 전체가 Scenario A를 중심으로 구성될 경우 분석 범위가 인증과 Host 영역에 상대적으로 집중될 수 있다.

즉 Event Correlation 자체는 구현할 수 있지만, Network → Web → Host처럼 서로 다른 보안 Layer를 폭넓게 연결하는 구조를 보여주기에는 Scenario B보다 범위가 좁다.

---

## 2.2 Scenario B. Web-to-Host Activity

두 번째 후보가 현재 선택한 Scenario B다.

기본 흐름은 다음과 같다.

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

상황으로 풀면 다음과 같다.

```text
공격자가 대상 서버의 Network Service를 탐색한다.
        ↓
웹 서비스를 발견하고 공격성 HTTP Request를 보낸다.
        ↓
그 이후 서버 내부에서 의심스러운 Process 또는 Command Activity가 발생한다.
        ↓
서버에서 외부 시스템으로 추가 Network Connection이 발생한다.
        ↓
각 Layer에 흩어진 Event를 분석하여 하나의 Incident로 재구성한다.
```

이 시나리오에서는 다음과 같이 서로 다른 영역의 데이터가 연결될 수 있다.

```text
Suricata
→ Network

Nginx
→ Web

auditd
→ Host

Suricata
→ Network
```

Scenario B의 중요한 점은 단순히 공격 단계가 많다는 것이 아니다.

각 단계에서 관찰하는 대상 자체가 다르다.

```text
Suricata
→ Network에서 어떤 통신과 공격 징후가 있었는가?

Nginx
→ 실제 Web Server에 어떤 HTTP Request가 들어왔는가?

auditd
→ 그 이후 Host 내부에서 어떤 행위가 발생했는가?
```

따라서 서로 다른 로그를 공통 Event 구조로 변환하고 관계를 분석하는 본 프로젝트의 핵심 구조와 잘 맞는다.

또한 다음과 같은 중요한 구분을 실험할 수 있다.

```text
Web Attack Attempt가 있었다
        ≠
실제 서버 침해가 성공했다
```

Nginx에서 공격성 Request를 발견한 뒤 실제 Host Activity가 존재하는지를 auditd로 별도로 확인해야 하므로, 단순 Pattern Detection에 그치지 않고 여러 Evidence를 연결하는 분석이 필요하다.

---

## 2.3 두 후보를 비교했을 때

두 시나리오 모두 잘못된 선택은 아니다.

오히려 시간과 인력이 충분하다면 둘을 모두 구현하고, 이후 추가 시나리오까지 확장하여 서로 다른 상황에서 Detection과 Correlation이 제대로 동작하는지 검증하는 것이 이상적이다.

다만 현재 조건에서는 하나의 대표 다단계 시나리오를 먼저 완성하는 것이 현실적이기 때문에 두 후보 중 Scenario B를 우선 선택했다.

간단히 비교하면 다음과 같다.

| 구분             | Scenario A                        | Scenario B                                              |
| ---------------- | --------------------------------- | ------------------------------------------------------- |
| 중심 영역        | Authentication / Host             | Network / Web / Host                                    |
| 주요 데이터      | Auth/System Log, auditd           | Suricata, Nginx, auditd                                 |
| 대표 탐지        | SSH Brute Force, Suspicious Login | Port Scan, Web Attack Attempt, Suspicious Host Activity |
| Correlation 범위 | 인증 Event와 Host Activity 연결   | 서로 다른 Layer의 Event 연결                            |
| 구현 흐름        | 상대적으로 단순하고 명확          | 더 많은 데이터 소스와 관계 분석 필요                    |
| 현재 역할        | 필요 시 보조·확장 Scenario        | 대표 검증 Scenario                                      |

Scenario B를 선택한 가장 큰 이유는 다음과 같다.

> 현재 프로젝트의 핵심이 단순 공격 탐지 하나가 아니라, 서로 다른 로그에 분산된 Event를 연결하여 Incident를 재구성하는 데 있기 때문이다.

Scenario B에서는 Network, Web, Host라는 서로 다른 Layer의 Evidence를 사용해야 하므로 Event Correlation의 필요성이 자연스럽게 드러난다.

따라서 현재는 Scenario B를 먼저 완성하여 전체 분석 Pipeline을 검증하고, Scenario A는 개발 여유가 생기거나 추가 검증이 필요할 경우 확장 가능한 시나리오로 남겨두는 방향이 적절하다.

---

## 2.4 정상 / 잡음 데이터는 별도의 검증 요소로 본다

기존 계획에는 공격 Scenario와 별개로 정상적인 웹 요청, 일반적인 로그인 실패, 평범한 Network Connection 등을 함께 발생시키는 `Benign / Noise` 검증도 고려되어 있었다.

이것은 Scenario A나 Scenario B와 경쟁하는 세 번째 공격 시나리오라기보다, Detection과 Correlation이 정상 Event를 공격으로 과도하게 판단하지 않는지 확인하기 위한 테스트 조건에 가깝다.

예를 들어 Scenario B를 테스트할 때도 다음 데이터를 함께 섞을 수 있다.

```text
정상적인 Web Request
일반 사용자의 SSH Login
정상적인 DNS / HTTP Connection
관계없는 다른 Source IP의 Event
```

이 데이터를 함께 사용하면 다음 문제를 확인할 수 있다.

```text
정상 Event가 공격으로 잘못 탐지되는가?

관계없는 Event가 같은 Incident에 잘못 포함되는가?

Correlation Rule이 너무 넓게 동작하지 않는가?
```

따라서 현재 구조는 다음처럼 이해하면 된다.

```text
대표 공격 검증 Scenario
→ Scenario B

추가 또는 확장 가능한 공격 Scenario
→ Scenario A

정상/잡음 검증 데이터
→ Benign / Noise
```

이 배경을 바탕으로 아래에서는 Scenario B에 필요한 Nginx, Suricata, auditd 등의 구성요소가 원래 어떤 역할을 하는지부터 설명한다.

---

# 3. 왜 먼저 “로그”가 생기는 이유부터 이해해야 하는가

우리 프로젝트에서는 여러 종류의 로그를 사용한다.

그런데 로그를 이해할 때 처음부터 보안 관점으로만 보면 오히려 헷갈릴 수 있다.

대부분의 로그는 원래 “공격자를 잡기 위해” 만들어지는 것이 아니다.

프로그램과 운영체제는 정상적인 서비스를 운영하기 위해 자신의 상태와 동작을 기록한다.

예를 들어 웹 서버는 사용자의 요청을 처리해야 한다.

```text
사용자 브라우저
      ↓
HTTP 요청
      ↓
웹 서버
      ↓
HTML / 이미지 / API 응답
      ↓
사용자 브라우저
```

웹 서버 입장에서는 다음과 같은 정보가 운영에 필요할 수 있다.

```text
누가 요청했는가?
언제 요청했는가?
어떤 주소를 요청했는가?
요청 처리가 성공했는가?
어떤 응답 코드를 반환했는가?
```

이런 정보를 기록한 것이 웹 서버 Access Log다.

처음 목적은 서비스 운영과 장애 확인에 가깝다.

하지만 보안 분석가는 같은 기록을 보고 다른 질문을 한다.

```text
같은 IP가 비정상적으로 많은 요청을 보냈는가?

공격에 사용되는 문자열이 URL에 포함되어 있는가?

관리자 페이지를 반복적으로 탐색했는가?

다른 보안 Event가 발생하기 직전에 이 요청이 있었는가?
```

즉,

> 같은 로그라도 “운영자가 보는 관점”과 “보안 분석가가 보는 관점”이 다르다.

우리 프로젝트는 이런 정상적인 시스템 운영 과정에서 생성되는 여러 기록을 모아 보안 분석에 활용하는 구조다.

---

# 4. 전체 환경을 먼저 이해하기

Scenario B를 기준으로 하면 예상 실습 환경은 크게 다음과 같이 생각할 수 있다.

```text
[Kali / Test Client]
        │
        │ HTTP / Network Traffic
        ▼
[Ubuntu Web Server]
 ├─ Nginx
 ├─ Linux System
 ├─ auditd
 └─ SSH
        │
        │ Network Traffic
        ▼
[Suricata Sensor]
        │
        │ Logs / Events
        ▼
[Analysis Platform]
 ├─ Collector
 ├─ Parser / Normalizer
 ├─ PostgreSQL
 ├─ Detection Engine
 ├─ Correlation Engine
 ├─ FastAPI
 └─ React Dashboard
```

이 구조를 이해하려면 각 프로그램이 원래 어떤 역할을 하는지부터 알아야 한다.

아래에서는 각각을 다음 순서로 설명한다.

```text
원래 무엇인가?
        ↓
평소에는 무슨 일을 하는가?
        ↓
어떤 구조로 동작하는가?
        ↓
왜 로그가 생기는가?
        ↓
로그에는 무엇이 들어가는가?
        ↓
보안 관점에서는 무엇을 볼 수 있는가?
        ↓
우리 프로젝트에서는 어떻게 활용하는가?
```

---

# 5. Nginx

## 5. 1 Nginx는 원래 무엇인가?

`Nginx`는 웹 서버 소프트웨어다.

우리가 웹 브라우저에서 어떤 사이트에 접속하면 브라우저는 서버에 HTTP 요청을 보낸다.

예를 들어 사용자가 다음 주소에 접속했다고 가정한다.

```text
https://example.com/index.html
```

브라우저는 서버에 대략 다음과 같은 요청을 보낸다.

```http
GET /index.html HTTP/1.1
Host: example.com
```

이 요청을 받아 실제 파일이나 애플리케이션의 결과를 사용자에게 돌려주는 역할을 웹 서버가 수행한다.

Nginx는 이런 웹 서버 역할을 수행할 수 있는 대표적인 프로그램 중 하나다.

즉, Nginx가 없어도 웹 서비스 자체는 다른 웹 서버 프로그램을 사용해 만들 수 있다.

예를 들어 Apache HTTP Server나 애플리케이션 서버가 직접 HTTP 요청을 처리할 수도 있다.

Nginx는 “보안을 위한 필수 도구”가 아니라 원래 웹 서비스를 운영하기 위한 소프트웨어다.

---

## 5. 2 Nginx는 어떤 일을 하는가?

Nginx가 할 수 있는 대표적인 역할은 크게 다음과 같다.

### 정적 파일 제공

HTML, CSS, JavaScript, 이미지 같은 파일을 사용자에게 직접 전달할 수 있다.

```text
Browser
   │
   │ GET /logo.png
   ▼
Nginx
   │
   │ logo.png
   ▼
Browser
```

### Reverse Proxy

사용자의 요청을 Nginx가 먼저 받은 다음 내부 애플리케이션 서버로 전달할 수 있다.

```text
Browser
   │
   │ HTTP Request
   ▼
Nginx
   │
   │ Forward
   ▼
Application Server
   │
   │ Response
   ▼
Nginx
   │
   ▼
Browser
```

예를 들어 Python FastAPI 서버가 내부적으로 8000번 Port에서 동작하고 있다고 가정한다.

외부 사용자는 FastAPI에 직접 접근하지 않고 Nginx에 요청할 수 있다.

```text
사용자
   ↓
Nginx : 80 / 443
   ↓
FastAPI : 8000
```

Nginx는 이외에도 Load Balancing, TLS 종료, 캐싱 등의 역할을 할 수 있지만 우리 프로젝트에서는 Nginx 전체 기능을 구현하거나 연구하는 것이 목적은 아니다.

---

## 5. 3 Nginx는 요청을 어떻게 처리하는가?

단순하게 보면 다음 흐름이다.

```text
1. 사용자가 HTTP 요청 전송
        ↓
2. Nginx가 요청 수신
        ↓
3. 설정된 Server / Location 규칙 확인
        ↓
4. 정적 파일을 반환하거나
   Backend Server로 요청 전달
        ↓
5. HTTP Response 반환
```

예를 들어 사용자가 다음 요청을 보냈다고 가정한다.

```http
GET /products?id=10 HTTP/1.1
```

Nginx는 이 요청을 받고 설정에 따라 직접 처리하거나 내부 웹 애플리케이션으로 넘긴다.

이때 Nginx는 “어떤 요청을 받았고 어떤 결과를 반환했는지” 기록할 수 있다.

그 기록이 `Access Log`다.

---

## 5. 4 왜 Nginx Access Log가 만들어지는가?

웹 서비스를 운영하다 보면 다음 문제가 발생할 수 있다.

```text
특정 페이지가 계속 404를 반환한다.

사용자가 접속했다고 하는데 서버에는 요청이 들어오지 않았다.

갑자기 특정 페이지의 요청량이 폭증했다.

어떤 IP에서 문제가 발생했는지 확인해야 한다.
```

이때 요청 기록이 전혀 없다면 원인을 확인하기 어렵다.

그래서 웹 서버는 요청 정보를 로그로 남긴다.

대표적으로 다음 정보가 기록될 수 있다.

```text
요청 시간
Client IP
HTTP Method
Request URI
HTTP Version
Response Status Code
User-Agent
전송한 데이터 크기
```

예시:

```text
203.0.113.10 - - [14/Sep/2026:14:30:11 +0900]
"GET /admin HTTP/1.1" 404 153
```

이것은 원래 웹 서비스 운영과 문제 해결에도 사용되는 기록이다.

---

## 5. 5 보안 관점에서는 Nginx 로그를 어떻게 보는가?

보안 분석에서는 같은 로그에서 공격 흔적을 찾는다.

예를 들어 다음 요청이 있다고 가정한다.

```http
GET /../../etc/passwd
```

정상적인 사용자가 일반적인 웹 서비스를 사용하면서 이런 경로를 요청할 가능성은 낮다.

따라서 Path Traversal Attack Attempt를 의심할 수 있다.

또는 다음과 같은 요청이 있을 수도 있다.

```text
?id=1' OR '1'='1
```

SQL Injection에 사용되는 형태와 비슷한 문자열이 포함되어 있다.

하지만 여기서 반드시 구분해야 하는 것이 있다.

```text
공격성 Request가 존재한다
```

와

```text
공격이 실제로 성공했다
```

는 서로 다른 사실이다.

Nginx Access Log만으로 확인할 수 있는 것은 대부분 “이런 HTTP 요청이 서버에 들어왔다”는 사실이다.

그 요청이 실제 서버 내부에서 어떤 영향을 만들었는지는 다른 로그를 함께 봐야 한다.

---

## 5. 6 우리 프로젝트에서는 Nginx를 어떻게 사용할 것인가?

Scenario B에서 Nginx의 역할은 주로 `Web 단계`다.

```text
Network
   ↓
Web        ← Nginx
   ↓
Host
   ↓
Network
```

예상 흐름은 다음과 같다.

```text
Suricata
Port Scan 또는 Network Recon 관측
        ↓
Nginx
Web Attack Attempt 관측
        ↓
auditd
Suspicious Host Activity 관측
```

즉 Nginx는 “웹 공격 성공 판정기”가 아니다.

우리 프로젝트에서는 다음 사실을 제공하는 데이터 소스에 가깝다.

> 특정 Source IP에서 특정 시간에 특정 HTTP 공격성 요청이 Web Server에 전달되었다.

이 Event를 이후 auditd 또는 Suricata Event와 연결하는 것이 우리 프로젝트의 핵심이다.

---

# 6. Linux Authentication / System Log

## 6. 1 Authentication은 원래 어떤 과정인가?

컴퓨터 시스템은 사용자가 누구인지 확인해야 한다.

예를 들어 SSH를 이용해 Linux 서버에 접속하면 다음 과정이 발생한다.

```text
사용자
   ↓
SSH 접속 요청
   ↓
사용자 ID 제시
   ↓
Password / SSH Key 검증
   ↓
성공 또는 실패
```

이 과정을 `Authentication`, 즉 인증이라고 한다.

Linux는 이런 인증 결과를 운영 및 감사 목적으로 기록할 수 있다.

---

## 6. 2 왜 인증 기록을 남기는가?

관리자 입장에서는 다음 내용을 확인해야 할 수 있다.

```text
누가 서버에 로그인했는가?

로그인에 실패한 사용자가 있었는가?

어떤 IP에서 접속했는가?

sudo를 이용한 권한 상승 행위가 있었는가?
```

따라서 Linux의 로깅 체계는 인증이나 시스템 서비스와 관련된 여러 Event를 기록한다.

Linux 배포판과 로깅 구성에 따라 실제 저장 위치와 파일명은 달라질 수 있다.

예를 들어 어떤 환경에서는 `/var/log/auth.log`와 같은 파일을 사용할 수 있고, 다른 환경에서는 systemd journal을 통해 확인할 수도 있다.

중요한 것은 파일 이름 자체가 아니라 `인증과 시스템 동작에 관한 기록`이라는 역할이다.

---

## 6. 3 보안 관점에서 어떤 의미가 있는가?

예를 들어 다음과 같은 인증 실패가 반복된다고 가정한다.

```text
10:00:01 SSH Login Failed - admin
10:00:02 SSH Login Failed - admin
10:00:03 SSH Login Failed - admin
10:00:04 SSH Login Failed - root
10:00:05 SSH Login Failed - test
```

짧은 시간에 동일 Source IP에서 반복적인 로그인 시도가 발생한다면 SSH Brute Force 가능성을 분석할 수 있다.

또한 다음 흐름도 의미가 있다.

```text
로그인 실패 반복
        ↓
갑자기 로그인 성공
        ↓
sudo 사용
```

하지만 현재 프로젝트는 Scenario B를 중심으로 범위를 조정하고 있기 때문에 Authentication Log가 핵심 데이터 소스가 될지는 실제 구현 과정에서 다시 판단할 수 있다.

Scenario A를 중심으로 했다면 매우 중요한 로그였겠지만, Scenario B에서는 보조 데이터가 될 가능성이 있다.

---

# 7. auditd

## 7. 1 auditd는 원래 무엇인가?

Linux는 여러 프로그램과 사용자가 동시에 동작하는 운영체제다.

서버 내부에서는 계속해서 다음과 같은 행위가 일어난다.

```text
Process 실행
File Open
File Write
사용자 권한 변경
System Call 실행
설정 파일 접근
```

모든 행위를 일반적인 시스템 로그에 자세히 기록하면 로그 양이 매우 많아질 수 있다.

반대로 아무 기록도 남기지 않으면 나중에 중요한 행위를 추적하기 어렵다.

Linux에는 보안 감사(Audit)를 위한 별도의 Framework가 존재하고, `auditd`는 이 Audit 시스템에서 발생하는 기록을 받아 저장하는 사용자 공간 데몬이다.

---

## 7. 2 auditd는 어떻게 동작하는가?

단순화하면 다음과 같다.

```text
사용자 / Process
        ↓
Linux Kernel에서 행위 발생
        ↓
Linux Audit System
        ↓
Audit Rule에 해당하는 Event 생성
        ↓
auditd
        ↓
Audit Log 저장
```

여기서 매우 중요한 개념이 `Audit Rule`이다.

auditd를 설치했다고 해서 서버에서 발생하는 모든 행위를 무조건 기록하는 것은 아니다.

어떤 행위를 감시할 것인지 규칙을 설정할 수 있다.

예를 들어 특정 파일 변경, 특정 System Call, 특정 실행 행위 등을 관찰 대상으로 지정할 수 있다.

---

## 7. 3 왜 auditd가 필요한가?

일반적인 시스템 로그는 서비스 운영에 필요한 정보를 남긴다.

하지만 보안 감사에서는 더 구체적인 질문이 필요할 수 있다.

```text
누가 이 파일을 변경했는가?

어떤 Process가 이 명령을 실행했는가?

어떤 UID로 실행되었는가?

특정 System Call이 실행되었는가?
```

auditd는 이런 질문을 확인할 수 있는 Host-level Evidence를 제공할 수 있다.

---

## 7. 4 Nginx와 auditd의 차이

이 차이는 Scenario B를 이해하는 데 매우 중요하다.

Nginx는 웹 요청을 본다.

```text
Attacker
   ↓
HTTP Request
   ↓
Nginx
```

auditd는 서버 내부에서 발생하는 행위를 본다.

```text
Nginx / Web Application
        ↓
Linux Kernel
        ↓
Process / Command / File Activity
        ↓
auditd
```

예를 들어 Nginx에 공격성 요청이 들어왔다고 가정한다.

```text
10:02:15
GET /vulnerable?...공격성 입력...
```

이것만 보면 공격 요청이 존재한다는 사실은 알 수 있다.

그런데 3초 뒤 auditd에서 웹 서비스와 관련된 계정 또는 Process가 의심스러운 Shell을 실행했다면 상황이 달라진다.

```text
10:02:18
Suspicious Process Execution
```

이제 우리는 다음 두 사실을 갖게 된다.

```text
Web Attack Attempt 존재
+
Host 내부 Suspicious Activity 존재
```

여기에서 두 Event의 시간, Host, Process 등의 관계를 분석하는 것이 Correlation이다.

---

## 7. 5 우리 프로젝트에서 auditd를 어떻게 사용할 것인가?

Scenario B에서 auditd는 매우 중요한 `Host 단계`의 데이터 소스 후보다.

```text
Network
   ↓
Web
   ↓
Host       ← auditd
   ↓
Network
```

우리 프로젝트에서는 auditd 전체 기능을 모두 사용하는 것이 목적은 아니다.

필요한 Host Activity를 관찰할 수 있는 최소한의 Audit Rule을 설계하는 방향이 현실적이다.

예를 들어 다음과 같은 정보가 후보가 될 수 있다.

```text
Process / Command Execution
User / UID
Executable
File Access
필요한 System Call 정보
```

이렇게 범위를 제한해야 로그가 과도하게 증가하는 문제도 줄일 수 있다.

---

# 8. Suricata

## 8. 1 Suricata는 원래 무엇인가?

서버 내부에 Nginx와 auditd가 있다면, Suricata는 주로 `네트워크를 관찰하는 보안 소프트웨어`다.

컴퓨터가 서로 통신할 때 데이터는 네트워크 패킷 형태로 이동한다.

```text
Client
   │
   │ Network Packet
   ▼
Server
```

Suricata는 이런 네트워크 트래픽을 관찰하고 분석할 수 있다.

대표적으로 IDS, IPS, NSM 역할을 수행할 수 있다.

---

## 8. 2 IDS / IPS / NSM의 차이

### IDS

Intrusion Detection System.

네트워크 트래픽을 분석하여 알려진 공격 패턴이나 의심스러운 행위를 탐지한다.

```text
Network Traffic
        ↓
Suricata Rule 확인
        ↓
공격 Pattern 일치
        ↓
Alert 생성
```

### IPS

Intrusion Prevention System.

탐지뿐 아니라 구성에 따라 공격 트래픽을 차단하는 역할까지 수행한다.

우리 프로젝트는 자동 차단 시스템을 만드는 것이 아니므로 IPS 기능이 핵심은 아니다.

### NSM

Network Security Monitoring.

단순히 공격 Alert만 보는 것이 아니라 네트워크에서 어떤 통신이 이루어졌는지 관찰하고 분석하는 접근이다.

우리 프로젝트에서는 Suricata를 단순 “공격 탐지기”로만 보기보다 Network Event를 제공하는 데이터 소스로 보는 것이 이해하기 좋다.

---

## 8. 3 Suricata는 어떻게 동작하는가?

개념적으로 단순화하면 다음과 같다.

```text
Network Traffic
        ↓
Suricata가 Packet / Flow 관찰
        ↓
Protocol 분석
        ↓
Rule 또는 Network Metadata 생성
        ↓
Alert / Flow / HTTP / DNS 등 Event 생성
        ↓
EVE JSON 출력
```

Suricata는 네트워크 패킷을 보고 단순한 Source IP와 Destination IP만 기록하는 것이 아니라 여러 Protocol 정보를 해석할 수 있다.

---

## 8. 4 Flow는 무엇인가?

네트워크에서는 하나의 Packet만 보는 것보다 통신의 흐름을 함께 보는 것이 중요하다.

예를 들어 다음 패킷들이 모두 같은 통신에 포함될 수 있다.

```text
Client → Server
Server → Client
Client → Server
Server → Client
```

이런 연결의 흐름을 `Flow`라는 개념으로 묶어 볼 수 있다.

Scenario B에서 Outbound Network Event를 분석할 때도 개별 Packet 하나보다 어떤 Host가 어떤 외부 IP와 통신했는지가 더 중요한 경우가 많다.

---

## 8. 5 Port Scan은 왜 네트워크에서 보이는가?

공격자가 서버에서 어떤 서비스가 열려 있는지 확인하려고 여러 Port에 연결을 시도할 수 있다.

예:

```text
Attacker → Server:22
Attacker → Server:80
Attacker → Server:443
Attacker → Server:3306
Attacker → Server:8080
```

짧은 시간에 여러 Destination Port로 연결 시도가 발생한다면 Port Scan 가능성을 판단할 수 있다.

이런 행동은 웹 서버 Nginx에 요청이 도착하기 전 단계에서 발생할 수도 있다.

따라서 Suricata와 같은 Network Sensor가 적합하다.

---

## 8. 6 우리 프로젝트에서 Suricata를 어떻게 사용할 것인가?

Scenario B에서는 Suricata가 처음과 마지막 Network 단계를 담당할 가능성이 높다.

```text
Suricata
Network Recon / Port Scan
        ↓
Nginx
Web Attack Attempt
        ↓
auditd
Suspicious Host Activity
        ↓
Suricata
Outbound Network Event
```

즉 우리 프로젝트에서 Suricata의 역할은 다음과 같다.

```text
공격자 쪽에서 들어오는 Network Activity 관찰

+

서버에서 외부로 나가는 Network Activity 관찰
```

그리고 이 Network Event를 Web / Host Event와 연결한다.

---

# 9. Suricata EVE JSON

## 9. 1 EVE JSON은 별도의 보안 프로그램인가?

`EVE JSON`은 보안 프로그램이 아니다. Suricata가 분석 결과를 기록하는 출력 형식 중 하나다.

즉,

```text
Suricata
= 네트워크 분석 프로그램

EVE JSON
= Suricata가 분석 결과를 저장하는 대표적인 로그 형식
```

이라고 이해하면 된다.

---

## 9. 2 왜 JSON을 사용하는가?

사람이 읽는 로그는 다음처럼 단순 문자열일 수 있다.

```text
Attack detected from 10.0.0.5
```

하지만 프로그램이 자동으로 분석하기에는 구조화된 형식이 편하다.

JSON은 다음처럼 Field와 Value가 명확하게 구분된다.

```json
{
  "src_ip": "10.0.0.5",
  "dst_ip": "10.0.0.20",
  "src_port": 53000,
  "dst_port": 80,
  "event_type": "alert"
}
```

이런 형태는 Parser가 데이터를 읽기 쉽다.

---

## 9. 3 EVE JSON에는 어떤 정보가 들어갈 수 있는가?

설정과 Event Type에 따라 다양한 정보가 존재할 수 있다.

예를 들면 다음과 같다.

```text
alert
flow
http
dns
tls
```

우리 프로젝트에서 모든 Event Type을 사용할 필요는 없다.

Scenario B 구현에 필요한 Network Evidence를 중심으로 선택해야 한다.

---

# 10. Linux System Log는 무엇인가?

Linux에서는 운영체제와 여러 Service가 다양한 메시지를 생성한다.

예를 들면 다음과 같다.

```text
Service Started
Service Failed
Kernel Message
Network Interface 상태 변화
Daemon Error
```

이런 메시지들은 운영자가 시스템 상태와 장애 원인을 확인하기 위해 필요하다.

따라서 System Log 역시 원래 보안 전용 로그는 아니다.

하지만 침해사고 분석 과정에서는 다음처럼 보조 Evidence가 될 수 있다.

```text
특정 Service가 비정상 종료됨

예상하지 못한 Service가 시작됨

시스템 상태가 특정 시점에 변경됨
```

Scenario B에서 반드시 핵심 로그로 사용할지는 구현 과정에서 판단할 수 있다.

현재는 Nginx, auditd, Suricata가 더 직접적인 핵심 데이터 소스가 될 가능성이 높다.

---

# 11. 로그 소스별 역할을 한 번에 비교하면

| 영역               | 원래 역할            | 생성되는 주요 정보                          | 보안에서 보는 의미            | Scenario B에서의 역할      |
| ------------------ | -------------------- | ------------------------------------------- | ----------------------------- | -------------------------- |
| Nginx              | 웹 요청 처리         | HTTP Request, Status, Client IP             | 웹 공격 시도 및 비정상 요청   | Web 단계                   |
| auditd             | Linux 보안 감사      | Process, User, File, System Call 관련 Event | Host 내부 행위 확인           | Host 단계                  |
| Suricata           | Network Traffic 분석 | Alert, Flow, IP, Port, Protocol             | Network 공격 징후와 통신 관계 | Network 단계               |
| Authentication Log | 사용자 인증 기록     | Login Success/Failure, SSH 관련 Event       | Brute Force, 계정 접근 분석   | Scenario B에서는 보조 가능 |
| System Log         | 시스템 운영 기록     | Service / System 상태                       | 이상 동작의 보조 근거         | 필요 시 보조               |

이 표에서 중요한 것은 어느 하나가 모든 정보를 제공하지 않는다는 점이다.

```text
Nginx는 Network 전체를 알지 못하고

Suricata는 Host 내부 Process의 의미를 모두 알지 못하며

auditd는 사용자가 어떤 HTTP Request를 보냈는지 직접 알지 못한다.
```

그래서 여러 데이터 소스를 연결해야 한다.

---

# 12. Raw Log에서 Incident까지

이제 각각의 프로그램과 로그가 왜 존재하는지 이해했다면, 우리 분석 플랫폼에서 어떻게 처리되는지를 볼 수 있다.

전체 Pipeline은 다음과 같다.

```text
Nginx / auditd / Suricata 등
        ↓
Raw Log
        ↓
Collector
        ↓
Parser
        ↓
Normalizer
        ↓
PostgreSQL
        ↓
Detection Engine
        ↓
Correlation Engine
        ↓
Incident
        ↓
Timeline / Attack Path
```

---

# 13. Collector

## 13. 1 Collector가 왜 필요한가?

로그는 각각 다른 위치에 저장될 수 있다.

예를 들어 개념적으로 다음과 같다.

```text
Nginx
→ Nginx Log File

auditd
→ Audit Log

Suricata
→ EVE JSON
```

분석 플랫폼이 이 파일을 매번 사람이 복사해서 가져올 수는 없다.

따라서 로그를 읽어 분석 시스템으로 전달하는 단계가 필요하다.

그 역할을 `Collector`라고 부를 수 있다.

```text
Log File
   ↓
Collector
   ↓
Analysis Platform
```

우리 프로젝트는 로그 수집 제품 자체를 만드는 것이 목적이 아니기 때문에 Collector는 가능한 한 단순하고 안정적으로 구성한다.

---

# 14. Parser

로그마다 형식이 다르다.

Nginx:

```text
203.0.113.10 - - [14/Sep/2026:14:30:11] "GET /admin HTTP/1.1" 404
```

Suricata:

```json
{
  "src_ip": "203.0.113.10",
  "dst_ip": "10.0.0.20"
}
```

auditd 역시 완전히 다른 형태를 가진다.

Parser는 각 로그 형식을 이해하고 필요한 값을 꺼낸다.

예를 들어 Nginx Parser는 다음과 같은 값을 추출할 수 있다.

```text
timestamp
src_ip
method
request_uri
status
user_agent
```

Parser는 공격을 판단하는 단계가 아니다.

```text
Parser
= 데이터 구조를 읽는 역할

Detection
= 그 데이터가 보안적으로 의미가 있는지 판단하는 역할
```

이 둘을 구분해야 한다.

---

# 15. Normalizer와 Event Schema

서로 다른 Parser가 데이터를 추출해도 Field 이름과 의미가 제각각이면 Correlation이 어렵다.

예를 들어 세 로그에서 같은 IP를 각각 다르게 표현한다고 가정한다.

```text
Nginx     → remote_addr
Suricata  → src_ip
다른 Log  → client_ip
```

의미는 모두 “요청을 시작한 IP”인데 이름이 다르다.

Normalizer는 이것을 공통 구조로 맞춘다.

```text
remote_addr
src_ip
client_ip
      ↓
    src_ip
```

예상 Event Schema는 다음과 같은 형태를 고려할 수 있다.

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

공통 분석 필드는 정규화하지만 원본 정보도 보존한다.

왜냐하면 나중에 분석 결과가 잘못되었는지 확인하려면 Raw Evidence로 돌아갈 수 있어야 하기 때문이다.

---

# 16. PostgreSQL

## 16. 1 PostgreSQL은 원래 무엇인가?

PostgreSQL은 관계형 데이터베이스 관리 시스템이다.

애플리케이션은 많은 데이터를 메모리에만 보관할 수 없기 때문에 Database에 저장한다.

예를 들어 다음 데이터를 저장할 수 있다.

```text
사용자
상품
게시글
결제
로그
보안 Event
Incident
```

PostgreSQL은 보안 전용 제품이 아니다.

우리 프로젝트에서는 분석 데이터를 안정적으로 저장하고 검색하기 위한 저장소 역할을 한다.

---

## 16. 2 우리 프로젝트에서 무엇을 저장하는가?

예상 데이터는 다음과 같다.

```text
Raw / Normalized Event
Detection Event
Incident
Correlation Reason
Confidence
Evidence Reference
```

즉 PostgreSQL은 “공격을 탐지하는 도구”가 아니라 분석 결과가 쌓이는 중심 저장소다.

---

# 17. Rule-based Detection

이제 정규화된 Event가 Database에 들어왔다고 가정한다.

다음 단계는 `무엇이 보안적으로 의미 있는 Event인가?`를 판단하는 것이다.

예를 들어 Suricata Network Event를 보고 다음 조건을 설정할 수 있다.

```text
동일 Source IP
+
짧은 시간
+
여러 Destination Port 접근
=
Port Scan Detection
```

Nginx에서는 다음과 같은 조건을 생각할 수 있다.

```text
HTTP Request
+
명확한 공격 Pattern
=
Web Attack Attempt
```

auditd에서는 다음처럼 볼 수 있다.

```text
특정 Web Service Context
+
의심스러운 Shell / Command Execution
=
Suspicious Host Activity
```

현재 프로젝트에서는 설명 가능성과 구현 기간을 고려해 Rule-based Detection을 중심으로 한다.

즉 시스템이 “왜 탐지했는지” 설명할 수 있어야 한다.

---

# 18. Event Correlation

Detection을 했다고 프로젝트가 끝나는 것은 아니다.

예를 들어 다음 세 Detection Event가 존재한다고 가정한다.

```text
14:01 Port Scan
14:04 Web Attack Attempt
14:06 Suspicious Host Activity
```

각 Event는 각각 독립적으로 탐지되었다.

Correlation Engine은 이 Event들이 서로 관련되어 있는지 분석한다.

예를 들어 다음 정보를 사용할 수 있다.

```text
시간적 근접성
Source IP
Destination IP
Host
User
Process
Flow / Session
Event Type
Event Order
```

여기서 매우 중요한 것은

```text
같은 IP
=
무조건 같은 Incident
```

가 아니라는 점이다.

여러 조건을 함께 사용해야 한다.

---

# 19. Correlation Reason과 Confidence

시스템이 Event A와 Event B를 연결했다면 이유를 남기는 것이 좋다.

예:

```json
{
  "correlation_reasons": [
    "same_source_ip",
    "same_target_host",
    "within_time_window",
    "expected_event_sequence"
  ]
}
```

이것이 Correlation Reason이다.

Confidence는 해당 연관 결과에 어느 정도 신뢰 수준을 줄 것인지 표현하는 값 또는 등급이다.

```text
Low
Medium
High
```

정확한 계산 방식은 실제 구현과 테스트를 거쳐 결정한다.

중요한 것은 “AI처럼 보이는 점수”를 억지로 만드는 것이 아니라 왜 Event를 연결했는지 설명 가능한 구조를 만드는 것이다.

---

# 20. Incident Reconstruction

관련 Event가 확인되면 하나의 Incident로 구성한다.

예:

```text
Incident #001

14:01 Port Scan
        ↓
14:04 Web Attack Attempt
        ↓
14:06 Suspicious Host Activity
        ↓
14:08 Outbound Network Event
```

여기서 Incident는 단순한 Event 묶음 이상의 의미를 가진다.

사용자는 다음 정보를 확인할 수 있어야 한다.

```text
언제 시작되었는가?

누가 공격자로 추정되는가?

어떤 Host가 대상인가?

어떤 Event들이 포함되었는가?

왜 이 Event들이 연결되었는가?

원본 로그는 무엇인가?
```

---

# 21. Attack Timeline과 Reconstructed Attack Path

Incident를 사람이 쉽게 이해하도록 표현하는 단계다.

## Timeline

시간 순서로 표현한다.

```text
14:01  Port Scan
14:04  Web Attack Attempt
14:06  Suspicious Process Execution
14:08  External Network Connection
```

## Reconstructed Attack Path

Entity 간 관계로 표현할 수 있다.

```text
External IP
     │
     │ Network / Web Activity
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

여기서 `Reconstructed`라는 표현이 중요하다.

우리 시스템이 공격자가 실제로 어떤 생각과 순서로 행동했는지를 완벽하게 증명하는 것은 아니다.

로그에서 관측된 사실과 Correlation Rule을 바탕으로 가능한 공격 흐름을 재구성하는 것이다.

---

# 22. Scenario B를 선택한 이유

초기에는 여러 Scenario를 폭넓게 지원하는 방향을 고려했다.

하지만 팀 구성과 개발 기간을 고려하면 다음 위험이 있었다.

```text
많은 로그
+
많은 공격 Scenario
+
많은 Detection Rule
+
Correlation
+
Graph
+
Dashboard
```

를 모두 구현하려다 결국 각각이 얕게 끝날 수 있다.

따라서 다음 원칙을 세웠다.

> 줄여야 하는 것은 Scenario의 수이지, 분석 과정의 깊이가 아니다.

Scenario B는 다음 흐름을 가진다.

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

이 시나리오의 가장 큰 장점은 하나의 시나리오로 여러 보안 영역을 다룰 수 있다는 것이다.

```text
Network
   ↓
Web
   ↓
Host
   ↓
Network
```

---

# 23. Scenario B와 각 데이터 소스의 연결

Scenario B를 실제 도구와 연결하면 다음처럼 볼 수 있다.

```text
[1] Network Recon
Suricata
Port Scan / Network Activity

        ↓

[2] Web Attack Attempt
Nginx
HTTP Request / URI / Status

        ↓

[3] Host Activity
auditd
Process / Command / User Activity

        ↓

[4] Outbound Network Activity
Suricata
Flow / External Connection

        ↓

[5] Correlation Engine
각 Event 관계 분석

        ↓

[6] Incident Reconstruction
하나의 침해사고 흐름 구성
```

이 구조 때문에 Scenario B는 단순한 웹 공격 재현보다 프로젝트의 핵심 분석 기능을 검증하기에 적합하다.

---

# 24. Scenario B의 장점

## 24. 1 여러 Layer를 한 번에 경험할 수 있다

```text
Network Security
Web Security
Host Security
```

세 영역을 한 시나리오에서 연결할 수 있다.

---

## 24. 2 공격 시도와 실제 Host Activity를 구분할 수 있다

Nginx에서 공격성 Request가 발견됐다고 실제 침해로 단정하지 않는다.

```text
Nginx
Web Attack Attempt
        ↓
auditd
Host Activity 확인
```

별개의 Evidence를 확인한다.

이것은 보안 분석에서 매우 중요한 사고방식이다.

---

## 24. 3 Correlation이 실제로 필요하다

하나의 로그만 가지고 판단할 수 없기 때문에 Event Correlation이 자연스럽게 핵심 기능이 된다.

즉 Scenario를 억지로 Correlation에 맞춘 것이 아니라 Scenario 특성상 Correlation이 필요하다.

---

# 25. Scenario B 전용 프로그램이 되어서는 안 되는 이유

다음 구조는 피해야 한다.

```python
if port_scan:
    if web_attack:
        if host_activity:
            create_incident()
```

이렇게 만들면 Scenario B의 순서 자체가 프로그램 로직이 된다.

우리 목표는 다음 구조다.

```text
Nginx / auditd / Suricata
        ↓
공통 Event Schema
        ↓
Detection Rules
        ↓
Correlation Rules
        ↓
Incident
```

즉 Scenario B는 플랫폼이 제대로 작동하는지 확인하는 대표 Test Case다.

나중에 다른 Scenario를 추가하더라도 Parser, Event Schema, Database, Incident Model 전체를 다시 만드는 구조가 되어서는 안 된다.

---

# 26. 현재 핵심 로그 범위에 대한 판단

README와 기존 Overview에서는 초기 MVP 로그 소스를 다음 네 종류로 정의했다.

```text
Linux Authentication / System
Linux auditd
Nginx Access
Suricata EVE JSON
```

그러나 Scenario B를 대표 Scenario로 선택하면서 우선순위는 달라질 수 있다.

현재 기준에서는 다음 세 영역이 특히 중요하다.

```text
Network
→ Suricata

Web
→ Nginx

Host
→ auditd
```

Authentication / System Log는 Scenario B 구현 과정에서 필요한 보조 근거가 있는지 확인한 뒤 최종 범위를 판단할 수 있다.

즉,

```text
"README에 네 개라고 적혀 있으니 무조건 네 개를 모두 같은 깊이로 구현한다."
```

가 현재 원칙은 아니다.

대신

```text
"Scenario B의 침해사고 흐름을 충분한 Evidence로 재구성하기 위해 필요한 로그를 선택한다."
```

가 더 정확한 기준이다.

---

# 27. 프로젝트의 핵심 정체성을 유지하기 위해 반드시 지켜야 할 것

지원 로그 개수나 Detection Rule 개수는 줄어들 수 있다.

하지만 다음 핵심 구조는 가능한 한 유지해야 한다.

```text
Raw Logs
   ↓
Parsing
   ↓
Normalization
   ↓
Detection
   ↓
Event Correlation
   ↓
Incident Reconstruction
   ↓
Timeline / Attack Path
   ↓
Evidence Review
```

특히 다음은 프로젝트의 정체성과 직접 연결된다.

```text
Event Correlation

Incident Reconstruction

Evidence 추적
```

이 기능이 빠지면 프로젝트가 단순 로그 Viewer나 단순 공격 Detection 프로젝트에 가까워질 수 있다.

---

# 28. 줄여도 되는 것과 최대한 유지해야 하는 것

## 개발 일정에 따라 줄일 수 있는 것

```text
지원 로그 수
Detection Rule 수
Scenario 수
Dashboard 부가 기능
Attack Graph 디자인 복잡도
추가 통계 기능
```

## 최대한 유지해야 하는 것

```text
서로 다른 Layer의 Log 사용
공통 Event Schema
Rule-based Detection
Event Correlation
Incident Model
Correlation Reason
Evidence Reference
Attack Timeline
```

---

# 29. 프로젝트의 기술적 완성도를 확인하는 기준

약한 설명:

> Nginx, auditd, Suricata 로그를 모아서 웹에서 보여주는 시스템을 만들었다.

더 좋은 설명:

> 침해사고의 흔적이 하나의 로그에 모두 남지 않는다는 문제에서 시작하여 Network, Web, Host 영역에서 생성되는 서로 다른 로그를 공통 Event Schema로 정규화하고, Rule-based Detection과 Event Correlation을 통해 관련 Event를 하나의 Incident로 재구성하는 시스템을 구현했다.

이 프로젝트가 성공적으로 완성된다면 다음과 같은 질문에 답할 수 있어야 한다.

```text
Nginx 로그는 왜 필요한가?

Nginx에서 무엇을 관찰할 수 있고 무엇은 알 수 없는가?

auditd를 추가한 이유는 무엇인가?

Web Attack Attempt와 실제 Host Activity를 어떻게 구분했는가?

Suricata Alert와 Flow를 어떻게 활용했는가?

왜 두 Event를 같은 Incident로 묶었는가?

동일 IP라는 이유만으로 연결하지 않기 위해 어떤 조건을 추가했는가?

원본 로그까지 역추적할 수 있는가?
```

이 질문에 팀이 실제 설계와 구현 결과를 바탕으로 답할 수 있다면 프로젝트가 단순 기능 시연을 넘어 충분한 기술적 깊이를 갖추었다고 볼 수 있다.

---

# 30. 현재 프로젝트의 정의

현재 프로젝트를 다음처럼 정의하면 너무 좁다.

```text
Scenario B 공격 분석 프로그램
```

더 정확한 표현은 다음과 같다.

> 서로 다른 보안 영역에서 발생하는 로그를 수집·정규화하고, 탐지된 Event 사이의 관계를 분석하여 하나의 침해사고 흐름으로 재구성하는 플랫폼을 구현한다.  
> 그리고 이 공통 분석 구조가 실제로 동작하는지를 Scenario B를 중심으로 검증한다.

즉,

```text
Project
   =
General Analysis Pipeline
   +
Scenario B Validation
```

이다.

---

# 31. 현재 지향하는 최종 구조

```text
┌──────────────────────────────────────────┐
│         실제 시스템 / 실습 환경          │
│                                          │
│  Suricata     Nginx       auditd         │
│  Network      Web         Host           │
└──────┬──────────┬──────────┬─────────────┘
       │          │          │
       └──────────┼──────────┘
                  ▼
            Raw Log Collection
                  │
                  ▼
                Parser
                  │
                  ▼
              Normalizer
                  │
                  ▼
              PostgreSQL
                  │
          ┌───────┴────────┐
          │                │
          ▼                ▼
     Log Search       Detection Engine
                           │
                           ▼
                    Correlation Engine
                           │
                           ▼
                     Incident Model
                           │
                           ▼
                     FastAPI Backend
                           │
                           ▼
                     React Dashboard
                 ┌─────────┼──────────┐
                 ▼         ▼          ▼
              Evidence   Timeline   Attack Path
```

---

# 32. 최종 원칙

프로젝트를 진행하면서 계획이 바뀌는 것은 자연스럽다.

특정 로그가 예상보다 유용하지 않을 수도 있고, 새로운 로그가 필요할 수도 있다.

Detection Rule이 변경될 수도 있고 Correlation 조건도 테스트 결과에 따라 수정될 수 있다.

하지만 범위를 조정할 때 항상 다음 질문을 기준으로 판단한다.

```text
이 기능을 빼도 Scenario B를 충분히 검증할 수 있는가?

이 기능을 빼도 침해사고 분석 플랫폼이라는 정체성이 유지되는가?

이 기능을 빼도 프로젝트의 핵심 기술적 깊이가 남는가?
```

그리고 가장 중요한 성공 기준은 다음과 같다.

> 얼마나 많은 로그와 공격을 지원했는가보다,  
> 서로 다른 시스템에 흩어진 Evidence를 얼마나 논리적이고 설명 가능한 하나의 Incident 흐름으로 재구성했는가를 더 중요하게 본다.
