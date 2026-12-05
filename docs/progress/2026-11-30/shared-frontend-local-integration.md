# Development Log — 2026-11-30

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-30 (KST) |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | Frontend Local 통합, 독립 시연 환경, 문서 구조 정리 및 v0.7 API 안정화 |
| Status | In Progress |
| Related Issue | N/A |
| Related PR / Commit | [#170](https://github.com/psalms5110/2026-fall-semester-capstone/pull/170) · [#171](https://github.com/psalms5110/2026-fall-semester-capstone/pull/171) · [#172](https://github.com/psalms5110/2026-fall-semester-capstone/pull/172) · [Frontend 7bd45f0](https://github.com/psalms5110/2026-fall-semester-capstone/commit/7bd45f098b6a7065251de8993135199a5f866501) |

## 2. Objective

팀원의 6개 커밋을 최신 검증 후보에 반영하고 이전 합성 DB/API/Chromium 계약을 보존한다.

## 3. Work Performed

- 두 부모를 갖는 통합 커밋으로 #170과 #106 기반 Frontend 브랜치를 연결한다. 46개 팀원 변경 파일 중 공통 변경 4개를 검토하고 나머지는 해당 팀원의 blob을 보존하되 호출부·회귀에 필요한 일부를 조정했다.
- Sample SVG는 별도 컴포넌트로 유지한다. Local 상세와 Dashboard 미리보기는 동일한 엄격한 API projection 및 기존 #155 그래프(60 nodes/120 edges 제한, 방향·선택·zoom·참조 목록)를 사용한다. 선택한 Edge의 Event는 Local 상세로 연결한다.
- Local Incident에서 Dashboard로 돌아갈 때 source=local 유지. 기존 E2E의 Sample Preview 재방문은 Header에서 명시적으로 전환하도록 조정했다.
- 목록에서 total 감소로 offset이 범위 밖이 된 경우 빈 페이지를 허용하되 잘못된 비어 있지 않은 페이지는 거부한다. 회귀 추가.
- 팀원 원본 개발 일지와 Index 단일 View log 구조 유지. 기존 팀원 브랜치와 main은 변경하지 않는다.

### 3.2. Rule / Severity 집계 API (후속 작업)

- `GET /api/v1/statistics/detections`: 전체 Detection 건수를 단일 DB statement로 계산한다. DET-001~004 + other, 5단계 Severity + unknown의 고정 버킷으로 0값 및 합계 일치 계약을 제공한다. 새로운 원문이나 임의 Rule ID를 반환하지 않는다.
- Pydantic 응답 계약, SQLite 최소 테이블을 이용한 API/aggregate 회귀 2개와 기존 격리 PostgreSQL CI에 실제 그룹 집계 비교 1개를 추가했다. 해당 #172 head CI 결과는 4절에 반영했다.
- [API 계약 및 표시 정책 제안](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/specs/api-contract.md) 갱신. UI 차트는 3.3절의 후속 작업으로 연결하며, Event/Incident 집계 및 목록 필터는 별도다.

### 3.3. Dashboard Detection 분포 차트

- Local 화면에서 통계 API를 단일 GET으로 호출하고 같은 응답에서 Rule/Severity 차트를 그린다. Sample은 합성 배열로만 계산한다. 고정 버킷·안전 정수·합계·순서를 검증하며 자유 텍스트·추가 필드를 거부한다. 오류는 Retry, 빈 결과는 0과 N/A로 표시한다.
- Node 회귀 5개 추가 및 기존 합성 Scenario B Chromium에 Local Dashboard 집계와 별도 전체 Detection 목록의 일치, Sample의 비조회 검증을 추가한다. 신규 CI 확인 전에는 완료된 실측으로 기록하지 않는다.

### 3.4. Local 결과 목록 필터 및 차트 연결

- Detection Rule/Severity, Incident Severity/Status를 SQL WHERE 조건으로 적용하여 count와 page에 같은 조건을 사용한다. Rule other는 등록 외 ID, Incident unknown은 NULL이며 Detection unknown에는 링크를 제공하지 않는다.
- Local 필터 URL·첫 페이지 초기화·응답 행 검증·오류 처리와 Dashboard 링크를 연결한다. Sample은 변경하지 않는다.
- API 인자 전달/검증, 격리 PostgreSQL 필터/페이지/참조, Node 필터 응답 및 Chromium 이동·새로고침·초기화 회귀를 추가한다.

### 3.5. 안전한 분석 설명 표시

- 현재 탐지기와 Incident 생성기의 고정 표현을 기준으로 별도 display API를 추가한다. Rule/indicator/version 및 제한된 DET-001 수치, 정확한 제목·Reason 템플릿만 코드로 변환한다. 임의 원문은 새 응답에 전달하지 않는다.
- Local 상세에서 고정 코드와 동일 ID/Reason 집합을 확인하고 통제된 문장을 표시한다. 미분류 및 오류는 별도로 표시하며 기존 참조·Evidence 계약은 유지한다.
- API/모델 2개 및 Node 3개 테스트와 합성 Chromium 상세 표시 회귀를 추가한다. 저장 결과 표시이지 독립 provenance 증명은 아니다.

### 3.6. Event 상세 및 Timeline / Attack Path 표시 보강

- 별도 Event display API와 엄격한 UI 검증을 추가하고 Local Event 상세에서 사용한다. 등록된 관측 유형 및 제한된 HTTP method/status만 제공한다. 원본 주소·경로·계정 등은 표시하지 않는다.
- Timeline action 및 Attack Path relation을 고정 문구로 표시하며 미분류·방향·참조·관측/추론 구분을 유지한다.
- API 2개, Node 3개 및 기존 Chromium 회귀를 확장한다. 기존 목록·Timeline·Path HTTP 계약은 유지하므로 전체 API 정제나 인가 완료를 의미하지 않는다.

### 3.7. 독립 로컬 시연 환경

- CI 전용 seed는 유지하고, 별도 Compose 전용 합성 fixture로 기존 ScenarioBRunnerTests와 실제 분석/원자적 저장/재조회 검증을 재사용한다. 빈 전용 DB 및 identity guard를 적용한다.
- PostgreSQL tmpfs / FastAPI / build된 React+Nginx를 별도 네트워크에 구성한다. 웹만 127.0.0.1:18080, 공유 DB 설정·host mount·실제 로그 없음. 기존 main/AWS/팀 DB 변경 없음.
- [실행 가이드](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/demo/README.md) 및 별도 Compose CI를 추가한다. 기존 CI 결과는 Compose 자체의 실행 결과가 아니다.

### 3.8. 개발 기록 및 상세 기술 자료 분리

- #170의 날짜별 통합 기록을 유지하면서 11-23~29의 비색인 상세 Markdown 79개를 `docs/technical/`로 이동하고 기존 Markdown 상대 링크와 경로 표기를 갱신했다. 11-25 상위 폴더의 Markdown은 26개에서 6개로 줄였다. 원래 기록과 과거 검증 범위는 보존한다. [Technical Record Archive](../../technical/README.md) 참조.

### 3.9. v0.7 현장 인수 및 독립 평가 준비

- #178 기준 main 대비 127 ahead / 0 behind, 팀 Frontend 7bd45f0 포함을 확인했다. #177→#178 변경 112개는 모두 Markdown이다.
- [실측 Run 및 독립 평가 인수 체크시트](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-field-evaluation-checksheet.md)를 추가하고 현장 실행서에 연결했다. 사전 기회 정의, 독립 정답 고정, 실제 Witness·원본 인수, 대상별 미대응 예측 및 제외 사유 기록을 분리한다. 빈 양식으로 실제 승인이나 검증을 대신하지 않는다.
- 기존 Field Gate 및 평가 계약을 유지한다. AWS attach 결과가 없으므로 수집기 구현·실행은 보류한다.

### 3.10. v0.7 API 상세 참조 무결성 안정화

- 일부 상세 route가 repository에서 반환한 레코드의 식별자를 요청 경로와 비교하지 않는 점을 확인했다. 실제 DB 오조회가 발생했다는 뜻은 아니다.
- Event/Detection/Incident 상세와 Detection/Incident display, Timeline/Attack Path의 Incident 및 Path 식별자를 조회 직후 검사한다. 기존 Event display/Evidence 검사를 공통 helper로 통일하고 기존 오류 문구를 보존한다. 불일치 시 고정 500 오류와 기존 no-store 정책을 사용하며 관련 조회·원문 반환을 차단한다.
- 가짜 repository의 잘못된 레코드를 이용한 회귀 테스트 3개(9개 요청 경로/상황)를 추가했다. 실제 CI 결과는 신규 head에서 확인한다. 인증·인가, 목록의 의미적 검증, 일반 서버 예외, 실제 DB 무결성 전수 검증은 별개다.

### 3.11. v0.7 API 입력 및 예외 처리 안정화

- Event/Detection/Incident 목록의 offset에 공통 상한(2,147,483,647)을 적용한다. 음수·상한 초과 요청은 목록 Repository 메서드 실행 전에 422로 거부하며 정상 요청 계약을 유지한다.
- 응답 시작 전 예상하지 못한 v1 API 내부 오류와 응답 모델 검증 실패에 일반화한 JSON 500 및 no-store 헤더를 제공한다. 기존 HTTPException 및 요청 검증 오류 처리는 유지한다. 내부 예외는 서버 진단용으로 재전파된다.
- 주입 Repository를 이용한 offset 경계/호출 여부, 내부 예외, 응답 모델 오류 회귀 테스트 3개를 추가하고 API 계약 문서를 갱신한다. 실제 DB 부하 제한, 서버 로그 정제, 인증 및 reverse proxy 검증은 별개다.

### 3.12. v0.7 Kali / AWS 현장 환경 재점검

- 2026-11-30 KST 08:22 기준 작업자 터미널 출력으로 Kali 및 AWS 환경을 재확인했다. Kali kernel 7.2.15+kali-amd64, Python 3.14.8, Git 2.53.0, Docker 28.5.2, Compose 2.40.3, Tailscale 1.94.1 설치를 확인했다. Git 명령은 홈 디렉터리에서 실행되어 저장소 외부 오류가 발생했으며 실제 작업 트리와 HEAD는 미확인이다.
- AWS kernel 7.0.0-1014-aws, Etc/UTC, NTPSynchronized=yes, docker/nginx/suricata/auditd/tailscaled 5개 서비스 active. 디스크 가용 21G(28% 사용), 메모리 가용 957MiB, swap 사용 142MiB. bpftrace 0.25.0, bpftool 7.7.0/libbpf 1.7 설치 확인. 기존 SSH 접속 성공.
- UTC 출력은 Kali 2026-11-29 23:22:37Z, AWS 23:22:59Z로 순차 실행된 값이다. 두 출력의 차이는 시계 오차 측정값이 아니다. 실제 clock alignment, auditd 손실 및 센서 원본 수집 상태, eBPF attach는 별도 확인한다.
- Kali 시스템 Python은 기존 CI의 Python 3.11 계열과 다르므로 무단 시스템 변경 없이 격리 실행 환경을 검토한다. 현재 AWS의 제한된 메모리를 고려하여 빌드 및 분석은 Kali에서 수행하는 방향으로 검토한다. 실제 패키지 설치, 서버 설정 변경, 수집기 실행, 실험 트래픽 발생 또는 DB 쓰기는 아직 하지 않았다.

### 3.13. v0.7 AWS 센서 및 eBPF 기본 Attach 검증

- 2026-11-30 KST 08:31경 작업자 터미널 출력 확인. auditd enabled=1, failure=1, backlog_limit=8192, lost=0, backlog=0. 기존 승인 계정의 sudo 조회는 인증 재시도 후 성공했다. 수치는 조회 시점 기준이며 전체 Run 손실을 보장하지 않는다.
- Nginx Access Log 136 bytes (마지막 수정 2026-11-29 09:31:24Z), Suricata EVE JSON 89,247,642 bytes (23:31:12Z), auditd RAW Log 7,851,149 bytes (23:31:18Z). 세 파일의 존재·메타데이터 확인. Nginx의 최근 요청 대응 및 회전 상태, 실제 HTTP/Flow/Host 레코드 대응은 미확인.
- 기존 제한적 bpftrace 0.25 dry-run 계획(sched_process_exec, pid == 0, 집계만, 20초 timeout)을 작업자가 실행했다. 제공된 출력은 Exit code 0이며 경고는 보고되지 않았다. 기본 Load/Attach 사전 검증 통과 범위로 기록한다. 실제 benign child exec count, operation-time identity, socket cookie/FD, tuple/NAT 및 clock alignment는 미검증. 별도 승인 기록 자체는 이 출력으로 인증할 수 없다.
- Kali 기존 저장소 디렉터리 발견. Docker context default, 일반 사용자 Docker daemon socket 접근 permission denied. 기존 작업 트리의 브랜치/HEAD 및 Docker daemon 자체 상태는 미확인. 그룹·소켓 권한 변경, 패키지 설치, 서비스 재시작은 수행하지 않았다.
- 후속 작업: 기존 승인 범위 내 고정 benign child exec 집계 확인, Kali 작업 트리 조회 및 Docker 권한 원인 확인. 오류 또는 경고 발생 시 다음 관측으로 진행하지 않는다.

### 3.14. v0.7 benign exec 관측 및 Kali 실행 환경 진단

- AWS 제한적 benign child 테스트는 예상 출력과 일치했다고 작업자가 보고했다(양의 exec count, exit 0, 경고 없음에 해당하는 보고). 원본 stdout은 미제공이며 정확한 count 및 승인 기록을 독립 확인하지 않았다. 기본 exec 관측 범위만 통과로 기록하고 process identity/clock, socket/FD, Flow/NAT 및 독립 Witness는 미검증으로 유지한다.
- Kali 기존 저장소 main HEAD 78b2adf84c5e8c7788bb2386eb0a9d3e7d963380, git status --short 출력 없음. GitHub main과 비교하여 48 commits 뒤, 독자 commit 없음(조회 시점). 최신 기능 후보 #181 20ae3d4는 main과 별개이므로 기존 clone의 checkout을 변경하지 않고 독립 작업 공간을 사용한다.
- Docker daemon active, 소켓 root:docker 및 0660, 현재 사용자 docker 그룹 미가입, sudo docker info OSType=linux. 일반 사용자 접근 오류 원인은 권한으로 확인했다. 권한 변경 또는 재로그인 후 확인은 아직 수행 결과를 받지 않았다. Docker 그룹은 root 상당 권한이므로 개인 환경에서만 명시적으로 선택하며 기존 sudo 사용도 가능하다.
- 다음 단계는 Kali 독립 후보 checkout과 로컬 Docker 환경 확인, 승인된 좁은 Process/Clock 관측 준비다. 실제 DB 쓰기·공격 실행·패키지 설치·서버 변경은 하지 않았다.

### 3.15. v0.7 Local Demo 실행 전 점검

- 작업자 출력 기준 Docker context default, 일반 사용자 컨테이너 조회는 소켓 접근 권한 오류가 지속된다. 18080 포트 조회에서 리스닝 소켓은 표시되지 않았다. Compose config --quiet 종료코드 0으로 설정 검증 성공을 확인했다.
- Docker context의 실제 endpoint 및 기존 동일 이름 스택은 아직 확인하지 못했다. 후보 checkout의 정확한 HEAD도 미보고다. 컨테이너 생성·이미지 빌드·권한 변경 성공·웹 실행은 확인하지 않았다.

### 3.16. v0.7 Kali Local Demo 실행 환경 확보

- 작업자가 개인 Kali 계정에 docker 그룹을 추가하고 newgrp docker를 실행했다. groups 출력에 docker 포함, 일반 사용자 docker info OSType=linux 및 동일 Compose 프로젝트 컨테이너 조회 성공을 확인했다. Docker 소켓의 기존 권한을 완화하거나 서비스를 재시작하지 않았다(보고된 명령 범위). 그룹 가입은 root 상당 권한 부여이며 기존 승인된 개인 개발 환경에서 적용했다.
- 독립 작업 공간 capstone-v07-validation의 HEAD는 #181의 정확한 후보 20ae3d4f0b5834bc4a53e8ecf932940e026f8b55와 일치한다. Docker context default endpoint unix:///var/run/docker.sock 및 동일 프로젝트 컨테이너 없음 확인. 앞선 18080 리스닝 없음과 Compose config 성공 결과를 유지한다. 기존 main checkout은 별개다.
- Local Demo 빌드 및 실행 준비를 완료했다. 실제 컨테이너 생성, healthcheck, API/브라우저 조회 및 결과 검증은 아직 실행 결과를 받지 않았다. 합성 Demo 검증은 실제 Scenario B와 독립 Witness 검증을 대신하지 않는다.

### 3.17. v0.7 Kali Local Demo 컨테이너 실제 기동

- 작업자 `docker compose -f demo/compose.yaml ps` 출력으로 독립 Kali Local Demo의 db, api, web 3개 컨테이너가 모두 Up 및 healthy임을 확인했다. DB/API는 호스트 게시 포트가 표시되지 않았고 web만 127.0.0.1:18080→8080/tcp로 게시되어 있다.
- 검증 후보 #181 20ae3d4의 Compose 계약상 API healthcheck는 내부 통계 응답 total=5를 요구하고 web healthcheck는 Nginx를 통한 통계 API 조회를 요구한다. 따라서 초기 합성 DB 및 API 연동 기동의 간접 근거를 확보했다. 호스트에서 직접 조회한 각 목록·상세·Timeline·Path 값 및 브라우저 화면은 아직 미확인이다.
- 별도 팀 DB 또는 AWS 데이터를 사용하지 않는 합성 Demo다. 실제 RAW 수집, 독립 Witness, 실측 정확도, 운영 인가 및 타 OS 실행은 검증하지 않았다. Docker Compose ps 출력의 범위에서만 기록하며 직접 컨테이너 로그나 브라우저를 열람하지 않았다.

### 3.18. v0.7 Kali 웹 플랫폼 수동 화면 검증

- 작업자 체크리스트 회신: Dashboard Event/Detection/Incident 집계, Detection 목록·상세, Incident 상세, Timeline 시간순 표시, Attack Path 노드·관계, Evidence Metadata 조회의 6개 항목 확인. Rule/Severity 분포 차트와 Correlation Reasons는 미확인(실패로 판정하지 않음).
- #181 exact head의 LocalDashboard 및 DetectionStatisticsCharts 구현에서 두 분포 차트는 Recent Incidents/Detections 다음, Log Source Distribution 앞에 배치된다. LocalIncidentDetail의 Overview 탭에는 Correlation Reasons와 각 Event 참조, 별도 display API의 통제된 설명이 표시되도록 구현되어 있다. 코드 확인은 실제 화면 표시 성공을 의미하지 않는다.
- API 수치 원본 출력, 화면 캡처 및 Sample/Local 모드의 독립 확인은 미제공이다. 따라서 6/8은 작업자 확인 항목 수이며 전체 기능 성공률이나 탐지 정확도가 아니다. 두 미확인 UI와 정량 API 계약 확인 후 합성 로컬 검증을 마무리한다.

### 3.19. v0.7 Kali 웹 플랫폼 수동 검증 완료

- 작업자가 후속 화면 확인에서 Detection Rule/Severity Distribution 및 Correlation Reasons가 모두 존재함을 확인했다. 이전 체크리스트 6개와 합하여 8/8 화면 확인 항목을 충족했다.
- 개인 Kali의 독립 Compose 환경에서 실제 기동 및 주요 UI 표시를 작업자 보고로 검증했다. 차트별 정확한 수치, 필터 이동, Reason별 참조 정합성과 정량 API 출력은 아직 별도 확인하지 않았다. 화면 존재 확인을 전체 기능 회귀, 실측 정확도 또는 독립 Witness 검증으로 확대 해석하지 않는다.
- 후속 검증: 호스트 API 응답의 정량 계약 확인 및 AWS Process Identity/Clock 관측. 기존 합성 Demo는 실제 팀 DB와 분리한다.

### 3.20. v0.7 AWS 단기 Clock 및 exec timestamp 관측

- 작업자 AWS Python 측정: CLOCK_MONOTONIC 앞뒤 샘플로 CLOCK_REALTIME 측정 시점을 bracket, 20회(0.1초 간격). UTC−monotonic midpoint offset spread 0.001111ms(1,111ns), 최대 sampling width 0.004451ms(4,451ns), 잠정 100ms 기준 충족. 약 2초간의 사용자 공간 단기 측정이며 절대 UTC 정확도, 장시간 drift, audit/EVE 대응 또는 kernel clock 변환 검증을 의미하지 않는다.
- 기존 Lab의 제한된 benign child exec tracepoint에서 bpftrace 0.25 `nsecs(monotonic)` 출력 확보. Attached 1 probe, 양의 monotonic timestamp 1건, exec_count=1, exit=0, 제공 출력상 경고 없음. 실제 raw timestamp 값은 공유 문서에 복제하지 않는다. 이전 작업자 보고보다 구체적인 실행 출력이 확보되었다.
- 두 테스트는 별개로 실행되어 실제 kernel timestamp와 같은 실행 구간의 wall/monotonic calibration을 대조하지 않았다. Process Identity 전체, standalone witness_preflight 출력, PID/namespace/start ticks의 operation-time 관측, audit serial 독립 대응, socket/FD 및 NAT/Flow는 미확인. 기존 100ms/250ms 정책을 변경하지 않는다.

### 3.21. v0.7 AWS standalone Witness Preflight 실측

- 작업자가 Kali의 독립 검증용 checkout에서 기존 `witness_preflight.py`를 SSH를 통해 AWS의 일반 사용자 Python으로 실행했다. 실제 JSON 결과 schema_version=1.0, status=inspection_completed, effective_root=false. Boot ID 및 self start ticks valid, self PID/network namespace available, kernel BTF present, monotonic clock nondecreasing=true.
- 도구 PATH 확인 7/8: auditctl, bpftool, bpftrace, docker, nsenter, perf, ss 존재; conntrack은 PATH에서 미발견, proc conntrack table not_found. 커널 conntrack 기능 부재를 의미하지 않는다.
- effective capability 상태 valid, 조회 대상 BPF/NET_ADMIN/PERFMON/SYS_ADMIN/SYS_PTRACE 모두 false. tracefs 및 debugfs 각 13개 고정 tracepoint 형식 조회 모두 permission_denied. 일반 사용자 권한의 메타데이터 점검 결과이며 이전 승인된 sudo attach 성공과 모순되지 않는다. 권한 완화 또는 패키지 설치는 필요 여부 확인 전 시행하지 않는다.
- collector_ready, clock_alignment_verified, operation_time_capture_tested, socket_cookie_capture_tested, nat_capture_tested, review_created, database_written 모두 false. standalone inventory의 정상 종료 범위만 검증한다. 대상 행위의 operation-time identity, 동일 실행 구간 kernel/user monotonic 대조 및 독립 증거 수집은 미완료다. 실제 식별자, 계정·SSH 키 경로, 비밀값 및 원본 로그는 공유 기록에 포함하지 않는다.

### 3.22. v0.7 Kernel/User Monotonic 실행 구간 대조

- 작업자는 이전 안내의 제한적 benign child exec 대조 테스트가 예상 출력과 일치했다고 보고했다(exit=0, observed exec events=1, timestamp within execution interval=true에 해당하는 보고). 원본 stdout은 미제공이다. Python monotonic 전후 경계 안에 eBPF nsecs(monotonic) 관측값이 포함된다는 실행 구간 수준의 확인으로 기록한다.
- 이는 단일 실행 구간의 시계 도메인 일관성 점검이며 정확한 변환 오차, UTC 대응, 시계 namespace 전수 확인, audit serial/EVE 대응 또는 독립 clock alignment 검증은 아니다.
- 후속 관측은 별도 Lab 승인 범위 내 고정 benign child exec에서 task_struct 기반 PID/parent/start_boottime/PID namespace level 및 net namespace 필드 접근을 검토한다. 원시 식별값 대신 상태만 보고하며, start_boottime과 /proc start_ticks의 변환 및 동일 대상 비교는 별도다. 실제 field capture 결과는 아직 없다.

### 3.23. v0.7 Process Identity 커널 필드 접근 검증

- 작업자가 제한된 benign child sched_process_exec 테스트의 출력이 예상과 일치했다고 보고했다. tgid/pid 일치, real_parent tgid 양수, start_boottime 양수, host PID namespace level=0, initial PID namespace inode 및 network namespace inode 양수, exec_count=1, exit=0에 해당하는 보고다. 원본 stdout은 미제공이므로 보고 범위의 필드 접근 성공만 기록한다.
- task_struct 기반 operation-time 필드 접근 가능성이 확인되었으나 실제 식별값을 독립적인 동일 대상 /proc 관측과 대조하지 않았다. start_boottime과 start_ticks 사이의 변환, non-initial PID namespace 처리, fork/exit 및 exec lineage, audit serial 대응, socket cookie/FD 및 NAT/Flow는 미확인이다.
- 다음 단계는 고정 benign child의 kernel identity와 동일 프로세스의 사용자 공간 관측을 비교하는 제한적 테스트다. 별도 승인 범위 안에서 수행하며 raw identifiers, 실제 서비스 로그, credentials를 공유 기록에 넣지 않는다. Collector 구현 및 G2 전체 통과는 아직 확정하지 않는다.

### 3.24. v0.7 동일 benign child Process Identity 대조

- 작업자는 고정 /usr/bin/sleep 8의 exec tracepoint와 실행 중 /proc 관측을 비교한 테스트가 예상 출력과 일치했다고 보고했다. 관측 1건, exit=0, PID/PPID/initial PID namespace/PID namespace inode/network namespace inode/time namespace 호환/start ticks 일치 7개, unexpected diagnostics=0 및 identity comparison passed=true에 해당하는 보고다. 원본 stdout 미제공; 단일 호스트 대상 보고 범위로 제한한다.
- start_boottime(ns)에서 SC_CLK_TCK 단위로 변환한 값과 /proc stat starttime의 일치, 같은 time namespace 및 zero boottime offset 조건을 시험했다. 컨테이너/non-initial PID namespace, 전체 fork/exec/exit lifecycle, audit serial 대응, 같은 Run의 UTC 교정 및 EVE 대응은 별도다.
- 다음은 일반 사용자 소유의 연결하지 않은 IPv4 TCP 소켓에서 SO_COOKIE를 이용하여 반복 조회, dup, 원본 close 후 dup 유지, 새 소켓과 FD 재사용을 확인하는 안전한 기준값 테스트다. 아직 실행하지 않았으며 실제 operation-time eBPF cookie/FD 관측은 별도 필요하다. 원본 식별값을 공유하지 않고 네트워크 연결, 서버 설정 변경, 패키지 설치 또는 DB 쓰기를 하지 않는다.

### 3.25. v0.7 SO_COOKIE 기준값 및 FD 재사용 확인

- 작업자는 일반 사용자로 실행한 미연결 IPv4 TCP 소켓의 SO_COOKIE 기준값 테스트에서 모든 조건이 True로 나온 것으로 보고했다. 반복 조회, dup의 다른 FD/동일 cookie, 원본 close 후 복제 FD의 cookie 유지, 새 소켓의 기존 FD 재사용 및 다른 cookie에 해당한다. 원본 stdout 미제공이며 작업자 보고가 다소 잠정적이므로 보고 범위의 기준값 확인으로 기록한다.
- 외부 연결이나 패킷 생성 없이 사용자 공간에서 소켓 cookie의 의미와 FD 재사용을 점검한 단계다. 실제 operation-time eBPF 관측, socket/connect syscall 반환과 FD-cookie 대응, close/dup/exit 경쟁과 손실 검증은 수행하지 않았다.
- 다음은 Lab 승인 범위 내 고정 benign child에 대한 `__sock_gen_cookie` 반환 관측 가능 여부를 확인하고 SO_COOKIE 값과 대조하는 좁은 테스트다. Linux upstream 소스 및 bpftrace 0.25 문서를 참고하되 AWS exact kernel의 BTF/attach 결과는 별도 확인한다. kernel cookie가 지연 생성될 수 있으므로 SO_COOKIE 요청에서의 일치를 socket 생성 시각의 자동 수집 성공으로 간주하지 않는다.

### 3.26. v0.7 Socket Cookie Probe 이름 및 가용성 확인

- AWS 작업자 실제 출력: 축약 fexit:__sock_gen_cookie 및 fexit:vfs_read 조회는 빈 결과. wildcard fexit 조회에서 fexit:vmlinux:__sock_gen_cookie 확인; kprobe 및 kretprobe에서도 __sock_gen_cookie 확인. kallsyms 정확한 이름 검색 결과 2건(주소 미출력). 현재 설치된 bpftrace에서는 확인된 전체 Probe 이름을 사용한다.
- 이는 Probe 목록 및 심볼 확인이며 실제 fexit load/attach, 반환값 관측 또는 FD 대응의 성공은 아니다. 동일 benign child의 SO_COOKIE 최초 조회와 fexit retval을 비교하는 제한적 테스트가 다음 단계다. 기존 소켓 생성 시점 cookie 자동 획득과는 구분한다.
- 패키지 설치, 커널 설정 변경, 권한 완화, 외부 연결 및 DB 쓰기 없음. 신규 fexit 테스트는 아직 실행되지 않았다.

### 3.27. v0.7 Socket Cookie 대조 테스트 실행 오류 및 수정 방향

- 작업자 실제 출력: bpftrace exit=0, kernel/user observations=0/0, match=false, unexpected diagnostics=4, validation=false. Python child에서 SyntaxError: unterminated string literal 발생. 기존 shlex.join으로 전달한 multiline Python -c 명령의 quoting이 bpftrace child command 처리와 맞지 않아 테스트 대상이 실행되지 않은 것으로 판단한다.
- bpftrace 종료코드 0만으로 child 정상 실행 또는 Cookie 반환 관측을 확정할 수 없다. 이번 시도는 테스트 harness 실행 실패이며 Socket Cookie 동등성 검증 결과는 미확인으로 유지한다.
- 수정 방향: root 소유 임시 디렉터리에 고정 benign Python 스크립트를 생성하고 공백/따옴표 없는 파일 경로를 child command로 전달한다. 명시적 완료 marker, 정확한 관측 건수, 양수 Cookie 일치, stderr 및 종료코드를 확인한 후 임시 파일을 정리한다. 실제 식별값은 출력하지 않는다. 수정 테스트 실행 결과는 아직 없다. 기존 서버 설정, 권한, 패키지 및 DB는 변경하지 않는다.

### 3.28. v0.7 Socket Cookie 실제 fexit 반환값 대조 성공

- 수정한 고정 benign Python child 임시 파일 방식으로 AWS 재시험. 작업자 실제 출력 exit=0, Child completed=True, Kernel observations=1, User observations=1, Socket cookie match=True, Unexpected diagnostics=0, Validation passed=True. 앞선 multiline child command quoting 오류가 해소되었다.
- `fexit:vmlinux:__sock_gen_cookie`의 반환값과 동일 미연결 IPv4 TCP 소켓의 SO_COOKIE 조회값을 비교하는 제한된 테스트가 통과했다. 실제 cookie 값은 외부로 출력하지 않았다. 외부 연결이나 팀 DB 쓰기, 서버 설정 변경을 수반하지 않는 시험이다.
- SO_COOKIE 요청 시점의 cookie 관측 검증이며 socket 생성/connect 시점 자동 관측, FD와 cookie의 operation-time 연결, dup/close/reuse 및 경쟁·손실 처리, namespace별 수집, 실제 audit serial/EVE 대응은 미완료다. Collector 전체 readiness는 아직 확정하지 않는다.

### 3.29. v0.7 FD–Cookie 연결용 Tracepoint 필드 확인

- AWS 작업자 실제 출력에서 sys_exit_socket(ret), sys_enter_getsockopt(fd, level, optname, optval, optlen), sys_exit_getsockopt(ret), sys_exit_close(ret) 4개 Tracepoint 형식을 확인했다. 사용자 버퍼 포인터는 읽지 않는다.
- sys_exit_close에는 FD가 없으므로 close lifecycle은 enter/exit 쌍이 추가로 필요하다. 다음 제한적 benign child 시험은 socket 반환 FD와 SO_COOKIE 요청 FD, 같은 TID의 fexit cookie 및 getsockopt 성공 반환을 연결하고 사용자 공간의 FD/cookie와 대조한다. 실제 연결 없는 단일 IPv4 TCP 소켓으로 범위를 제한한다.
- 이번 결과는 형식 조회이며 FD–cookie 연결 실측, close/dup/reuse lifecycle, connect, 경쟁 및 손실 처리, 독립 audit/EVE 대응은 미검증이다. 패키지 설치, 설정 변경 또는 DB 쓰기 없음.

### 3.30. v0.7 FD–Cookie 단일 소켓 연결 검증

- 작업자는 이전에 안내한 제한적 benign child FD–Cookie 대조 테스트 결과가 예상과 일치했다고 보고했다. exit=0, child completed=true, socket/kernel pair/user pair 각 1건, FD match 및 Cookie match=true, single cookie observation=true, getsockopt success=true, unexpected diagnostics=0, validation passed=true에 해당하는 보고다. 원본 stdout은 미제공이다.
- sys_exit_socket의 반환 FD, SO_COOKIE 요청 FD, 같은 TID의 fexit 반환값 및 getsockopt 성공 반환을 사용자 공간 FD/Cookie와 비교한 범위로 기록한다. 미연결 단일 IPv4 TCP 소켓 대상이며 실제 connect 시점 관측이나 socket 생성 시점 cookie 확보를 검증한 것은 아니다.
- 후속 작업은 close 및 dup 계열의 실제 tracepoint 형식을 확인하고 제한된 단일 프로세스에서 성공한 FD 복제, close 및 재사용과 cookie 연결을 비교하는 것이다. 동시성, 상속, close_range/fcntl, 실패 및 손실 처리, 실제 audit/EVE 대응은 별도 검증한다. Collector 전체 readiness는 미완료이며 설정·권한·패키지·DB 변경은 하지 않았다.

### 3.31. v0.7 FD Lifecycle Tracepoint 형식 확인

- AWS 작업자 실제 출력에서 close, dup, dup2, dup3, fcntl, close_range 각 enter/exit 12개 Tracepoint 형식 확인. close fd, dup fildes, dup2/dup3 oldfd/newfd(+flags), fcntl fd/cmd/arg, close_range fd/max_fd/flags 및 공통 exit ret를 확인했다.
- 다음 제한적 테스트는 단일 benign Python child의 미연결 IPv4 TCP 소켓, 명시적 fcntl(F_DUPFD_CLOEXEC), close 및 socket FD 재사용에 한정한다. syscall enter/exit 및 SO_COOKIE fexit 관측을 연결하고 사용자 공간 기록과 대조하여 FD 상태를 재구성한다. 실제 전체 lifecycle 관측은 아직 미실행이다.
- dup2/dup3의 대상 덮어쓰기, close_range flags, 실패/경쟁/상속/손실 및 실제 connect 시점의 cookie는 별도 검증 대상이다. 서버 설정, 패키지, 권한, DB 변경 없음.

### 3.32. v0.7 FD Lifecycle 실측 및 검증 harness 건수 오류

- 작업자 실제 출력: exit=0, kernel/user events=9/9, child completed=true, sequence match=false, duplicated cookie match=true, FD reused=true, new socket cookie differs=true, all tracked FDs released=true, no kernel errors=true, no unexpected diagnostics=true, validation passed=false.
- 테스트 소스의 명시적 행위 순서는 S/Q/D/Q/C/S/Q/C/C 총 9건이다. 기존 harness는 `len(kernel) == len(user) == 10 and kernel == user`를 요구하여 정확한 9건에서도 항상 false가 되는 오류가 있었다. 현재 출력만으로 실제 kernel/user 목록 내용 및 순서의 일치 여부는 알 수 없다.
- 수정은 기대 건수를 9로 변경하고 실제 목록 일치 및 기대 operation 순서를 분리 검증하는 것으로 제한한다. 다른 조건을 완화하지 않는다. 수정 harness 재시험 전에는 전체 lifecycle 통과로 기록하지 않는다. 단일 정상 복제/종료/재사용의 나머지 조건은 작업자 출력상 충족했다.
- dup2/dup3/close_range, 실패·경쟁·상속·손실, 실제 connect 시점 및 audit/EVE 대응은 별도다. 서버 설정/권한/패키지/DB 변경 없음.

### 3.33. v0.7 제한적 FD Lifecycle 수정 재시험 성공

- AWS 작업자 실제 출력: exit=0, kernel/user events=9/9, expected/kernel/user operation order=S Q D Q C S Q C C, child completed=true, expected event count=true, expected operation order=true, kernel/user sequence match=true, duplicated cookie match=true, FD reused=true, new socket cookie differs=true, all tracked FDs released=true, no kernel errors=true, no unexpected diagnostics=true, validation passed=true.
- 기존 harness의 기대 건수 10 오류를 9로 정정하고 건수·순서·전체 관측값 비교를 독립 조건으로 분리한 수정본이 통과했다. eBPF 추적 로직은 변경하지 않았다. 단일 benign child의 미연결 IPv4 TCP 소켓, fcntl(F_DUPFD_CLOEXEC), 정상 close 및 FD 재사용에 한정한 검증이다.
- 다음은 G4의 IPv4 TCP Network Tuple 기본 관측이다. connect enter/exit 및 tcp_v4_connect fexit의 실제 AWS Probe 형식을 확인한 후, 고정 loopback TCP 연결에서 kernel tuple과 사용자 공간 getsockname/getpeername을 비교하는 제한된 시험을 설계한다. NAT/Suricata Flow 연결 및 실제 connect 시점의 cookie 확보는 별도다.
- dup/dup2/dup3 일반화, close_range, 실패·경쟁·상속·손실, 전체 lifecycle, 동일 Run audit serial/UTC/EVE 대응 및 Collector readiness는 미완료다. 서버 설정·패키지·권한·DB 변경 없음.

### 3.34. v0.7 작업 재개 환경 및 Network Tuple Probe 확인

- 2026-11-30 오후 작업 재개 시 작업자 실제 출력: AWS capstone-lab uptime 55일 23시간 40분, kernel 7.0.0-1014-aws, bpftrace v0.25.0, docker/nginx/suricata/auditd/tailscaled 5/5 active, NTPSynchronized=yes, audit enabled=1/lost=0/backlog=0. Kali tailscaled active 및 AWS SSH 접속 확인. AWS 재부팅 정황 없음; Kali 재부팅 이후 재개한 것으로 판단한다. Tailscale 주소와 계정 정보는 기록하지 않는다.
- sys_enter_connect(fd/uservaddr/addrlen), sys_exit_connect(ret), tcp_v4_connect fentry/fexit(sk/uaddr/addr_len/retval 표시), inet_sock_set_state(skaddr/oldstate/newstate/sport/dport/family/protocol/IPv4·IPv6 주소) 5개 Probe 형식 실제 확인.
- 다음 제한적 시험은 고정 benign child 내부의 127.0.0.1 임시 listener 및 단일 IPv4 TCP client를 사용한다. 같은 TID의 connect enter/fexit/exit를 연결하고 fexit의 커널 inet_sock 주소/포트를 사용자 getsockname/getpeername 및 성공 반환과 비교한다. 숫자 byte order는 명시적으로 변환하고 주소/포트 원본은 공유 출력하지 않는다. 기존 서비스 변경 없이 자동 정리한다.
- 아직 신규 tuple 관측은 미실행이다. connect 시점 cookie, 비동기 연결, NAT/Suricata, audit serial/UTC 대응, 전체 G4 및 collector readiness는 미완료다. Kali Local Demo의 재부팅 후 상태는 별도 확인 대상이다.

### 3.35. v0.7 Loopback IPv4 TCP Network Tuple 대조

- 작업자는 앞서 안내한 단일 benign child loopback IPv4 TCP connect 시험이 예상 결과와 일치했다고 보고했다. connect entry/kernel tuple/connect exit/user tuple 각 1건, FD 및 family 일치, kernel/syscall 반환 성공, source/destination IP/port 및 loopback 일치, server peer 일치, pending=0, diagnostics=0, validation=true에 해당하는 보고다. 원본 stdout 미제공.
- 동일 TID connect enter/fexit/exit와 사용자 공간 getsockname/getpeername의 제한적 비교로 기록한다. 실제 connect 시점 cookie, 비동기/경쟁, NAT/Suricata Flow, audit serial/UTC 및 전체 collector는 아직 미검증이다. 외부 접속 또는 설정·DB 변경을 요청하지 않았다.

### 3.36. v0.7 공통 개발 기준 및 역할별 인수 준비

- #181 exact head 20ae3d4 및 main e5ace5e의 전체 Git tree를 대조하여 main 독립 변경 100개가 progress/technical Markdown뿐임을 확인했다. 두 부모 merge abeb740e06b8ad9d5618018977c866f31c4911f1에서 main의 해당 100개 상태 일치, #181 대비 85개 Markdown blob 변경 및 비-Markdown 변경 0개를 확인했다. 중복 기록은 게시된 main 버전으로 선택했으며 기존 후보의 원본 이력은 부모 commit에 보존한다.
- 공통 브랜치 develop/v0.7 생성 후 README, Local Demo 실행 가이드 및 역할별 인수 요청서를 갱신한다. 기능 코드, CI 설정, AWS, 공용 DB는 변경하지 않는다.
- 신규 공통 head CI 및 담당자 공지/작업 시작 승인은 별도다. 기존 #181의 성공 결과를 새 head의 실행 결과로 간주하지 않는다.

### 3.37. v0.7 Connect-time Socket Cookie 및 Network Tuple 대조

- 작업자는 pre-seeded SO_COOKIE 및 사전 조회하지 않은 IPv4 TCP 소켓 각 1개를 동일 benign child의 loopback listener에 연결한 시험에서 예상 결과와 일치했다고 보고했다. 원본 stdout은 미제공이며 사전 조회하지 않은 소켓의 실제 cookie 상태(0 또는 nonzero)는 별도 확인되지 않았다.
- sys_enter_connect / tcp_v4_connect fexit / sys_exit_connect 및 사용자 관측 각 2건, FD·성공 반환·주소/포트·server peer 비교, pre-seeded cookie 동일성, 미사전조회 cookie 일관성(0 또는 사후 SO_COOKIE와 동일), distinct cookies, pending=0, diagnostics=0 및 validation=true에 해당하는 작업자 보고다.
- 해당 시험은 미사전조회 소켓의 connect 시점 cookie가 반드시 nonzero임을 증명하지 않는다. 실제 일반 프로세스의 operation-time 식별, FD 경쟁, 비동기 연결, NAT/Suricata Flow, audit serial/UTC 및 전체 Collector는 미검증이다.
- 사용자 설명서 추가 후 develop/v0.7 073aa2b의 CI 4종 성공을 확인하고 work/v07-detection을 해당 기준으로 fast-forward했다. 본 기록은 담당자 작업 브랜치에만 추가하며 main 및 공통 브랜치에 직접 반영하지 않는다.

### 3.38. v0.7 NAT / Conntrack 환경 사전 점검

- 작업자 실제 출력: AWS kernel 7.0.0-1014-aws. conntrack CLI 미확인(root PATH), nft/iptables/ip/nsenter/tcpdump/bpftrace 사용 가능. nf_conntrack/nf_nat/nf_tables sysfs module 표시 존재, br_netfilter는 표시되지 않음.
- nf_conntrack_count=37, max=1048576, events=2, timestamp=0, acct=0. /proc/net/nf_conntrack 및 /proc/net/ip_conntrack 접근 불가(출력상 Unavailable). conntrack -C는 도구 부재로 건너뜀. docker/suricata/auditd/tailscaled 4/4 active.
- 커널 추적 상태 및 도구 목록의 조회 시점 확인이다. 특정 연결의 원본/응답 tuple, 실제 NAT 변환, conntrack netlink 접근, 센서별 방향 및 Suricata 대응은 아직 검증되지 않았다. br_netfilter 미표시만으로 기능 부재를 확정하지 않는다.
- 설정·패키지·방화벽 변경 없이 다음 관측 경로를 확인한다. 실제 원본 주소/포트, 연결 목록은 공유 기록에 포함하지 않는다.

### 3.39. v0.7 Conntrack Netlink IPv4 조회 검증

- 작업자 실제 출력: IPv4 entries=94, Original tuple entries=94, Reply tuple entries=94, Paired tuple entries=94, Status entries=94, Source NAT entries=2, Destination NAT entries=0. Dump completed=True, interrupted=False, Error=None, Validation passed=True.
- 별도 conntrack CLI 설치 없이 Python AF_NETLINK/NETLINK_NETFILTER의 CT_GET IPv4 dump 요청을 통해 커널 응답과 최상위 Original/Reply tuple 및 status 속성의 존재를 확인했다. NAT 상태 비트는 SNAT 2건, DNAT 0건으로 관측되었다. 연결 목록과 실제 주소·포트는 공개하지 않는다.
- 94건은 해당 조회 시점의 IPv4 dump 결과이며 이전 count=37과 동일 시점·범위가 아니므로 증가 원인을 단정하지 않는다. 내부 tuple 속성의 값·방향·프로토콜 및 실제 NAT 변환의 독립적 비교, conntrack 이벤트 손실 대응, NAT/Suricata 연결 및 전체 Witness Collector는 미검증이다. 상태 비트만으로 특정 프로세스 또는 특정 Docker 연결을 식별하지 않는다.
- 후속 검증은 승인된 격리 환경에서만 수행하며 기존 AWS 방화벽·NAT 규칙 및 공용 DB를 변경하지 않는다. 우선 격리 환경 구성 가능 여부를 확인한다.

### 3.40. v0.7 격리 Network Namespace DNAT Tuple 대조

- 작업자는 별도 loopback-only Network Namespace의 직접 TCP 연결(Control)과 nftables OUTPUT DNAT 목적지 포트 변환 시험에서 모든 조건이 True였다고 보고했다. 원본 stdout은 미제공이다.
- 별도 namespace/loopback-only 확인, 격리 NAT 규칙 설치, 각 시험의 payload 수신·client destination·Original Tuple 유일 일치·reverse Reply Tuple과 server peer/local 대응·NAT status·변환 유무 대조, Control/DNAT 최종 통과에 해당하는 보고다.
- Python ctnetlink nested IPv4/TCP tuple 파싱과 양단 socket 관측의 제한적 대조다. 실제 AWS Docker NAT/Suricata 방향, SNAT, 중복 tuple/zone, 이벤트 손실 및 operation-time Witness 연계는 미검증이다.
- 시험은 unshare 임시 namespace 내부의 loopback 및 nftables 규칙만 사용하도록 구성했다. 기존 host 방화벽·공용 DB 변경은 요청하지 않았다. namespace 해제 및 host 설정 불변의 독립 사후 출력은 미제공이다.

### 3.41. v0.7 격리 Network Namespace SNAT Tuple 대조

- 작업자는 별도 loopback-only Network Namespace의 직접 TCP 연결(Control) 및 nftables POSTROUTING SNAT 출발지 IPv4 주소 변환 시험에서 모든 조건이 True였다고 보고했다. 원본 stdout은 미제공이다.
- 별도 namespace/loopback-only 확인, 격리 SNAT 규칙 설치, 양방향 payload 수신, client source/destination, server observed source, Original Tuple 유일 일치, reverse Reply Tuple과 server peer/local 대응, NAT status 및 출발지 주소 변환 대조, Control/SNAT 최종 통과에 해당하는 보고다.
- 127.0.0.1에서 127.0.0.2로 변환하는 제한적 IPv4 TCP loopback 시험이다. 기존 DNAT 결과와 함께 기본 변환 대조 가능성을 확보했으나 실제 Docker bridge/host namespace, NAT zone, 이벤트 손실·시간 경계·FD 경쟁, eBPF 및 Suricata Flow 연계는 미검증이다. source port 강제 변환 및 IPv6는 시험 범위가 아니다.
- 기존 AWS 방화벽 및 공용 DB 변경은 요청하지 않았다. namespace 해제 및 host 설정 불변의 독립 사후 출력은 미제공이다. 후속 작업은 실제 Docker 네트워크/namespace와 센서 관측 지점의 읽기 전용 inventory부터 진행한다.

### 3.42. v0.7 Docker Network Namespace 및 Suricata 관측 범위 사전 점검

- 작업자 실제 출력: 실행 중인 DVWA(ghcr.io/digininja/dvwa:latest) 및 MariaDB(mariadb:10) 컨테이너 2개. 각각 host와 다른 network namespace, host network mode 아님, bridge network 1개 연결, Internal=False, IPv4 할당 및 예상 bridge 존재. Masquerading 옵션은 명시되지 않음. 두 컨테이너의 namespace가 서로 다른지 또는 동일 bridge를 공유하는지는 이번 출력에서 확인되지 않았다.
- IPv4 forwarding=1, docker/suricata/auditd/nginx 4/4 active. suricatasc iface-list exit=0, count=1, ifaces=[tailscale0], return=OK.
- 현재 Suricata의 보고된 수집 인터페이스는 tailscale0뿐이다. Docker bridge 및 일반 uplink의 직접 관측은 확인되지 않았으며, tailscale0을 경유하지 않는 outbound Flow는 해당 센서로 관측된다고 가정할 수 없다. Masquerading 옵션 미명시 및 forwarding 활성만으로 실제 SNAT 여부를 확정하지 않는다.
- 후속 작업은 DVWA network namespace의 veth peer/bridge 대응 및 route/capture-interface 관계를 읽기 전용으로 확인한다. 서비스·방화벽·Suricata 설정 변경, 외부 접속 및 DB 변경은 하지 않는다. 실제 Docker NAT/eBPF/Suricata Flow의 동일 연결 대조는 미검증이다.

### 3.43. v0.7 DVWA veth / Bridge 및 Forwarding Route 대조

- 작업자는 앞서 제시한 읽기 전용 Docker network path 검증의 예상 결과(veth mapping consistent=True, Bridge mapping consistent=True, Forwarding route identified=True, Egress capture interface matched=False)와 일치했다고 보고했다. 원본 stdout 및 구체적인 egress 인터페이스명은 미제공이다.
- IPv4 예시 목적지 198.51.100.10에 대한 route get 조회이며 실제 패킷 전송은 수행하지 않았다. DVWA veth의 양방향 index 및 bridge membership 확인에 해당하는 보고다. 실제 Scenario B 목적지의 정책 라우팅, NAT 적용, namespace/zone 및 센서별 실제 패킷 수신은 별도 검증 대상이다.
- 이전 실제 출력의 Suricata iface-list=[tailscale0]와 함께 고려할 때 해당 예시 forwarding 경로의 egress 직접 수집은 확인되지 않았다. Lab 담당자와 관측 지점·중복 수집·자원 및 변경/복구 계획을 검토하기 전 기존 Suricata 설정을 변경하지 않는다.
- 후속 검증은 기존 DVWA/MariaDB 서비스 및 host 방화벽을 건드리지 않고, 별도 승인된 격리 경로에서 실제 연결의 namespace/tuple/conntrack 및 독립 패킷 관측을 대조하는 방향으로 진행한다. 전체 Host→Outbound 증거 연결은 미완료다.

### 3.44. v0.7 eBPF Socket / Conntrack 통합 대조

- 2026-12-01 KST 작업자는 별도 loopback-only Network Namespace에서 사전 생성한 SO_COOKIE의 단일 blocking IPv4 TCP 연결에 SNAT를 적용한 eBPF/Conntrack/양단 socket 통합 시험이 성공했다고 보고했다. 원본 stdout은 미제공이다.
- 시험 설계는 sys_enter_connect / tcp_v4_connect fexit / sys_exit_connect 각 1건과 사용자 관측 1건, FD·family·성공 반환·pre-seeded cookie·kernel/client Original Tuple, 양방향 payload, 유일한 conntrack Original Tuple, reverse Reply Tuple과 server 관측, SNAT status 및 출발지 주소 변환, pending map 정리와 진단 오류 부재를 함께 대조한다. 성공은 작업자 보고 범위이며 각 출력값을 독립 확인한 것은 아니다.
- 실제 Docker bridge/host namespace NAT, 사전 생성하지 않은 cookie의 operation-time 확보, FD 경쟁·비동기 연결·다중 연결, conntrack zone 및 이벤트 누락, audit serial/UTC 대응, Suricata Flow, 실제 동일 Run과 전체 Collector는 미검증이다. 임시 namespace 내부 시험이며 기존 AWS 방화벽·Docker·Suricata·공용 DB 설정 변경은 요청하지 않았다.
- 다음은 기존 Witness 계약과 검증된 관측 요소를 대조하여 재사용 가능한 제한적 Collector 구현 범위와 실패 시 보류 조건을 정한다. 실제 Docker/Suricata 관측 범위 검증 및 독립 Ground Truth는 별도 gate로 유지한다.

### 3.45. v0.7 실제 프로젝트 Conntrack 모듈 AWS 검증

- 2026-12-01 KST 작업자 실제 전체 집계 stdout: 정확한 76c5cf1의 transport/decoder Git blob 일치, 별도 loopback-only namespace 확인, 빈 dump 통과, 직접 TCP decoded records=1, SNAT TCP decoded records=2. 각 시험 payload 양방향, transport 정상 완료, Original Tuple 유일 일치 및 양단 tuple, NAT 유형, source address, destination, reply 방향 비교 모두 True. Zone 속성은 두 시험 모두 미존재(None 유지). 최종 Validation passed=True.
- 정확한 76c5cf1 CI 3종 success(Detection 46458495674, Demo 46458495737, PostgreSQL/FastAPI 46458495925). 별도 Quality 실행 조회 없음. 상세 기록은 [Conntrack transport foundation](../../technical/2026-12-01/conntrack-transport-foundation.md).
- 실제 모듈의 격리 IPv4 TCP direct/SNAT snapshot 호환성 검증이다. Docker 실제 경로, namespace/zone 대응, event lifetime/loss, non-TCP 처리, process/socket clock, audit/EVE 및 전체 Collector는 미검증. 원본 tuple은 공개하지 않으며 실제 호스트 사후 상태·정리 확인은 별도다. 전송 모듈 2개는 전용 디렉터리에 유지하도록 안내했다.
- 다음 구현은 명시적 승인 범위의 단일 acquisition과 boot/namespace 및 조회 시각 경계를 결합하고 기존 transport/decoder를 재사용하는 방향이다. snapshot에서 NAT validity interval이나 review를 자동 생성하지 않는다.

### 3.46. v0.7 실제 Conntrack Acquisition 모듈 AWS 검증

- 2026-12-01 KST 작업자 제공 전체 집계 stdout: 정확한 3bef144의 모듈 5/5 Git blob 일치, 별도 loopback-only namespace 확인, 빈 snapshot 0건, 직접 TCP 1건, SNAT TCP 2건. 세 시험에서 Boot/Network/Time namespace, scope 안정성, monotonic 경계/realtime 순서, clock 기준, payload count 및 SHA-256 모두 True.
- 최대 clock sample width / offset spread(ms): Empty 0.001156 / 0.001156, Direct 0.000540 / 0.000540, SNAT 0.000647 / 0.000647. 기존 10ms/100ms 기준 충족. 이는 세 번의 로컬 측정 구간이며 절대 시각 정확도 및 센서 간 시계 대응을 입증하지 않는다.
- Direct/SNAT 양방향 payload, 유일 Original Tuple, 변환 tuple 및 NAT 유형/source 비교 True. 잘못된 scope 거부, UDP payload 교환 성공 및 미지원 UDP 거부 True. 최종 Validation passed=True. 정확한 head CI 3종 success(Detection 46462346128, Demo 46462346202, PostgreSQL/FastAPI 46462346660); 별도 Quality 실행 조회 없음.
- 상세 기록: [Conntrack acquisition foundation](../../technical/2026-12-01/conntrack-acquisition-foundation.md). 실제 Docker NAT, mixed-protocol 수집, event lifetime/loss, operation-time process/socket, audit/EVE same-Run 및 독립 review는 미검증. 원본 식별자/tuple/hash 비공개. 기존 AWS 설정 변경은 요청하지 않았고 사후 정리/상태 확인은 미제공.
- 후속 구현은 mixed-protocol projection과 원본 payload 보존/명시적 제외 기록, 이후 Conntrack event lifecycle 검증이다. snapshot에서 NAT validity interval 또는 review를 생성하지 않는다.

2026-12-05 소급 정리: 아래 §3.47–3.67 상세 이력은 보존하며, 날짜별 탐색은 [12월 1일](../2026-12-01/detection-correlation-conntrack-foundations.md), [12월 2일](../2026-12-02/detection-correlation-witness-collectors.md), [12월 3일](../2026-12-03/shared-witness-integration-validation.md)을 참고한다. 이후 [12월 4일](../2026-12-04/shared-correlation-identity-hardening.md) 및 [12월 5일](../2026-12-05/shared-lab-backend-stabilization.md) 작업은 별도 기록에 남긴다.

### 3.47. v0.7 I0 공통 환경 동기화 및 Detection Phase 12 혼합 프로토콜 구현

- 2026-12-01 KST: 공통 기준 1c32c6b CI 4종 success(46664705729 / 46664705750 / 46664705776 / 46664705944). Detection 기존 078e2a6 CI 3종 success. 공통 조상 073aa2b 기준 역할 변경 10개와 공통 변경 33개 충돌 없음. 두 부모 merge 2ef857b55b02571eca793044f896a22470f1be9e 생성 후 전체 파일 SHA/mode/type의 합집합 일치 확인. 작업 브랜치에만 반영. main 및 다른 담당자 브랜치는 변경하지 않음.
- 동기화 head CI 조회 시점: Ephemeral PostgreSQL to FastAPI Integration 46669862572 in_progress; Detection Correlation Unit and Contract Tests 46669863159 success; Disposable Local Demo 46669862559 success. 별도 Quality workflow는 조회되지 않음.
- Phase 12 구현 커밋 7f1d0740c998c157a0b1d326b5b5824301b67ee5: 새 conntrack_projection.py 및 opt-in acquire_ipv4_mixed_snapshot 추가, 기존 strict API와 transport/decoder 유지. 공통 구조 및 양방향 protocol 일치 검사, TCP decode, non-TCP 원본 위치 및 제외 사유 보존, 전체 payload digest 유지. 손상된 검증 범위의 구조, transport/clock/scope 실패 시 전체 거부. UDP/ICMP의 필수 tuple 필드 폭 검사, 다른 프로토콜은 공통 구조와 알려진 scalar 폭만 검사; non-TCP의 전체 의미적 유효성을 주장하지 않음.
- 신규 합성 테스트 10개 작성(빈/TCP-only/UDP-only/혼재, 순서/중복, ICMP/기타, malformed, 한계, digest, strict 호환 및 acquisition 실패 경계). 정확한 코드/기술 문서 4개를 다시 조회하여 내용 일치 확인. 테스트 실행 결과는 신규 exact-head CI에서 확인해야 함.
- Kali 사용 불가로 AWS mixed protocol 격리 실측은 미실행. 연결 수명, event loss, Collector, 실제 Docker/Same-Run 관측 및 운영 승인 모두 미완료. [상세 기술 문서](../../technical/2026-12-01/conntrack-mixed-projection.md). CI 통과만으로 Phase 12 실측 완료 처리하지 않음.

### 3.48. v0.7 Detection Phase 12 CI 확인 및 Phase 13A 오프라인 Lifecycle 구현

- Phase 12 정확한 head edaa098f2e77e276c33b412bf5caf5817db6e3cd의 Detection 46670419354, Local Demo 46670419372, PostgreSQL/API 46670419384 모두 completed/success. AWS mixed protocol 실측은 여전히 대기.
- Phase 13A 구현 9271833650cf19f2fbb3fd94b87f54d1be6019f5: conntrack_lifecycle.py, 합성 테스트 10개, [기술 문서](../../technical/2026-12-01/conntrack-lifecycle-replay.md). Linux UAPI 및 ctnetlink 커널 소스의 NEW/UPDATE/DESTROY group/type/flags/CTA_ID 정의를 참고했다. 실제 AWS 커널과 수신 group metadata는 미검증.
- 제한된 offline notification replay: 원본 datagram·수신 그룹·monotonic 관측 시각·scope·명시적 loss 상태를 입력으로 사용. 순서/경계/한계/알려진 구조 검증, NEW/DESTROY 인덱스 대응, UPDATE 및 미관측 시작/종료 분리, non-TCP 제외. 중복 NEW, 경쟁 tuple, ID 재사용, zone/tuple 불일치, loss unknown/reported 시 전체 거부. 수신 순서는 실제 커널 이벤트 시각이 아니며 CTA_ID는 socket cookie가 아니다.
- 원본 및 digest를 보존하나 수집 완전성, NAT validity interval, operation-time ownership, review, DB 저장을 확정하지 않는다. 기존 snapshot/decoder/transport/mapping 계약 유지. 새 코드 및 문서 재조회 일치 확인. 신규 exact-head CI 및 실제 실행 결과는 별도 확인.
- Phase 13B는 제한된 listener 및 손실/clock/scope 검증 설계, 이후 승인된 격리 AWS 현장 시험. Kali 이용 불가 상태로 실제 커널 subscription, event loss, startup/dump race, 정리 및 같은 Run 연계는 미실행. main/공통 및 다른 역할 브랜치는 변경하지 않음.

### 3.49. v0.7 Detection Phase 13A CI 확인 및 Phase 13B Notification Listener 구현

- Phase 13A 정확한 head 1aa0dafe9f70f9b72042f38b7c1e601e0f0e31df의 Detection 46672894744, Local Demo 46672894745, PostgreSQL/API 46672895206 모두 completed/success. Phase 12 혼합 프로토콜 AWS 실측은 미실행.
- Phase 13B 구현 659b83a57c65962920ae8aa6c87363132922025e: conntrack_listener.py, mock 기반 테스트 13개, [기술 문서](../../technical/2026-12-02/conntrack-notification-listener.md). Linux Netlink UAPI, recvmsg 커널 소스, netlink(7)을 참고. 실제 AWS 커널 알림 형식·옵션 동작은 미검증.
- 명시적 expected_scope와 최대 30초 receiver window, fresh NETLINK_NETFILTER socket, NEW/UPDATE/DESTROY groups(7), NETLINK_PKTINFO 및 sender group mask 대조. NETLINK_NO_ENOBUFS=0 설정/확인, socket-local receive buffer 요청 256 KiB 및 실제 크기 기록. scope 5개 경계 확인, absolute monotonic deadline, 100ms timeout overshoot 허용, 기존 clock bracket 정책 재사용. 준비 시각은 bind 이후 관측일 뿐 실제 구독 시각이 아님.
- ENOBUFS, pending SO_ERROR, truncation, ancillary 불일치, 시간·scope·크기/개수 제한 및 offline replay 실패 시 전체 거부. 소켓 종료 후 Phase 13A replay 호출. raw datagram 및 digest는 private. 정상 종료의 none_reported는 수신 손실 신호 미관측 의미이지 무손실/완전성 증명이 아님. IPv6 등 미지원 알림은 전체 거부, 구독 자체는 IPv4 필터가 아님. NAT lifetime·ownership·review·DB 미생성.
- mock 테스트 13개 작성 및 원본 3개 재조회 일치. 신규 exact-head CI는 별도 확인. 실제 소켓 실행, AWS 설정 변경, 권한 확대, sysctl 변경, 실험 트래픽 발생은 수행하지 않음. 신규 구독의 kernel event-generation 영향은 별도 현장 승인 필요.
- Phase 13C에서 승인된 격리 환경의 mixed snapshot 및 listener 실측, readiness/동시 benign workload, 이벤트 형식/ID/tuple/그룹/손실·race 및 정리 검증 필요. Kali 이용 불가로 대기. 실제 수명·same-Run 및 Collector 전체 검증 미완료. 다른 역할/공통/main 변경 없음.

### 3.50. v0.7 Detection Phase 13B CI 확인 및 Phase 14A-1 Process Identity 기반 구현

- Phase 13B 정확한 head ec64abf02d0a69e5c148c2f79c8413aaff154777의 Detection 46676107511, Local Demo 46676106592, PostgreSQL/API 46676106521 모두 completed/success. Phase 12/13C 실제 혼합 프로토콜 및 listener AWS 실측은 대기.
- Phase 14A-1 구현 40c0541957678b1428d5c3497d6b8ba591496750 및 후속 보강: process_identity.py, 합성/mock 테스트 14개, [기술 문서](../../technical/2026-12-02/process-identity-foundation.md). 단일 leader exec의 외부 원본 P1 레코드 검증(새 제안 포맷), scope/boot provenance 및 PID/user/net/time namespace 대조, initial PID/user namespace 및 zero time offset 제한, canonical 숫자/시간/손실/크기 경계, start_boottime→start_ticks 변환. 실제 producer와 audit serial/실행 파일 대응은 미구현.
- 자기 자신의 /proc/self/stat, timens_offsets 및 OS identity를 두 번 조회하고 기존 clock bracket과 비교하는 별도 reference 경로 추가. Linux timens_offsets가 time_for_children을 참조하는 점을 고려하여 현재 time namespace와 동등성을 전후 확인. 실제 reference 관측은 operation-time witness가 아니며, supplied reference의 clock bracket 폭/순서도 재검사. PID 단독으로 동일 프로세스라고 판단하지 않음. 원본 보존 및 digest 대조, 일치 여부만 반환하고 authenticity/completeness/operation-time/serial/review 플래그는 False 유지.
- 신규 테스트 14개는 synthetic/mock이며 실제 trace attach 또는 /proc 현장 검증을 수행하지 않음. 기존 process-socket mapping, snapshot/listener, review 및 persistence 계약 변경 없음. 실제 producer/자식 동기화, clock calibration, fork/exec/exit, nonleader, PID/user namespace 변환, socket lifecycle은 후속 작업. Kali 사용 불가로 실제 AWS 실행 및 설정 변경 없음.

### 3.51. v0.7 Detection Phase 14A-1 CI 확인 및 Phase 14A-2 고정 benign exec Producer 구현

- Phase 14A-1 정확한 head ef950c09f51ec22cd03ce013a1a0b569d4b6a194: Detection 46682562908, Local Demo 46682562881, PostgreSQL/API 46682562929 모두 completed/success. Phase 12/13C 실제 AWS 검증은 대기.
- Phase 14A-2 구현 6cad683abd1380f29260b98fdb9455db25b32cf1: process_observation_producer.py, synthetic/mock 테스트 10개, [기술 문서](../../technical/2026-12-02/process-observation-producer.md). bpftrace 0.25 공식 stdlib/CLI와 Linux PID 정의를 참고하여 sched_process_exec에서 pid == cpid 조건, nsecs(monotonic), task TGID/TID/real_parent TGID/cred EUID, thread_pid level 및 level-zero PID namespace, user/net/time namespace inode, start_boottime의 P1 레코드 생성 후보 구현. 커널 구조 및 컴파일/attach 실측은 미수행.
- 고정 /usr/bin/bpftrace 및 /usr/bin/sleep 1 child, wrapper shell=False, 별도 session, 제한 환경, 20초 monotonic budget, stdout 1024 bytes 한계, stderr 전부 거부(-k 진단 활성화), bounded pipe read, tracer exit 0 및 기존 P1 decoder. 실패 시 자신이 시작한 process group에 한정한 cleanup 시도 및 최대 3초 wait, pipe close. 자동 sudo, 임의 PID/command, network, policy change, retry, DB 없음. 실제 child 종료 코드/descendant cleanup은 독립적으로 확인하지 않음.
- 사전/사후 self reference는 operator scope·zero time offset·identity/tick rate의 안정성 검토용이며 실제 child 독립 기준이 아니다. raw P1 및 probe hash 보존. 무손실·operation-time 검증·독립 child identity·audit binding·review를 확정하지 않는다. 새 테스트 10개 작성 및 구현 파일 재조회 일치. 신규 정확한 head CI와 실제 bpftrace 실행은 별도 검증.
- Kali 이용 불가로 실제 추적/권한/설정 변경 없음. 다음은 독립 child reference coordination 및 Socket Lifecycle 기반 병행 개발; 실제 AWS에서는 승인된 환경/바이너리/field shape/diagnostics 및 cleanup부터 검증. 기존 mapping 및 persistence 계약 유지, 공통/main/다른 역할 브랜치는 변경하지 않음.

### 3.52. v0.7 Detection 일괄 개발 — Phase 14A-3 / 14B / 14C 오프라인 기반

- Phase 14A-2 정확한 head e6e72c1704b1bb9db661b5e947da0e4c7d069a9d: Detection 46685190087, PostgreSQL/API 46685190119, Local Demo 46685190219 모두 completed/success.
- 제출 일정 제약에 따라 상호 의존 모듈을 일괄 구현. 06f13fe6b96ba625c5faecd1b4797f2cceaa5ce6 / 358cd0609583ae95f9f62af98f1f735b686a5583 / 788acfd25c1174bd458e0448744aea936e4c2742 / e6f8dfaa848b9bc86053757da64045bcc8161d42. 신규 child_reference.py(독립 self reference binary exchange), socket_identity_replay.py(S1 kernel/U1 user 독립 계약 및 FD generation/cookie/tuple replay), self_socket_reference.py(미연결 benign 자체 FD 9-operation helper), witness_diagnostic.py(원본 재검증 및 child/socket/snapshot/notification 동일 scope 진단 대조). 기술 문서 [Witness foundations batch](../../technical/2026-12-02/witness-foundations-batch.md).
- S1의 operation-time start_boottime와 U1의 독립 proc start_ticks 및 kernel/user CONNECT 반환 필드 분리. FD generation, cookie 공유/폐기/재사용, 성공한 F_DUPFD_CLOEXEC, CLOSE, 동기 IPv4 TCP CONNECT만 좁게 지원. 원본 보존, 수신 순서·시간 한계·손실 assertion·scope·경쟁 검증; 독립 사용자 FD helper는 실제 자체 SO_COOKIE/dup/close 값 수집 구현 후보이나 이번 작업에서 실행하지 않음. 임의 FD/외부 연결/패킷 I/O 없음.
- 통합 진단은 원본 P1/S1/U1/child reference/CT payload/notification replay 재검증, 동일 scope 및 시간 범위, 사용자 reference 이후 순서 및 100ms 잠정 lag, 정확한 single connect, direct/SNAT snapshot 및 NEW/DESTROY 관측 대조. 일치 결과는 관측 진단일 뿐 operation-time ownership/NAT validity/complete capture/actual audit serial/Suricata Flow/review/DB 권한을 부여하지 않음. 실제 cross-namespace Docker NAT 및 일반 lifecycle 지원 아님.
- 합성/mock 테스트 20개 추가. 새 exact-head CI pending; 실제 S1 producer, 실제 U1 connect producer, 독립 child coordination, 동시 listener/snapshot, real AWS Phase 12/13C/14 및 same-Run/independent review 모두 미완료. 시간 제약에 맞추어 다음은 실제 검증에 필요한 좁은 harness와 회귀 검증 우선, 통합 검증 불가 시 기존 합성 Demo 및 별도 부분 실측의 한계 명시. 공통/main/다른 역할 브랜치 및 기존 mapping/API/DB 계약 변경 없음.

### 3.53. v0.8 Detection — Phase 15A 독립 child FD smoke harness

- #184 1a49983 exact-head Detection / PostgreSQL API / Local Demo 세 workflow success 확인. 기존 work/v07-detection 및 Draft 유지.
- 고정 자식 프로세스, private bounded pipe, 10초 I/O deadline, 실패 시 kill/reap, 원본 child reference 및 U1 고정 9-operation identity/time/FD/cookie 검증. CLI 명시적 승인 필요; 원본 출력 또는 저장 없음. 신규 [harness 기술 기록](../../technical/2026-12-02/witness-harness-local-fd.md).
- 테스트 6개 작성. 신규 CI 및 실제 FD smoke 미검증. P1/S1 생산자, 실제 connect, Conntrack 동시 수집, audit/EVE, 실환경 평가 미완료. 기존 mapping/API/DB 및 main/공통/타 역할 변경 없음.

### 3.54. v0.8 Detection — Phase 15A Kali local smoke 실측

- #184 60676cc exact-head [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46690598739), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46690598788), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46690598902) completed/success.
- 2026-12-02 KST operator-supplied terminal output: Kali x86_64 7.2.15+kali-amd64, previously reported Python 3.14.8, bpftrace 0.27.1, bpftool 7.8.0/libbpf 1.8, conntrack 1.4.9. BTF/module BTF/kprobe_multi reported available. Local detached worktree prepared for 60676cc; exact local HEAD not reprinted with smoke output.
- `python3 -m detection_engine.witness_harness --approve-local-fd-smoke`: status local_user_fd_smoke_only, operation_count 9, fd_reused true, kernel_witness_verified false, capture_completeness_verified false, database_written false. Operator-reported real user-space smoke succeeds; raw child records not exported, exit code not separately printed. Not independent kernel evidence or AWS/Scenario B validation.
- Next: existing fixed benign P1 producer actual compatibility smoke on Kali 0.27.1, then independent S1 and coordinated collection. No shared DB/main/AWS modifications. Documentation-only new commit; no new functional test claim.

### 3.55. v0.8 Detection — Phase 15B Kali P1 producer compatibility

- Operator confirmed clean detached 60676cc worktree. Original fixed P1 producer rejected stderr (ProducerError). Separate bounded diagnostic invocation discarded stdout, returned exit code 0 and reported exactly three unnecessary-cast warnings on bpftrace 0.27.1: curtask, nsecs(monotonic), task start_boottime. No P1 raw capture accepted or validated by either invocation.
- Remove only those three redundant casts; preserve child-only predicate, printf fields, strict stderr rejection, deadline, loss/authority policy. Extend existing probe contract test; new exact-head CI and actual Kali rerun pending. Compatibility with earlier bpftrace versions not revalidated. No shared DB/AWS/main changes.

### 3.56. v0.8 Detection — Phase 15B P1 transport framing

- Operator-reported b8a9c33 actual run passed tracer execution and strict stderr checks but failed exact single-line P1 decoding. Bounded diagnostic stdout: 116 bytes, three LF, first line 113 bytes/14 fields/P1 prefix; remaining two lines empty. No identity/time validation success yet.
- Narrow producer framing accepts one LF-terminated P1 record or that record followed by exactly two extra LF. No arbitrary stripping, selection from multiple records or stderr relaxation. Preserve full transport stdout/digest privately alongside decoder bytes/digest; unchanged P1 decoder, limits and authority flags. Two synthetic regression methods added. New exact-head CI and actual Kali rerun pending; no AWS/main/shared DB changes.

### 3.57. v0.8 Detection — Kali P1 및 mixed Conntrack 실측

- 6ed9391 exact-head [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46867356597), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46867356579), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46867356709) completed/success. b8a9c33 세 workflow도 success.
- Operator-reported Kali P1: HEAD 6ed9391, P1_EXEC_CAPTURE_SUCCESS, count 1, tracer exit 0, transport 116 bytes, decoded 114 bytes, trailer 2 bytes. Four authority flags false; raw record not shared. Separate actual P1 and U1 smoke, not same-child witness.
- Mixed snapshot first isolated loopback trial: TCP/UDP transfer success, baseline and payload counts 0, tuple match 0, direct false. Digest/scope true for empty result only. Rerun with namespace-local nftables output ct state rule: baseline 0, TCP/UDP success, CLI TCP 1/UDP 1, payloads 2, TCP 1/UDP exclusion 1, TCP tuple match 1, direct true, payload digest recomputation and scope true. No collector code change. Exact local HEAD not reprinted in mixed output; procedure used 6ed9391 worktree. Counts from CLI and module are sequential, not atomic. No independent digest implementation, UDP tuple validation, NAT lifetime, full Scenario B or AWS claim.
- Operator-reported aggregate stdout only; namespace isolation checked, host post-cleanup not independently reported. Temporary rule confined to disposable namespace per procedure; kernel module autoload possible. Next: bounded notification listener in disposable namespace and explicit deletion diagnostic (not natural lifetime), S1 producer and same-child connect coordination remain pending. No main/shared DB/AWS changes; docs-only batch.

