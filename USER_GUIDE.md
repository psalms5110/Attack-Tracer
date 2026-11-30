# Incident Log Analysis & Attack Trace Platform — User Guide

침해사고 로그 분석 및 공격 추적 플랫폼 사용자 설명서

| 항목 | 내용 |
| --- | --- |
| 프로그램 | Incident Log Analysis & Attack Trace Platform |
| 문서 버전 | v0.7 사용자 가이드 |
| 작성 기준 | 2026-11-30 KST |
| 기능 검토 기준 | [develop/v0.7 · 001b75c](https://github.com/psalms5110/2026-fall-semester-capstone/tree/001b75cb7f4d6aebb4c4455089db3b56a6459861) |
| 대상 | 보안 분석 입문자, 프로젝트 사용자, 시연 및 기술 검토 담당자 |
| 실행 환경 | 개인 PC의 Docker 기반 독립 합성 시연 환경 |
| 개발 상태 | 통합 후보, 운영 배포 및 실제 전체 Scenario B 검증 전 |

> 이 설명서는 현재 구현된 플랫폼의 사용 방법과 분석 결과의 해석 기준을 안내한다. main에 이 문서가 게시되어 있어도 최신 기능 코드가 main에 병합된 것은 아니다. 실행에는 develop/v0.7의 승인된 기준을 사용한다. 실제 보안 사고 대응에 사용하기 위한 운영 인증·인가, 실측 정확도, 연속 수집 및 배포 검증은 완료되지 않았다.

## 목차

1. [프로그램 소개](#1-프로그램-소개)
2. [시스템 구조](#2-시스템-구조)
3. [핵심 데이터 및 분석 용어](#3-핵심-데이터-및-분석-용어)
4. [설치 및 실행](#4-설치-및-실행)
5. [화면 구성 및 데이터 모드](#5-화면-구성-및-데이터-모드)
6. [Dashboard 사용 방법](#6-dashboard-사용-방법)
7. [Events 사용 방법](#7-events-사용-방법)
8. [Detections 사용 방법](#8-detections-사용-방법)
9. [Incidents 사용 방법](#9-incidents-사용-방법)
10. [Attack Timeline 및 Attack Path](#10-attack-timeline-및-attack-path)
11. [Evidence 확인 방법](#11-evidence-확인-방법)
12. [Scenario B 분석 따라하기](#12-scenario-b-분석-따라하기)
13. [분석 결과의 해석 기준](#13-분석-결과의-해석-기준)
14. [실제 로그 사용 및 접근 보안](#14-실제-로그-사용-및-접근-보안)
15. [오류 해결 및 종료](#15-오류-해결-및-종료)
16. [현재 지원 범위 및 참고 자료](#16-현재-지원-범위-및-참고-자료)

## 1. 프로그램 소개

### 1.1 개발 목적

웹 서버, 네트워크 보안 장비, 운영체제는 각자의 관점에서 활동을 기록한다. Nginx는 HTTP 요청을, Suricata는 네트워크 Flow 및 탐지 정보를, auditd는 시스템 호출과 프로세스 활동 등을 기록한다. 서로 다른 형식의 로그를 개별적으로 조회하는 것만으로는 여러 활동이 같은 사건에 속하는지 판단하기 어렵다.

본 플랫폼은 로그를 공통 Event 형식으로 변환하고, 규칙 기반 탐지 및 근거 기반 연관분석을 통해 관련 활동을 Incident 후보로 재구성한다. 분석 결과를 웹 화면에서 조회하고, 시간 흐름과 관계, 관련 Event 및 Evidence를 추적할 수 있도록 구성하였다.

### 1.2 주요 기능

| 기능 | 설명 |
| --- | --- |
| Log Parsing / Normalization | Nginx, Suricata 및 지원되는 auditd 로그를 공통 이벤트 형식으로 변환 |
| Rule-based Detection | 정의된 보안 규칙에 따라 의심스러운 활동 및 공격 시도 후보 식별 |
| Event Correlation | 검토된 수집 범위, 시간, 식별자 및 근거에 따라 관련 활동 연결 |
| Incident Reconstruction | 관련 Event, Detection, Correlation Reason을 하나의 분석 단위로 구성 |
| Dashboard | 저장된 Event, Detection, Incident 및 유형별 분포 조회 |
| Attack Timeline | Incident에 속하는 Event의 관측 시간 흐름 확인 |
| Attack Path | 저장된 Entity 및 Relationship을 그래프와 관계 목록으로 조회 |
| Evidence Metadata | 관련 기록과 원본 참조의 존재 여부 및 정제 상태 확인 |

이 프로그램은 현재 저장된 분석 결과를 조회하는 연구·실습용 플랫폼이다. 자동 차단 장비, 백신, 실시간 IDS, 범용 SIEM 또는 침해사고의 자동 확정 시스템을 대체하지 않는다.

## 2. 시스템 구조

### 2.1 전체 분석 아키텍처

```mermaid
flowchart TD
    subgraph L["Telemetry / Lab"]
        N["Nginx · Web 로그"]
        S["Suricata · Network 로그"]
        A["auditd · Host 로그"]
        W["독립 Witness 및 검토 자료"]
    end
    N --> P["Parsing / Normalization"]
    S --> P
    A --> P
    P --> E["Common Event"]
    E --> D["Rule-based Detection · DET-001~004"]
    D --> C["Correlation · 관계 및 근거 검토"]
    E --> C
    W -.-> C
    C --> I["Incident Candidate"]
    I --> T["Timeline / Attack Path / Reason"]
    E --> DB[("PostgreSQL")]
    D --> DB
    I --> DB
    T --> DB
    DB --> API["FastAPI · Read-only 조회 API"]
    API --> UI["React Web UI"]
    UI --> U["사용자 / 보안 분석가"]
```

위 도식은 통합 분석 설계 및 현재 구현 후보의 처리 흐름을 표현한다. 독립 Witness 자료의 검토 및 입력 계약은 존재하지만, 실제 operation-time Collector 통합과 실측 대응은 진행 중이다. 전체 실제 로그가 자동으로 실시간 수집·분석되고 있다는 뜻은 아니다.

| 구성 요소 | 책임 |
| --- | --- |
| Telemetry / Lab | 승인된 환경의 로그 관측, 수집 범위·원본·독립 근거 관리 |
| Backend / Data | 파싱·정규화·검증, 데이터 저장과 조회 API 제공 |
| Detection / Correlation | 규칙 판정, 관계의 조건 검토, Incident 후보 및 분석 결과 생성 |
| PostgreSQL | Event 및 분석 결과와 관계·참조 보존 |
| FastAPI | 저장된 데이터의 목록·상세·통계·관계 조회 |
| React | 데이터 모드 전환, 분석 결과의 시각화 및 상세 조회 |

### 2.2 개인 PC Local Demo 구조

```mermaid
flowchart LR
    B["Browser · 127.0.0.1:18080"]
    subgraph D["Local Docker Compose"]
        WEB["web · Nginx + React · 8080"]
        API["api · FastAPI · 8000"]
        DB[("db · PostgreSQL · 5432")]
        SEED["초기 합성 Event 및 분석 seed"]
        WEB -->|"/api/v1/ 요청"| API
        API --> DB
        SEED --> DB
    end
    B --> WEB
```

- 웹 컨테이너만 호스트의 127.0.0.1:18080에 게시한다.
- API와 DB 포트는 호스트에 별도 게시하지 않는다. DB는 내부 data 네트워크에 위치한다.
- 최초 기동 시 합성 Scenario B Event를 바탕으로 탐지·상관분석·저장 결과가 준비된다.
- Local Demo는 AWS 서버의 실제 로그나 팀 공용 PostgreSQL에 접속하지 않는다.
- DB는 임시 메모리 파일시스템(tmpfs)을 사용한다. 스택 종료 시 시연 데이터는 사라진다.

### 2.3 데이터 흐름과 원본 추적

```mermaid
flowchart LR
    RAW["Raw Log"] --> EVENT["Event · 관측 기록"]
    EVENT --> DET["Detection · 규칙 판정"]
    EVENT --> INC["Incident · 분석 단위"]
    DET --> INC
    INC --> REASON["Correlation Reason"]
    INC --> TIME["Timeline"]
    INC --> PATH["Attack Path"]
    REASON --> REF["관련 Event ID"]
    TIME --> REF
    PATH --> REF
    REF --> META["Evidence Metadata"]
```

Event ID, Detection ID, Incident ID 및 Reason ID는 각각의 기록을 참조하기 위한 식별자다. 식별자 문자열만 보고 실제 공격자나 대상 호스트를 추정하지 않는다. 원본 증거는 별도 보존 및 검토 대상이며 메타데이터만으로 원본의 무결성까지 증명되지는 않는다.

## 3. 핵심 데이터 및 분석 용어

| 용어 | 의미 | 해석 시 주의사항 |
| --- | --- | --- |
| Raw Log | 센서가 생성한 원본 기록 | 비밀값·개인정보 포함 가능 |
| Event | 원본 기록을 공통 형식으로 정규화한 관측 단위 | Event 자체가 공격이라는 뜻은 아님 |
| Detection | 규칙에 의해 식별된 보안 관련 판정 | 동일 행위를 여러 센서가 관측할 수 있음 |
| Incident | 관련 Event 및 Detection을 묶은 분석 단위 | Candidate는 확정 사고가 아님 |
| Correlation Reason | 여러 기록을 연결한 이유 및 근거 참조 | 단순 시간/IP 일치는 인과관계의 증명이 아님 |
| Entity / Node | Attack Path에 저장된 개체 | 노드 이름·위치로 공격자 추정 금지 |
| Relationship / Edge | 저장된 개체 간 방향성 관계 | Observed와 Inferred 구분 필요 |
| Evidence | 분석 근거가 되는 원본 또는 관련 기록 | 실제 원본 검토와 접근 승인이 별도 필요 |
| Severity | 보안 판정의 심각도 | 공격 성공 여부·확률과 다름 |
| Confidence | 근거의 신뢰 수준 | 미산정 가능; 성공 확률이 아님 |
| Ground Truth | 독립적으로 확인한 실제 정답 및 관측 근거 | 탐지 결과에 맞춰 사후 작성하지 않음 |

예를 들어 동일한 HTTP 요청이 Nginx와 Suricata에서 각각 기록되면 두 Event 및 두 Detection으로 표현될 수 있다. 따라서 탐지 2건이 독립적인 공격 2건을 의미하지는 않는다.

## 4. 설치 및 실행

### 4.1 준비사항

| 항목 | 필요 조건 |
| --- | --- |
| 운영체제 | Windows / macOS / Linux (개인 PC, 각 OS 실사용 검증 별도) |
| Git | 비공개 GitHub 저장소에 접근 가능한 계정 |
| Docker | Docker Desktop의 Linux containers 또는 Docker Engine |
| Compose | Docker Compose v2 |
| 브라우저 | 최신 일반 웹 브라우저 |
| 네트워크 | 저장소 clone 및 Docker 이미지 빌드에 필요한 인터넷 연결 |

Python과 Node.js는 Demo 이미지에서 준비되므로 시연만을 위해 호스트에 별도로 설치할 필요는 없다. AWS SSH 계정이나 실제 DB 비밀번호도 필요하지 않다. 기존 개발 폴더에 미커밋 변경이 있다면 보존하고 새 폴더를 사용한다.

### 4.2 저장소 내려받기 및 환경 확인

Git Bash, PowerShell 또는 Linux/macOS 터미널에서 실행한다. Docker를 먼저 시작한다.

```bash
git clone --branch develop/v0.7 https://github.com/psalms5110/2026-fall-semester-capstone.git capstone-local-demo
cd capstone-local-demo
git rev-parse HEAD
git status --short
docker context show
docker compose version
docker compose -f demo/compose.yaml config --quiet
```

팀에서 공지한 승인된 SHA인지 확인한다. Docker context가 개인 PC의 로컬 엔진이어야 한다. 기존 동일 Compose 프로젝트 또는 18080 포트를 사용하는 프로그램이 있다면 소유자를 확인하고 임의 종료하지 않는다. 설정 검사 오류가 발생하면 다음 단계로 진행하지 않는다.

### 4.3 프로그램 실행

```bash
docker compose -f demo/compose.yaml up --build -d --wait --wait-timeout 180
docker compose -f demo/compose.yaml ps
```

정상적으로 실행되면 db, api, web 서비스가 모두 healthy 상태가 된다. 브라우저에서 다음 주소를 입력한다.

[http://127.0.0.1:18080/?source=local](http://127.0.0.1:18080/?source=local)

접속 시 상단에 Local API 데이터 모드가 표시되는지 확인한다. 빌드 및 기동 실패 시 [15절](#15-오류-해결-및-종료)을 참고한다. 자세한 실행 조건은 [Local Demo 가이드](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/demo/README.md)를 따른다.

## 5. 화면 구성 및 데이터 모드

### 5.1 메뉴 구성

```mermaid
flowchart TD
    HOME["Dashboard"]
    HOME --> IL["Incidents"]
    HOME --> DL["Detections"]
    HOME --> EL["Events"]
    IL --> ID["Incident Detail"]
    ID --> OVER["Overview"]
    ID --> TL["Timeline"]
    ID --> AP["Attack Path"]
    OVER --> DL2["Detection Detail"]
    DL --> DL2
    OVER --> ED["Event Detail"]
    TL --> ED
    AP --> ED
    DL2 --> ED
    EL --> ED
    ED --> EVID["Evidence Metadata"]
```

좌측 메뉴로 각 목록에 접근하고 상단 Header에서 데이터 모드를 전환한다. 상세 화면으로 이동하면 현재 데이터 모드를 유지한다.

| 메뉴 | 사용 목적 |
| --- | --- |
| Dashboard | 저장된 분석 결과의 전체 현황 파악 |
| Incidents | 상관분석으로 생성된 Incident 후보 검토 |
| Detections | 규칙별 보안 판정 및 관련 Event 확인 |
| Events | 관측 기록 검색 및 상세·증거 확인 |

### 5.2 Sample과 Local API

| 모드 | 데이터 출처 | 용도 |
| --- | --- | --- |
| Sample | Frontend 내부의 합성 Mock Data | 화면 구조·기능 소개 |
| Local API | FastAPI가 PostgreSQL에서 조회한 저장 결과 | 실제 API 연동 및 분석 결과 조회 |

기본 모드는 Sample이며, Header의 Local API 버튼을 누르거나 주소에 source=local을 지정하여 전환한다. Local Demo의 저장 데이터도 합성이다. 따라서 Local API라는 표시가 실제 침해사고 원본 데이터를 의미하지는 않는다.

Local API 조회 실패 시 자동으로 Sample 결과로 대체하지 않는다. 상세 화면에서 모드를 변경하면 서로 다른 데이터 ID를 혼용하지 않도록 해당 목록 화면으로 이동한다.

### 5.3 공통 상태 표시

| 화면 표시 | 의미 |
| --- | --- |
| Loading | 조회 진행 중 |
| Empty / No records | 현재 요청 조건에 맞는 기록이 없음 |
| Unavailable / Error | API 접근 실패, 응답 검증 실패 또는 관련 데이터 조회 실패 |
| Retry / Try again | 같은 조회를 다시 시도 |
| Unknown / N/A / Not scored | 값이 없거나 미분류·미산정 상태 |

오류를 0건으로 해석하거나 값이 없다는 사실을 정상 또는 안전 판정으로 바꾸지 않는다.

## 6. Dashboard 사용 방법

Dashboard는 저장된 분석 결과의 조회 시점 현황(Snapshot)이다. 실시간 패킷 감시 화면이 아니다.

| 영역 | 표시 내용 및 사용 방법 |
| --- | --- |
| Events | 저장된 정규화 Event 수; 카드 선택 시 Events 목록 |
| Detections | 저장된 규칙 판정 수; 카드 선택 시 Detections 목록 |
| Incident Records | 저장된 연관분석 레코드 수; 카드 선택 시 Incidents 목록 |
| Recent Incidents | 서버가 반환한 최근 Incident 최대 5건과 상태·시간·심각도·관련 건수 |
| Recent Detections | 최근 Detection 최대 5건과 규칙·유형·심각도·판정 |
| Detection Rule Distribution | 전체 Detection의 규칙별 분포; Local 모드에서 해당 규칙 목록으로 이동 |
| Detection Severity Distribution | 전체 Detection의 심각도별 분포; 유효한 버킷에서 필터 조회 |
| Log Source Distribution | Nginx, Suricata, auditd별 Event 분포; 관련 Events 필터로 이동 |
| Attack Path Preview | 최근 Incident를 선택하여 저장된 관계 그래프 미리보기 |

전체 건수와 최근 목록의 행 개수는 다른 의미다. Rule/Severity 통계는 전체 저장 Detection의 분포이며 고유 공격 수, Incident 수, 실시간 트래픽 또는 공격 성공 건수가 아니다. 전체가 0건일 때 비율은 N/A로 표시될 수 있다. 알 수 없는 심각도 버킷은 방어적 분류이며 임의의 심각도를 부여하지 않는다.

사용 예시: DET-002 분포에서 해당 Rule 링크를 선택하고 필터된 Detections 목록의 개수와 상세 근거를 확인한다.

## 7. Events 사용 방법

Events는 센서 로그를 공통 형식으로 정규화한 기록을 조회하는 화면이다.

### 7.1 목록 검색

1. 좌측 Events 메뉴를 선택한다.
2. 필요에 따라 Source Type, From (UTC), To (UTC), Source IP를 입력한다.
3. Apply를 선택하여 조회하고, Reset으로 조건을 초기화한다.
4. Previous / Next로 페이지를 이동한다.
5. 확인할 Event 행의 상세 링크를 선택한다.

| 필터 | 의미 |
| --- | --- |
| Source Type | All / Nginx / Suricata / auditd |
| From (UTC) | 시작 관측 시각 |
| To (UTC) | 종료 관측 시각 |
| Source IP | 출발지 IP 조건 |

시간 입력은 UTC 기준이다. 한국 표준시와 혼동하지 않는다. 예를 들어 KST 18:00은 같은 날짜 UTC 09:00이다. 시작 시간이 종료 시간보다 늦거나 유효하지 않은 조건은 오류가 될 수 있다.

### 7.2 상세 확인

Local Event Detail의 Event summary에서 Event ID, Timestamp, Source type, Event category, Observation을 확인한다. 지원되는 HTTP 관측은 HTTP method 및 HTTP status도 제공한다.

Local 상세에는 원본 URL 경로, 주소·포트, 사용자·프로세스 이름 및 임의 action 문자열을 제공하지 않는 표시 정책이 적용된다. 목록 또는 다른 기존 API에 대해서도 같은 수준의 응답 최소화가 보장된다는 뜻은 아니다. 필요한 원본은 승인된 별도 검토 절차로 확인한다.

## 8. Detections 사용 방법

Detection은 Event가 특정 탐지 규칙의 조건을 만족한 결과다.

### 8.1 탐지 규칙

| Rule ID | 탐지 영역 | 현재 규칙의 범위 |
| --- | --- | --- |
| DET-001 | Network Recon | 같은 수집 구획과 출발지·목적지에서 제한 시간 내 여러 TCP 목적지 포트에 대한 Flow 관측; 기본 60초/서로 다른 포트 4개 이상 |
| DET-002 | Web Attack Attempt | 웹 요청에서 규칙이 지원하는 의심스러운 공격 시도 패턴 식별 |
| DET-003 | Suspicious Host Activity | 검토된 서비스 identity에 해당하는 성공한 특정 shell 실행 관측 |
| DET-004 | Outbound Network Activity | 사전에 검토된 구획·방향·IP·프로토콜·목적지 포트 조건에 맞는 Flow 관측 |

DET-001의 시간창은 센서 기록 시각의 차이를 사용하며 실제 공격 지속 시간의 확증이 아니다. DET-003은 일반적인 모든 악성 프로세스 실행 탐지, DET-004는 모든 비정상 외부 통신 또는 C2/정보 유출 탐지를 의미하지 않는다.

### 8.2 목록 및 상세

Detections 메뉴에서 Rule과 Severity 필터를 선택하여 결과를 좁힌다. All로 전체를 조회하거나 필터 초기화를 사용한다. Other rules는 등록된 DET-001~004 외 규칙 집합이다. 필터 변경 시 목록은 첫 페이지부터 조회한다.

상세 화면에는 Detection ID, Rule 및 버전, Detected, Assessment, Confidence, Related Events, Detection Basis가 표시된다. 근거 Event 링크를 열어 원래 관측 내용을 확인한다.

Detection Basis는 저장된 결과를 허용된 코드 및 문구로 표현한 설명이다. 등록된 Recon 근거의 경우 Distinct ports, Observed span, Window를 확인할 수 있다. 원본 자유 텍스트 및 matched_fields 값은 Local 상세에 임의로 표시하지 않는다. 독립적인 원본 검증은 별도다.

## 9. Incidents 사용 방법

Incident는 탐지 결과와 관련 Event를 근거에 따라 연결한 분석 단위다.

### 9.1 목록 및 상태 확인

Incidents 메뉴에서 Severity 및 Status로 필터링한다. 목록에서 Incident ID, Status, Start–End, Severity, Confidence, Event/Detection/Reason 수를 확인하고 상세 화면으로 이동한다.

| Status | 의미 |
| --- | --- |
| Candidate | 검토 대상 후보; 침해사고 확정 아님 |
| Under Review | 검토 중으로 저장된 상태 |
| Closed | 검토 종료 상태 |
| Unknown | 유효한 상태를 확인할 수 없음 |

현재 웹 화면은 읽기 전용이다. 상태 변경이나 사고 종결 처리를 UI에서 수행하는 기능이 구현된 것으로 해석하지 않는다.

### 9.2 Overview 탭

Incident Summary에서 저장된 분석 단위, 시간 범위, 상태, Severity 및 Confidence를 확인한다. Correlation Reasons에서 각 연결의 설명과 해당 Event 참조를 읽는다. Detections 및 Events 목록으로 이동하여 개별 근거를 비교한다.

등록되지 않은 설명은 임의의 문자열을 대신 표시하지 않는다. Reason이 존재하더라도 전체 공격 흐름의 실제 성립 여부는 원본과 독립 자료로 확인해야 한다.

## 10. Attack Timeline 및 Attack Path

### 10.1 Timeline — 시간 중심 분석

Incident 상세의 Timeline 탭을 선택하면 해당 Incident에 포함된 Event의 관측 시각을 기반으로 한 목록이 표시된다. 각 항목에서 Event 참조를 따라 상세 기록을 검토할 수 있다.

- Timestamp는 UTC 기준이며 일부 일반 화면은 분 단위로 표시한다. Timeline의 원본 시각 정밀도 및 저장된 순서를 구분해 해석한다.
- 여러 Event가 같은 시각에 표시될 수 있으며 표시 순서가 원인과 결과를 증명하는 것은 아니다.
- Flow 종료·보고 시각과 실제 연결 시작 시각은 다를 수 있다.
- Timeline은 시간 관점의 재구성이지 확정된 공격 경로가 아니다.

### 10.2 Attack Path — 관계 중심 분석

Incident 상세의 Attack Path 탭을 선택한다. 그래프는 저장된 Entity와 방향성 Relationship을 표현한다.

```mermaid
flowchart LR
    X["Entity 1"]
    Y["Entity 2"]
    Z["Entity 3"]
    X -->|"Observed · 저장된 관측 관계"| Y
    Y -.->|"Inferred · 추론 관계"| Z
```

위 도식은 선의 의미를 설명하는 개념 예시이며 실제 화면 또는 특정 Incident의 저장 데이터가 아니다.

| 조작 | 사용 방법 |
| --- | --- |
| Zoom out / Zoom in | 50~200% 범위에서 그래프 크기 조절 |
| Reset graph | 기본 배율 및 선택 상태 초기화 |
| Node 선택 | Entity reference 및 유형 확인 |
| Edge 선택 | 방향, Evidence kind, 관련 Event, Correlation Reason 참조 확인 |
| Select entity / relationship | 그래프 외부 선택 목록으로 특정 개체·관계 확인 |
| 스크롤 | 넓은 그래프를 이동하며 확인 |
| 관계 목록 | 그래프와 별도로 저장된 관계 및 참조 확인 |

Local 그래프는 60개 Entity, 120개 Relationship까지 미리보기를 제공한다. 초과 시 표시 제한 안내와 함께 관계 목록을 사용한다. 그래프의 배치 자체는 시간 순서나 인과관계 증거가 아니다.

### 10.3 Observed와 Inferred

| Evidence kind | 그래프 표현 | 의미 |
| --- | --- | --- |
| Observed | 녹색 실선 | 저장 모델에서 직접 관측으로 분류된 관계 |
| Inferred | 보라색 점선 | 분석 조건과 근거로 추론한 관계 |

Observed도 해당 저장 분류와 참조의 의미를 전달하는 것이며 독립 원본 확인을 자동 보증하지 않는다. Inferred 관계는 Correlation Reason과 관련 Event를 함께 검토해야 한다. 색상 외에 선 형태와 텍스트를 함께 확인한다.

## 11. Evidence 확인 방법

1. Incident, Detection, Timeline 또는 Attack Path에서 관련 Event 상세로 이동한다.
2. Evidence metadata · Local API 영역의 Load evidence metadata를 선택한다.
3. 조회 결과의 Event matched, Source 및 아래 플래그를 확인한다.

| 표시 | 의미 |
| --- | --- |
| Event matched | 조회된 메타데이터가 요청 Event와 대응 |
| Raw reference exists | 원본 참조 필드가 존재하는지 |
| Sanitized record available | 정제된 레코드가 있는지 |
| Server redaction applied | 서버가 기록한 정제 여부 |

Raw reference exists가 Yes인 경우에도 원본 파일이 실제로 존재하고 무결성이 검증되었다는 보장은 아니다. 해당 API는 원문, record locator 및 실제 로그 내용을 반환하지 않는다.

Full Evidence는 별도의 서버 토큰 게이트가 적용되며 Local Demo에서는 토큰이 설정되지 않아 차단된다. 현재 사용자별 인증·인가 또는 권한 관리 UI는 없다. 일반 사용자는 원문을 보기 위해 토큰을 임의 설정하거나 접근 제한을 해제하지 않는다.

## 12. Scenario B 분석 따라하기

Scenario B는 Network Recon, Web Attack Attempt, Suspicious Host Activity, Outbound Network Activity가 관련된 상황을 검토하기 위한 대표 실습 시나리오다.

```mermaid
flowchart TD
    R["1. Network Recon · DET-001"]
    H["2. Web Attack Attempt · DET-002"]
    P["3. Host Activity · DET-003"]
    O["4. Outbound Activity · DET-004"]
    R -.->|"Recon–Web 검토"| H
    H -.->|"Web–Host 검토"| P
    P -.->|"Host–Outbound 검토"| O
    O --> C["Incident 후보 · 관련 기록 및 이유"]
```

시나리오 개념도이며 위 단계가 실제 실험에서 자동으로 성립했다는 뜻은 아니다.

### 12.1 시연용 확인 기준

Local Demo를 초기 기동한 후 다음 값을 확인한다. 다른 Sample 데이터나 실제 DB에는 적용하지 않는다.

| 항목 | 합성 Demo 기대값 |
| --- | ---: |
| Events | 8 |
| Detections | 5 |
| Incident Records | 1 |
| DET-001 | 1 |
| DET-002 | 2 |
| DET-003 | 1 |
| DET-004 | 1 |
| Correlation Reasons | 4 |
| Timeline Events | 8 |
| Attack Path Nodes | 9 |
| Attack Path Edges | 11 |

DET-002 두 건은 합성 시나리오에서 웹 요청에 대한 서로 다른 센서 관측을 포함한다. 숫자는 검증용 데이터의 계약이며 실제 탐지 정확도 또는 성공률이 아니다.

### 12.2 분석 실습 순서

| 순서 | 화면에서 수행할 작업 | 확인할 내용 |
| --- | --- | --- |
| 1 | Local API 모드로 Dashboard 접근 | Events 8, Detections 5, Incident Records 1 |
| 2 | Rule Distribution의 DET-002 선택 | 필터된 Detection 2건 및 각 Rule/Assessment |
| 3 | Detection 상세에서 Related Events 열기 | 관련 HTTP 관측, 표시 가능한 method/status |
| 4 | Incidents에서 Candidate 선택 | 관련 Event 8, Detection 5, Reason 4 |
| 5 | Overview에서 Correlation Reasons 확인 | 각 Reason의 설명 및 Event 참조 |
| 6 | Timeline 선택 | 관측 시각 및 Event 8건 |
| 7 | Attack Path 선택 | 9 Nodes / 11 Edges, 방향, Observed/Inferred |
| 8 | Edge의 Event 링크를 통해 상세 이동 | 참조가 현재 Local 모드에서 정상 조회되는지 |
| 9 | Load evidence metadata | Event 대응 및 원본 참조·정제 플래그 |
| 10 | 최종 판단 정리 | 관측 사실, 추론 관계, 추가 확인이 필요한 증거를 분리 |

최종 분석 메모에는 Incident ID, 관측 시간 범위, 관련 Detection Rule, 확인된 Event, Correlation Reason, 불확실한 관계 및 추가 확인할 자료를 기록한다. 합성 시연이므로 실제 공격 성공이나 피해 규모는 결론으로 작성하지 않는다.

## 13. 분석 결과의 해석 기준

### 13.1 Severity

| 단계 | 해석 |
| --- | --- |
| Informational | 정보성 기록 또는 참고 판정 |
| Low | 낮은 심각도의 판정 |
| Medium | 중간 심각도의 판정 |
| High | 우선 검토가 필요한 높은 심각도의 판정 |
| Critical | 가장 높은 심각도 단계 |
| Unknown | 미산정 또는 알려지지 않은 값 |

Severity는 규칙 및 Incident 정책에 따라 부여되는 값이다. 표시 색상만으로 최종 위험을 확정하지 않으며, Incident severity가 미산정이면 Detection의 최대 severity를 임의로 대입하지 않는다.

### 13.2 Assessment와 Confidence

| Assessment | 의미 |
| --- | --- |
| Suspicious Activity | 의심스러운 활동에 대한 판정 |
| Attack Attempt | 공격 시도로 분류된 관측 |
| Confirmed Activity | 해당 활동이 확인됐다는 개별 판정; 전체 침해사고 확정과 다름 |

Confidence는 계약상 0~1의 근거 신뢰 수준 또는 null이다. Not scored는 미산정이라는 뜻이다. 0.8이라는 값이 실제 공격 성공 확률 80% 또는 검증된 모델 정확도 80%라는 뜻은 아니다.

### 13.3 분석 시 주의점

- 동일 IP 또는 가까운 시간만으로 여러 기록을 같은 공격으로 확정하지 않는다.
- 정상 점검, 서비스 자동화 등도 일부 탐지 규칙에 일치할 수 있다.
- 미탐지 결과만으로 공격이 없었다고 단정하지 않는다.
- 관련 자료가 누락·모호하거나 관측 범위 밖이면 확인 불가로 기록한다.
- 실제 탐지 및 상관분석 성능은 독립 Ground Truth와 대조한 TP/FP/TN/FN 등을 기준으로 평가한다. 현재 합성 Demo 숫자로 실측 Precision, Recall, F1을 주장하지 않는다.

## 14. 실제 로그 사용 및 접근 보안

### 14.1 실제 데이터 인수

현재 웹 UI에는 임의 로그 파일 업로드, 실시간 센서 연결, 탐지 재실행, DB 쓰기 기능을 일반 사용자가 직접 실행하는 화면이 없다. 승인된 Lab 및 개발 담당자가 원본 로그를 인수하고 기존 오프라인 분석·저장 절차를 수행해야 한다.

```mermaid
flowchart TD
    A["승인된 Run 및 수집 범위 정의"]
    B["원본 로그·해시·시간 경계 보존"]
    C["파싱 및 Common Event 검증"]
    D["독립 Witness / Ground Truth 검토"]
    E["규칙 및 Correlation 분석 · replay"]
    F["격리 DB 저장 승인 및 readback"]
    G["Local API / UI 조회 검증"]
    A --> B --> C --> D --> E --> F --> G
    D -->|"근거 부족"| H["보류 / 추가 검토"]
```

이 도식은 실제 데이터 검증 절차의 개요다. 승인되지 않은 외부 대상에 대한 실험, 공용 DB 쓰기 또는 센서 설정 변경을 포함하지 않는다. 담당자는 [현장 검증 실행서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/docs/evaluation/scenario-b-field-runbook.md)와 [독립 평가 인수 체크시트](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/docs/evaluation/scenario-b-field-evaluation-checksheet.md)를 따른다.

### 14.2 보안 및 개인정보 보호

- 실제 원본 로그에는 IP, 계정, URL, 쿠키, 토큰 등 민감한 데이터가 포함될 수 있다.
- 승인되지 않은 외부 공유 및 GitHub 커밋을 금지한다. 오류 로그나 화면 캡처도 공유 전에 검토한다.
- Local Demo의 loopback 바인딩을 LAN 또는 공개 인터넷용으로 변경하지 않는다.
- 임시 Evidence 토큰 게이트 및 no-store 응답 정책은 운영 수준의 사용자 인증·RBAC·객체별 인가·접근 감사·TLS를 대체하지 않는다.
- 기존 API가 모두 안전한 최소 응답만 반환한다고 가정하지 않는다. 운영 노출은 별도 보안 검토 및 승인 이후에만 가능하다.

## 15. 오류 해결 및 종료

| 증상 | 확인 및 대응 |
| --- | --- |
| git clone 실패 / Repository not found | 저장소 접근 권한, GitHub 로그인, URL, 네트워크 확인 |
| Docker 연결 실패 | Docker Desktop/Engine 기동, 로컬 Docker context 확인; 임의 권한 확대 금지 |
| Compose config 실패 | 현재 디렉터리 및 승인된 코드 SHA, Compose v2 확인 |
| 18080 포트 충돌 | 기존 프로그램 또는 Compose 스택 소유자 확인; 임의 종료 금지 |
| 브라우저 접속 실패 | docker compose ps에서 web 상태 및 127.0.0.1:18080 게시 확인 |
| Local 데이터 미표시 | Header 데이터 모드, API/DB healthy 상태 확인 후 Retry |
| 결과 수치가 기대값과 다름 | Sample/Local 구분, 코드 SHA, 필터, 초기 seed와 오류 상태 확인 |
| Evidence 원문 차단 | Demo의 정상 제한일 수 있음; 토큰 게이트 해제 금지 |
| 그래프 미표시 | 저장된 관계 존재 여부, API 오류, 그래프 크기 제한 및 관계 목록 확인 |

### 15.1 상태 및 로그 확인

프로젝트 루트에서 다음 조회 명령을 실행한다.

```bash
docker compose -f demo/compose.yaml ps
docker compose -f demo/compose.yaml logs --tail 40
```

오류가 발생하면 OS, 정확한 코드 SHA, 발생 화면 및 오류 상태를 기록한다. 공유 전 로그에 포함된 민감정보를 제거한다.

### 15.2 종료 및 다시 실행

본인의 Local Demo 스택임을 확인하고 다음 명령을 실행한다.

```bash
docker compose -f demo/compose.yaml down
```

임시 DB의 합성 기록은 사라진다. 다른 프로젝트의 Docker 리소스나 볼륨은 삭제하지 않는다. 다시 실행하려면 4.3절의 up 명령을 사용한다. API만 재시작하면 기존 schema로 인해 초기화가 거부될 수 있으므로 해당 Demo 전체를 정상 종료한 뒤 다시 기동한다.

## 16. 현재 지원 범위 및 참고 자료

### 16.1 검증 상태

| 범위 | 현재 상태 |
| --- | --- |
| 합성 분석 파이프라인 및 저장 | 통합 후보에서 CI 검증 |
| API·UI·Docker Demo | 공통 기능 기준 001b75c에서 4개 CI 성공 |
| Kali 개인 PC | db/api/web 기동 및 주요 UI 8개 표시 작업자 보고 |
| 다른 개인 PC / OS | 각자 별도 검증 필요 |
| 개별 실제 로그 및 kernel probe | 제한된 관측과 부분 실측 기록 존재 |
| 실제 전체 Scenario B 및 독립 Witness Collector | 진행 중 |
| 실제 정확도 및 운영 인증·인가 | 미완료 |
| main 기능 코드 병합 및 운영 배포 | 미완료 |

해당 상태는 작성 기준 커밋에 한정한다. 새 기능 변경 이후에는 별도의 CI 및 실행 검증이 필요하다.

### 16.2 참고 문서

| 문서 | 용도 |
| --- | --- |
| [README](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/README.md) | 프로젝트 개요 및 기능 범위 |
| [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/demo/README.md) | 설치·실행 및 격리 조건 |
| [API Contract](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/docs/specs/api-contract.md) | 조회 API와 응답·필터·표시 계약 |
| [Common Event Schema](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/docs/specs/common-event-schema.md) | 정규화 Event 구조 |
| [Detection Result Schema](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/docs/specs/detection-result-schema.md) | 탐지 결과 구조 및 판정 의미 |
| [Incident Model](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/docs/specs/incident-model.md) | Incident, Reason, Timeline 및 Path 관계 |
| [팀 작업 요청서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/docs/roles/v07-team-handoff-20261130.md) | 담당자별 개발 및 검증 기준 |
| [현장 검증 실행서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/docs/evaluation/scenario-b-field-runbook.md) | 승인된 실제 데이터 수집 및 분석 절차 |
| [개발 진행 기록](https://github.com/psalms5110/2026-fall-semester-capstone/blob/001b75cb7f4d6aebb4c4455089db3b56a6459861/docs/progress/README.md) | 실제 구현 및 검증 이력 |
| [통합 검토 PR #183](https://github.com/psalms5110/2026-fall-semester-capstone/pull/183) | 공통 개발 후보 및 변경 이력 |

상세 기술 문서의 역사적 상태는 해당 작성 시점의 기록으로 해석한다. 이 설명서는 사용자 관점의 개요이며 내부 기술 계약이나 실제 검증 결과를 대체하지 않는다.