### 3.58. v0.8 Detection — Conntrack notification header compatibility

- Actual Kali listener reached replay but rejected header. Operator diagnostic on 6ed9391 worktree in disposable network namespace: explicit test connection delete exit 0, seven datagrams; NEW 1 type 0x100 flags 0x600, UPDATE 5 type 0x100 flags 0, DESTROY 1 type 0x102 flags 0. All actual sender ports and sequence numbers zero; only DESTROY header port nonzero. No accepted lifecycle pair yet.
- Allow nonzero header port only on DESTROY while keeping actual kernel sender zero, group/flags/sequence/type and identity/loss/limit checks. Preserve raw header in datagram digest; no requester attribution. Synthetic seven-event regression plus negative cases; actual rerun and CI pending. No main/shared DB/AWS changes.

### 3.59. v0.8 Detection — Kali pause / independent U1 connect harness

- Exact d22f0c8 operator local Lifecycle tests: 11/11 OK (0.006s). Exact-head Detection, Local Demo and PostgreSQL/API CI completed/success. Latest detached Kali worktree d22f0c8. Actual corrected Lifecycle replay rerun still pending; prior diagnostic 7 datagrams is not a validated pair.
- Kali unavailable again; user requested offline implementation. Added separate fixed loopback parent listener and independent blocking child U1 SOCKET/COOKIE/CONNECT/CLOSE smoke; parent validates private child identity/frame and independently observed accepted tuple. No kernel P1/S1 synthesis, packet payload, remote target, persistence or authority. Existing nine-op FD harness unchanged. Seven synthetic/mock test methods; actual new CI and local smoke pending.
- Resume: validate corrected Conntrack Lifecycle on Kali first, then local connect smoke at reviewed head, S1 producer and coordinated same-child/Run evidence. This connect smoke does not keep the child connected for a simultaneous snapshot or establish same-child P1, kernel socket ownership, or Scenario B. No main/shared DB/AWS modification.

### 3.60. v0.8 Detection — fixed S1 FD producer candidate

- accfe72 exact-head [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46885989083), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46885988973), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46885988970) completed/success; draft #184 exact head confirmed. U1 connect live smoke pending.
- Added fixed child-only bpftrace P1 + S1 nine-op unconnected FD candidate, bounded transport/replay and five synthetic/mock tests. SO_COOKIE read at syscall exit from return buffer, not independent sk_cookie lookup; operation-time identity from task fields. No CONNECT tracing, arbitrary target, same-child U1, full sensor coverage or ownership authority. Actual compile/attach, tracepoint field names, map/format syntax, timing and raw behavior unverified; exact-head CI pending. Kali unavailable, corrected Lifecycle rerun still pending.
- No main/shared DB/AWS modification. Next field: corrected Lifecycle, U1 loopback smoke, S1 compile/attach and bounded fixed FD smoke, then coordinated same-child reference and CONNECT kernel return/tuple.

### 3.61. v0.8 Detection — fixed S1 TCP connect producer candidate

- ce918b3 exact-head [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46887331620), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46887331809), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46887331634) completed/success. S1 FD live compile/attach pending.
- Separate fixed loopback S1 TCP connect candidate: P1, SOCKET/COOKIE/CLOSE, K1 typed tcp_v4_connect fexit (struct sock cookie/tuple and kernel return), X1 syscall exit identity/return, bounded ordered K1/X1 join to existing S1 replay, independently accepted parent tuple. No fabricated U1 or kernel return. Five synthetic/mock methods; exact-head CI and actual compile/attach pending.
- No arbitrary target, payload, DB or main/shared AWS change. Same-child independent U1, coordinated snapshot/lifecycle and Scenario B still pending. Kali resume at d22f0c8 corrected Lifecycle rerun, then approved U1 and S1 smokes on reviewed head. BTF fields, fexit availability, integer casts, map/printf syntax and actual event order unverified.

### 3.62. v0.8 Detection — same-child P1/S1/U1 connect integration candidate

- 34b0584 exact-head [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46890572741), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46890572907), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46890572629) completed/success. Actual S1 compile/attach and U1 connect remain pending.
- Added fixed same-child connect coordinator reusing existing P1/S1 probe and independent U1 child. Kernel stdout and child-owned exclusive mode-0600 temporary frame in supervisor private directory are distinct. Exact raw re-decode, traced parent/EUID, post-exec independent identity, FD/cookie/tuple/sequence and 100ms observation-lag checks; parent accept tuple. Seven synthetic/mock/private-file tests; exact-head CI and actual field run pending. Normal cleanup only, no authenticated transport or lossless/ownership claim; bpftrace direct-parent assumption must be tested.
- No main/shared DB/AWS change. Kali resume still corrected Lifecycle (d22f0c8), U1 and S1 standalone smokes, then same-child connect. Simultaneous listener readiness and live snapshot while connected remain pending; no full Scenario B.

### 3.63. v0.8 Detection — coordinated loopback witness candidate

- 02495be exact-head [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46895390124), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46895389433), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46895389805) completed/success. Same-child live validation pending.
- Added private readiness/NEW envelope signals, child hold/release marker, coordinated bounded local loopback capture and final existing Witness Diagnostic; parent verifies raw P1/S1/U1 before exact test tuple deletion. Require explicitly approved disposable loopback-only netns, outside scope, empty baseline, one direct TCP entry, snapshot while connected, strict clocks/identity/order and full final replay. Explicit deletion not natural expiry. No automatic namespace/rule setup; no main/shared DB/AWS change. Eight new synthetic/mock/private-file test methods; new CI and actual coordination pending.
- Kali resume corrected Lifecycle, standalone U1/S1, same-child, coordinated candidate. No full Scenario B or NAT/ownership/completeness authority. Actual field run required before review/persistence. Private temp files may remain after abnormal termination; bounded cleanup is not hard real-time.

### 3.64. v0.8 Detection — staged smoke CLI and final field handoff

- 76c8416 exact-head [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46898889177), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46898889202), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46898889232) completed/success. Actual coordinated capture remains pending.
- Added explicit one-stage local smoke CLI (six modes, separate trace approval, aggregate stdout, no automatic chaining/deletion or storage) and five mock/contract test methods. Added v0.8 resume/handoff runbook cross-linked to existing field runbook, preserving historical role Phase 12–16 and G0–G6. Exact latest candidate CI pending. Kali paused at d22f0c8 after 11/11 Lifecycle tests; corrected live replay still pending.
- Existing Scenario B mapping, raw intake, analysis, persistence and evaluation contracts unchanged. No conversion of local diagnostics into audit/EVE witnesses or review flags. Actual same-Run evidence, independent labels, DB/UI and final evaluation remain pending. No main/shared DB/AWS or team branch changes.

### 3.65. 2026-12-03 KST — corrected Conntrack Lifecycle live replay

- Operator-reported actual Kali rerun at exact d22f0c8d3644ed59394b129482b6cbdb8024f14a (detached witness worktree; clean reported; kernel 7.2.15+kali-amd64, Python 3.14.8, bpftrace 0.27.1, conntrack 1.4.9). Isolated namespace, listener ready before workload, TCP transfer successful, snapshot tuple matches 1, explicit delete exit 0, datagrams/observations 7/7, matched NEW/UPDATE/DESTROY 1/5/1, lifecycle pair 1, scope stable, loss_state none_reported. Corrected live replay passes in this limited test; raw evidence not independently inspected. No completeness, natural expiry, NAT validity, ownership, audit binding or Scenario B claim.
- 4002a44 exact-head [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46908004205), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46908004318), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46908004363) completed/success. Next: reviewed exact 4002a44 checkout in existing detached witness worktree, non-root U1 connect, then individually approved S1 FD/connect and same-child field gates. Documentation-only record; no code, main, team branches, AWS or shared DB changes.

### 3.66. 2026-12-03 KST — U1 live success and S1 signed FD compatibility

- Operator-reported exact 4002a44 checkout clean; user-connect CLI status local_diagnostic_smoke_passed, operation_count 4, peer_tuple_match true, all authority/persistence flags false. Local U1 connect gate passed; not same-child kernel verification.
- First actual s1-fd CLI blocked. Bounded diagnostic rerun showed uint64-to-int64 implicit conversion warnings at FD comparisons against first/duplicate/second maps; stderr rejection worked as intended. Explicit signed int64 cast at tracepoint FD assignments and direct FD predicates in both fixed S1 producers to match signed return values and -1 sentinels. Connect producer preventive consistency fix, not independently observed warning. Source-contract assertions extended, strict stderr rejection and replay unchanged. New exact-head CI and actual rerun pending; other tracer failures may remain. No main/team/shared DB/AWS changes.

### 3.67. 2026-12-03 KST — Kali paused at scalar Addrspace diagnostic

- 7098088 unit tests 5/5 (0.006s) operator report; actual s1-fd still blocked. Second diagnostic reports Addrspace mismatch at args.ret, args.level/optname and args.cmd scalar comparisons; truncated stderr, precise cause not verified. No warning bypass or probe edit. A–D minimal comparison dry-run not executed; exact resume command saved in [v0.8 handoff section 7](../../evaluation/v08-detection-resume-and-handoff.md#7-kali-pause-checkpoint--2026-12-03-kst).
- Exact 7098088 Detection, Local Demo and PostgreSQL/API CI succeeded. Field S1/ownership/completeness/NAT/Scenario B still pending. Worktree remains detached at 7098088. Documentation-only checkpoint.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 이전 Frontend 검증 | 담당자 보고 npm test 94건, lint/build 및 Sample·Local 오류 화면 | Passed (보고 범위) |
| #171 통합 후보 검증 | exact head 1aeee85: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46284666221), [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46284666217), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46284666235) | Passed |
| #172 집계 API | exact head 6389e81: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46284910517), [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46284910561), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46284910541) | Passed |
| #173 Dashboard 차트 | exact head c477758: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46285633490), [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46285633717), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46285633443) | Passed |
| #174 목록 필터 | exact head 0fe2c67: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46288175982), [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46288175943), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46288175908) | Passed |
| #175 분석 표시 | exact head 425457b: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46290503537), [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46290503601), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46290503505) | Passed |
| #176 Event/Path 표시 | exact head e89ce16: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46290921592), [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46290921619), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46290921589) | Passed |
| #177 독립 Compose | exact head ddded3e: [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46292775757), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46292775669), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46292775698) | Passed |
| 문서 이동·Index | 79개 원본 경로→새 경로 존재 확인, 기존 215개 Markdown의 일반 링크 대조, Index 51/51 유효 경로 및 상태·단일 링크 확인 | Passed |
| 통합 기록 템플릿·핵심 링크 | 11-23~30 8개 통합 기록 모두 8절; 핵심 12개 문서의 상대 링크 대상 455건 확인 | Passed |
| #178 최신 통합 후보 | exact head 591d52a: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46295140647), [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46295140674), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46295140644), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46295140700); 4 workflows / 7 jobs | Passed |
| #180 API 상세 참조 검사 회귀 | exact head 02d8cda: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46306214196), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46306214175), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46306214273) | Passed |
| #181 API 입력 및 예외 경계 회귀 | exact head 20ae3d4: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46308206236), [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46308206263), [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46308206228), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46308206331) | Passed |
| Kali/AWS 기본 환경 | 11-30 작업자 실제 터미널 출력; AWS 서비스 5/5 active, NTP yes, 도구 설치 확인 | Passed (기본 환경 범위) |
| Kali 작업 환경 | 기존 main 78b2adf clean; 독립 후보 20ae3d4 일치; docker 그룹 적용 및 일반 사용자 OSType=linux | Passed (작업자 출력) |
| AWS auditd 및 원본 파일 | enabled=1, lost=0, backlog=0; Nginx/EVE/auditd 파일 3/3 확인 | Passed (조회 시점·메타데이터 범위) |
| eBPF 기본 dry-run | 작업자 출력 Exit code 0, 경고 미보고 | Passed (기본 Load/Attach 범위) |
| eBPF benign child | 후속 timestamp 포함 실제 작업자 출력: attached 1, exec_count=1, exit=0 | Passed (기본 exec 관측) |
| AWS 단기 Clock | 20회, offset spread 0.001111ms, max width 0.004451ms | Passed (단기 사용자 공간 측정) |
| eBPF Monotonic Timestamp | sched_process_exec / cpid, timestamp 1건 및 exit 0 | Passed (획득 범위) |
| AWS standalone Witness Preflight | 작업자 JSON inspection_completed; self identity/BTF/clock 메타데이터 확인; 일반 권한 tracepoint 접근 제한 | Passed (inventory 범위) |
| Kernel/User Monotonic 실행 구간 | 작업자 보고 예상 출력과 일치; 원본 stdout 미제공 | Passed (보고 범위) |
| Process Identity 커널 필드 | 작업자 보고 예상 출력과 일치; 원본 stdout 미제공 | Passed (필드 접근 보고 범위) |
| 동일 benign child Identity | 작업자 보고 예상 출력과 일치; 7개 조건 및 start_ticks 변환, 원본 stdout 미제공 | Passed (단일 호스트 보고 범위) |
| Process Identity 및 교차 Clock 전체 | 컨테이너/lineage, 동일 Run UTC 변환 및 audit/EVE 대응 미확인 | Not Tested |
| Local Demo 사전 점검 | Compose config exit 0; 이전 18080 리스닝 없음; 동일 프로젝트 컨테이너 없음; 로컬 Docker endpoint 확인 | Passed (실행 준비) |
| Kali Local Demo 실제 기동 | 작업자 Compose ps: db/api/web 3/3 healthy; web loopback 게시 | Passed (기동 및 healthcheck) |
| Kali Local Demo 수동 화면 검증 | 작업자 후속 확인 포함 8/8 항목 화면 확인 | Passed (보고 범위) |
| Kali Local Demo 정량 API 및 세부 동작 | 목록/집계/Reason/Timeline/Path 수치 원본 및 필터·참조 검증 미제공 | Not Tested |
| SO_COOKIE / FD 기준값 | 작업자 잠정 보고 전체 True; 원본 stdout 미제공 | Passed (보고 범위) |
| Socket Cookie Probe 목록 | fexit:vmlinux:__sock_gen_cookie 및 kprobe/kretprobe 확인; kallsyms 이름 2건 | Passed (목록 확인) |
| Socket Cookie 실제 fexit 관측 | 수정 harness 작업자 실제 출력 exit=0, completed=true, kernel/user 1/1, match=true, diagnostics=0 | Passed (SO_COOKIE 조회 시점) |
| FD–Cookie Tracepoint 형식 | 작업자 실제 출력 4/4 확인 | Passed (형식 조회) |
| FD–Cookie 단일 소켓 연결 | 작업자 보고 예상 결과 일치; 원본 stdout 미제공 | Passed (보고 범위) |
| FD Lifecycle Tracepoint 형식 | 작업자 실제 출력 12/12 확인 | Passed (형식 조회) |
| FD Lifecycle 실측 | 수정 harness 실제 출력 9/9, 순서 및 값 일치, 복제/재사용/해제 true, diagnostics=0 | Passed (단일 정상 fcntl/close/reuse 범위) |
| 작업 재개 환경 | AWS uptime/버전/서비스/NTP/audit 상태 및 Kali Tailscale/SSH 실제 출력 | Passed (조회 시점) |
| Network Tuple Probe 형식 | 작업자 실제 출력 5/5 확인 | Passed (형식 조회) |
| Network Tuple 실측 | 작업자 보고 예상 결과 일치; 원본 stdout 미제공 | Passed (단일 loopback 보고 범위) |
| 공통 개발 기준 | 두 부모 merge, main 변경 100개 일치, 비-Markdown 변경 0 | Passed (tree 검증) |
| 공통 head CI / 팀 인수 | 신규 PR CI 및 팀장 공지 필요 | Pending |
| Connect-time Cookie / Tuple | 작업자 보고 예상 결과 일치; 원본 stdout 및 unseeded 상태 미제공 | Passed (제한적 loopback 보고 범위) |
| NAT / Conntrack 사전 점검 | 실제 출력: count=37, CLI 미확인, proc 인터페이스 Unavailable, 관련 모듈 표시 및 서비스 4/4 active | Passed (inventory 범위) |
| Conntrack Netlink IPv4 dump | 실제 출력: Original/Reply/status 94/94, SNAT=2, DNAT=0, 정상 종료 및 오류 없음 | Passed (조회 및 속성 존재 범위) |
| 격리 DNAT Tuple 대조 | 작업자 보고 모든 조건 True; 원본 stdout 미제공 | Passed (직접 TCP 및 목적지 포트 변환 보고 범위) |
| 격리 SNAT Tuple 대조 | 작업자 보고 모든 조건 True; 원본 stdout 미제공 | Passed (직접 TCP 및 출발지 IPv4 주소 변환 보고 범위) |
| 독립 Witness | operation-time identity/clock/socket/Flow 검증 필요 | Not Tested |
| 실제 전체 Scenario B / Local 실측 데이터 | 별도 현장 Run·독립 검토 필요 | Not Tested |

## 5. Deliverables

- [API route 참조 검사](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/backend/app/api/routes.py) · [회귀 테스트](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/backend/tests/test_api.py).

- [실측 Run 및 독립 평가 인수 체크시트](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-field-evaluation-checksheet.md) · [현장 실행서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-field-runbook.md).

- [Technical Record Archive](../../technical/README.md) · [Development Log Index](../README.md)

- [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/demo/README.md) · [Compose](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/demo/compose.yaml) · [Compose CI](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/.github/workflows/local-demo.yml)

- [표시 projection](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/backend/app/api/result_display.py) · [Frontend 코드 검증](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/frontend/src/utils/resultDisplay.js)

- [차트](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/frontend/src/components/DetectionStatisticsCharts.jsx) · [응답 검증 및 Sample 집계](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/frontend/src/utils/detectionStatistics.js)

- [집계 API 구현](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/backend/app/api/routes.py) · [Repository](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/backend/app/repositories/result_repository.py) · [응답 모델](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/backend/app/api/schemas.py)

- [Frontend](https://github.com/psalms5110/2026-fall-semester-capstone/tree/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/frontend) · [팀원 개발 기록](../2026-11-28/frontend-local-data-integration.md)
- [API 계약](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/specs/api-contract.md) · [재현 가이드](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/reproduction-guide.md)

## 6. Issues & Limitations

두 그래프의 구현은 당장 하나의 컴포넌트로 재작성하지 않는다. Local 자유 텍스트·원문 Evidence 표시 허용 범위는 확대하지 않는다. #171~177의 CI 결과는 각 exact head의 검증이다. 문서 이동에서는 기능·설정 파일의 blob 변경이 없음을 확인했고 신규 기능 테스트를 재실행하지 않았다. 일반 Markdown 링크의 파일/디렉터리 대상을 대조했으며 기존부터 해석되지 않은 10개 후보 링크는 이 범위에서 자동 교정하지 않았다. 외부 URL·fragment anchor 및 비-Markdown 내부 참조까지 전수 확인한 것은 아니다. 기존 CI 결과는 실제 현장 검증이나 운영 인가를 대체하지 않는다.

## 7. Next Steps & Dependencies

개인 PC 리허설, Lab 담당자 승인 후 bounded attach 및 benign child 관측, 독립 Witness와 Ground Truth 확보, 최종 통합 및 팀 검토. 실제 전체 Scenario B 검증은 별도. 실제 Lab과 팀 DB는 변경하지 않는다.

## 8. References

- [Frontend 브랜치 작업 기준 #106](https://github.com/psalms5110/2026-fall-semester-capstone/pull/106)
- [기존 Local 그래프 #155](https://github.com/psalms5110/2026-fall-semester-capstone/pull/155)
- [Development Log Index](../README.md)
