# Incident Log Analysis & Attack Trace Platform — 종합 기술 설계서

2026 Fall Semester Capstone Design · Scenario B v0.5

| 구분 | 기준 |
| --- | --- |
| 작성일 | 2026-11-27 (KST) |
| 대상 | 침해사고 로그 분석 및 공격 추적 플랫폼 |
| 검증 기준 | [PR #149](https://github.com/psalms5110/2026-fall-semester-capstone/pull/149), commit `0b4f6701fdafb2b1ff845a5ada7fb5c58389aa7f` |
| 기능 기준 | #148, ee80a5f |
| 검증 상태 | 기준 head CI 3종 성공; 실제 단일 Run / 독립 Witness / 운영 배포 미검증 |
| 문서 성격 | 구현 기준 기술 설명 및 팀 검토용; 배포 승인, 새 요구사항 또는 실측 성능 보고서 아님 |

## 1. 설계 목적과 범위

Nginx, Suricata, auditd가 각기 관측한 HTTP 요청, 네트워크 Flow, 호스트 실행 기록을 공통 Event로 변환한다. 규칙 기반 탐지와 증거에 제한된 연관 분석을 통해 하나의 침해사고 후보(Incident candidate)를 재구성하며, 분석의 근거를 추적할 수 있는 Timeline 및 Attack Path를 제공한다. Enterprise SIEM 전체 기능, 일반화된 SQL Injection 분류, 실시간 자동 공격 차단, 인과관계 확정, LLM 기반 판정은 이 검증 범위에 포함하지 않는다.

설계 원칙: 관측과 판단 분리, 누락과 음성 결과 분리, 모호한 연결의 기각, 재현 가능한 분석, 비공개 증거의 최소 노출. Scenario B는 Recon → Web → Host → Outbound의 네 단계를 대상으로 한다. 각 단계의 관측이 존재한다는 사실만으로 침해 성공을 확정하지 않는다.

## 2. 전체 아키텍처와 신뢰 경계

```mermaid
flowchart TD
  subgraph LAB["승인된 Lab — 실제 수집 별도 검증"]
    N[Nginx Access Log]
    S[Suricata EVE JSON]
    A[auditd RAW / ENRICHED]
    W[독립 Witness 수집 목표 - 미완료]
  end
  N --> P[RAW preparation / parser]
  S --> P
  A --> P
  P --> E[Common Event v0.1.0]
  E --> D[DET-001 to DET-004]
  A --> M[Process / Socket / Flow Mapping]
  S --> M
  W -. 독립 관측 자료 필요 .-> M
  E --> M
  M --> V[Mapping Preview]
  V --> R[별도 검토 / 승인]
  D --> C[Evidence-gated Correlation]
  R --> C
  E --> C
  C --> I[Incident candidate / diagnostics]
  I --> Q[Replay and private receipt]
  Q --> G{Complete candidate and storage approval}
  G -->|Yes| DB[(PostgreSQL)]
  G -->|No| H[보류 / private diagnostics]
  DB --> API[FastAPI read API]
  API --> UI[React local preview]
  Q --> EV[Independent labels / evaluation]
```

위 도식은 선택적 Mapping 경로를 중심으로 한 논리 구조이다. 실제 구현에는 독립 검토 자료를 직접 입력하는 기존 일반 RAW/Workflow 경로도 존재한다. Mapping 경로가 모든 저장 진입점에 강제되는 것은 아니다. 분석은 CLI 또는 Python API 호출로 실행되며, 웹 화면이 실시간 수집·공격 실행을 수행하는 구조가 아니다. Lab은 AWS EC2 및 사설 Tailscale, Nginx reverse proxy와 의도적으로 취약한 DVWA를 사용하는 통제된 실습 환경이며 제품 Frontend와 분리된다.

## 3. 수집, 정규화 및 시간 정책

| 소스 | 관측 대상 | 정규화 및 제한 |
| --- | --- | --- |
| Nginx | HTTP access | Method, URI, Status, Client IP 등 기록된 값; 미관측 body를 추정하지 않음 |
| Suricata | Flow / HTTP 등 지원 EVE 레코드 | Flow ID와 Event ID 구별; 보고 시각과 실제 Flow interval 구분 |
| auditd | 지원된 실행 기록 | RAW/ENRICHED 입력 호환; 기본 Common Event는 성공 여부 등의 관측값, 별도 socket 증거 파서는 지원 ABI exec/socket/connect 분석 |

Common Event v0.1.0은 event_id, UTC timestamp, source_type, event_category/action, host/user/process, 네트워크 endpoint, HTTP 요약, source_fields, raw_ref, 정제 raw_event로 구성된다. 관측하지 못한 값은 null로 유지한다. raw_ref는 source_id와 record_locator를 연결하며 원본 전체를 대신하지 않는다. 실제 Flow action은 flow를 사용한다. Event에는 Detection의 Severity 또는 공격 성공 결론을 자동 부여하지 않는다.

RAW preparation은 세 파일과 서로 다른 source_id를 요구하고 전후 SHA-256 및 정규화 목록의 canonical digest를 기록한다. 스키마/파싱 오류를 음성 결과로 처리하지 않는다. 지원하지 않는 audit 기록은 별도 집계한다. 원본은 Git 외부에서 보존하며 정제된 raw_event와 byte-level 원본을 구별한다.

시간 정책은 아래와 같다. Run window를 [a,b], 승인된 수집 종료 시각을 c, Flow 시작/종료/보고 시각을 s,e,r로 정의한다.

$$
a\le s\le e\le b,\qquad e\le r\le c,\qquad c\ge b
$$

- Intake v1.1에서 유효한 Flow interval 전체가 Run 내부에 있어야 하고 보고 시각은 capture-end 이내여야 한다. 기본 c=b. 별도 승인된 c만 지연 보고를 허용한다.
- start/end가 모두 없는 legacy Flow와 다른 Event는 기존 normalized timestamp 기준으로 Run 범위를 검사한다. 잘못된 interval은 fallback하지 않는다.
- Host–Outbound correlation은 유효한 Flow 시작 시각을 활용하고 보고 지연을 별도로 기록한다. DET-001과 기존 Timeline의 Event timestamp는 보고 시각을 유지한다.
- 이전 정상 probe에서 약 65.8초 지연이 보고되었지만 일반적인 지연 분포 또는 실측 성능 수치로 해석하지 않는다.

근거: [Common Event 계약](specs/common-event-schema.md), [RAW workflow](../detection-correlation/detection_engine/scenario_b_raw_workflow.py), [Intake](../detection-correlation/detection_engine/scenario_b_lab_intake.py), [Flow 시간 정책](technical/2026-11-27/scenario-b-flow-intake-window.md).

## 4. Detection Engine

모든 규칙은 Normalized Common Event를 입력받는다. DET-001~004 v0.1.0은 각각 명시된 조건을 판정하며 confidence는 null이다. 규칙에 맞지 않는 기록과 수집 범위 누락을 구별한다.

| Rule | 입력과 조건 | 의미와 한계 |
| --- | --- | --- |
| DET-001 | Suricata TCP Flow; (source_id, src, dst)별 서로 다른 destination port와 flow_id, 기본 60초 내 4개 | 포트 fan-out 의심; 실제 scan 성공이나 의도 아님 |
| DET-002 | Nginx/Suricata HTTP GET, DVWA SQLi 실습 경로와 id query에 작은따옴표 관측 | 제한된 실습 heuristic; 일반 SQLi 탐지기 아님, 센서별 중복 관측 가능 |
| DET-003 | auditd 성공한 execve/execveat, 검토된 source/host/non-root EUID, 허용 목록의 셸 실행 경로 | 의심 셸 실행, 요청과 인과관계 아님 |
| DET-004 | Suricata network flow, 검토된 source_id, 방향 IP, protocol, 목적지 port, 유효한 Flow ID | 관심 목적지 Flow 관측; 연결 성공·유출 아님 |

### 4.1 DET-001 알고리즘

동일 구획의 레코드를 (timestamp,event_id) 순으로 정렬한다. 시작 위치마다 window를 순회하면서 이미 선택한 포트 또는 Flow ID를 제외하고 최소 개수의 서로 다른 관측을 선택한다. 조건에 도달하면 해당 선택 구간 이후부터 다시 탐색하며, 실패하면 시작점을 한 칸 이동한다.

$$
K=(source\_id,src,dst),\quad
|P_{\mathrm{selected}}|\ge 4,\quad
|F_{\mathrm{selected}}|=|P_{\mathrm{selected}}|,\quad
t_{\mathrm{last}}-t_{\mathrm{first}}\le 60s
$$

기본 threshold/window에 대한 설명이며 함수는 범위 내 설정값도 받는다. 그룹별 정렬 비용은 최대 O(n log n); window 재탐색을 포함한 전체 알고리즘은 밀집된 미충족 입력에서 O(n²) 최악 경로가 가능하다. 실측 처리율이나 일정 시간 보장은 주장하지 않는다.

### 4.2 식별자와 반복 실행

DET-002/003/004는 rule_id, rule_version, event_id를 JSON 배열로 인코딩하고 SHA-256을 적용해 det_ 접두어 ID를 만든다. DET-001은 선택된 복수 관측을 기반으로 별도 ID를 생성한다. 고유 식별자와 detected_at(분석 시각)는 별개이며, replay는 원 분석 시각을 사용한다.

근거: [DET-001](../detection-correlation/detection_engine/recon.py), [DET-002](../detection-correlation/detection_engine/rules.py), [DET-003](../detection-correlation/detection_engine/host.py), [DET-004](../detection-correlation/detection_engine/outbound.py).

## 5. Correlation Engine 및 Incident 조합

동일 reviewed Run의 Event membership과 Detection을 재검증한다. 단계별 후보를 생성하되 후보 수 또는 인접 anchor가 모호하면 전체 Incident를 보류한다.

| Stage | 기본 시간 조건 | 추가 근거 |
| --- | --- | --- |
| CORR-RECON-WEB | 0 ≤ web_time − recon_end ≤ 1800초 | 동일 출발지/목적지, 승인 Run, 양쪽 후보의 유일성 |
| CORR-WEB-HOST | 0 < host_time − web_time ≤ 60초 | 별도 검토된 request-process association 및 Event fingerprint |
| CORR-HOST-OUTBOUND | 0 < flow_time − host_time ≤ 60초 | 별도 검토된 process/socket/flow association, endpoint, 경쟁 후보 검사 |

Flow time은 유효한 interval이 있는 경우 start, legacy는 보고 시각이다. 시간 근접성이나 동일 IP만으로 Web–Host/Host–Outbound를 승인하지 않는다.

세 단계의 emitted candidate 집합을 R,W,H, 각 단계 양끝의 Event/Detection anchor 쌍을 u,v라 할 때:

$$
|R|=|W|=|H|=1\ \land\ v(R_1)=u(W_1)\ \land\ v(W_1)=u(H_1)
$$

```mermaid
flowchart LR
  R[Recon] -. inferred R .-> W[Web]
  W -. inferred W .-> H[Host]
  H -. inferred H .-> O[Outbound]
  R --> X[Exact Event and Detection anchors]
  W --> X
  H --> X
  O --> X
  X --> Q{All three stages unique and connected}
  Q -->|Yes| I[Candidate incident]
  Q -->|No| B[No complete candidate]
```

조합 성공 시 정확한 Event/Detection membership과 Reason ID를 이용해 Incident ID를 결정한다. Incident status=candidate, severity/confidence=null로 유지한다. optional HTTP pair가 별도로 검토되어 포함될 수 있으므로 모든 후보의 Event 수가 일정하다고 가정하지 않는다. no_complete_candidate는 해당 입력의 완전 후보가 없음이지 침해 없음이 아니다. 잘못된 입력은 별도 오류이다. Diagnostics는 no_emitted_candidate, multiple_emitted_candidates, disconnected_anchor를 구분하되 관측 누락의 근본 원인을 단정하지 않는다.

근거: [Recon–Web](../detection-correlation/detection_engine/recon_web.py), [Web–Host](../detection-correlation/detection_engine/web_host.py), [Host–Outbound](../detection-correlation/detection_engine/host_outbound.py), [Scenario B](../detection-correlation/detection_engine/scenario_b.py).

## 6. Independent Witness Mapping

선택적 강화 경로는 독립 관측 자료와 원본 audit/Flow의 일치성을 재검증한다. 수집기 자체는 아직 실측 검증·구현 완료되지 않았다. 이전 별개 probe를 하나의 Run으로 합치거나 필요한 witness 필드를 임의로 채우지 않는다.

```mermaid
flowchart TD
  A[audit RAW group by serial] --> B[Complete supported syscall observations]
  W[Externally reviewed operation-time witnesses] --> P[Process and Socket comparison]
  B --> P
  P --> T[Socket tuple comparison]
  N[Reviewed NAT original / reply interval] --> T
  F[Suricata EVE flow] --> T
  T --> M{Mapping mode}
  M -->|same process| S[Shell exec anchor]
  M -->|direct child| L[Parent and creation witness]
  L --> S
  S --> V[Exact Event mapping preview]
  V --> R[Independent review and approval]
  R --> C[Existing correlation gates]
```

### 6.1 Process / Socket identity

Process key는 boot ID, PID namespace, PID, start ticks를 결합하며, socket key는 boot ID, network namespace, socket cookie를 결합한다. 같은 lifetime에서 정확히 하나의 지원된 성공 exec, socket, connect 후보를 요구하고 EUID/ABI/exe/PPID/FD 등 일치 여부와 순서, 경쟁 호출을 확인한다. connect 반환값은 성공 또는 EINPROGRESS만 후보가 될 수 있으며 후자는 연결 성공을 증명하지 않는다. 전체 exec→connect window는 60초 이내이다.

audit parser는 불완전 그룹의 원인을 단정하지 않고 별도 진단한다. 엄격한 Mapping 경로는 불완전 그룹을 모두 거부한다. 완전한 실패 connect는 경쟁 호출로 집계하되 후보로 채택하지 않는다.

### 6.2 Socket / Flow 및 NAT

지원 경로는 IPv4 TCP, exact directional 5-tuple, 지정 interface, 유효한 Flow interval이다. 독립 socket tuple의 관측 시각 및 Flow start는 audit connect 기준 각각 ±2초 이내여야 한다.

$$
T=(srcIP,srcPort,dstIP,dstPort,TCP)
$$

직접 경로는 socket tuple과 sensor tuple 일치. Source NAT는 reviewed original tuple과 socket tuple이 같고, reply tuple을 역방향으로 바꾼 값이 sensor tuple과 일치해야 한다. 변환은 출발지 변경만 허용하며 NAT validity interval이 socket 관측과 전체 Flow interval을 포함해야 한다. 경쟁 tuple/Flow는 후보 보류. DNAT, IPv6, UDP 및 다단 NAT를 이 강화 경로의 지원 기능으로 주장하지 않는다. DET-004의 기본 UDP 지원과 별개이다.

### 6.3 Direct Child

부모의 성공 exec와 자식의 exec/socket/connect lifetime을 구분하고 독립 creation witness, 동일 boot/PID/network namespace, PPID 및 start ticks, 시간 순서, 경쟁 자식 여부를 검증한다. 실제 자식이 socket을 소유하더라도 DET-003 조건을 충족한 부모 셸을 Host 근거로 선택하는 좁은 경로이다. 다단 lineage, 상속 FD, reparenting, namespace 전환은 지원 범위 밖이다.

### 6.4 Clock Consistency

동일 boot의 관측 쌍 (W_i,M_i)에 대해 UTC nanoseconds와 monotonic nanoseconds의 차이를 계산한다.

$$
O_i=W_i-M_i,\qquad \Delta O=\max_i O_i-\min_i O_i
$$

Witness UTC 대비 monotonic 편차 ≤100ms, audit UTC 대비 witness monotonic 편차 ≤250ms를 요구한다. Direct-child creation witness도 100ms envelope에 포함된다. 모든 쌍의 경과 시간 차이를 극값으로 검사하므로 해당 계산은 O(n)이다. 허용치는 잠정 정책이며 실제 clock accuracy 측정값이 아니다. 일정한 시간 offset, 위조, 누락된 관측, clock domain의 실제 동일성, cross-sensor alignment는 이 검사만으로 증명할 수 없다.

근거: [audit socket](../detection-correlation/detection_engine/audit_socket_evidence.py), [process/socket](../detection-correlation/detection_engine/process_socket_mapping.py), [socket/flow](../detection-correlation/detection_engine/socket_flow_mapping.py), [child](../detection-correlation/detection_engine/child_flow_mapping.py), [review bridge](../detection-correlation/detection_engine/mapping_review_bridge.py).

## 7. 재현성 및 실행 인터페이스

Canonical encoding C는 UTF-8, JSON key 정렬, compact separators, non-ASCII 보존, non-finite 거부를 사용한다. h(X)=SHA256(C(X))는 구조화된 snapshot digest이고 RAW byte digest와 구별한다. Event snapshot은 Event ID 정렬 후 digest한다.

$$
C(R_{\mathrm{saved}})=C(F(E,V,t_0)),\qquad
h(E)=h(E_{\mathrm{baseline}})
$$

E는 전체 Event snapshot, V는 별도 review, t₀는 최초 분석 시각, R은 보존 report이다. Replay receipt는 Event/review/report digest 등을 포함한다. 별도로 신뢰할 수 있게 보존한 이전 receipt와 비교해야 출력에 영향을 주지 않는 입력 변경도 확인할 수 있다. 현재 실행에서 새 receipt를 만드는 것만으로 과거 입력의 무결성이나 인증을 증명하지 않는다.

Mapping 경로는 RAW 재정규화, witness digest, preview 전체 canonical 비교, 승인된 Run/Event membership과 정확한 reviewed pair set을 재검증하며 approval의 preview/review digest를 검사한다. 승인 자료는 외부 입력이지 서명 또는 인증서가 아니다. 저장용 wrapper 전체를 재현하고 완전·무차단 후보만 plan/insert/verify에 넘긴다.

| CLI mode | 역할 |
| --- | --- |
| prepare | 비공개 RAW 정규화 |
| preview | Mapping 후보와 blocker 생성 |
| analyze | 별도 review/approval 이후 분석 |
| replay | 보존 wrapper의 정확한 재현 |
| plan | DB 연결 없이 저장 가능성 검사 |
| insert | 승인된 대상 DB에 명시적 신규 저장 + 별도 readback |
| verify | 저장된 Incident/Path/binding 재검증 |

작업 공간은 승인된 POSIX private-run 구조이며 Git 외부, owner-only, no-overwrite 정책을 사용한다. Mapping CLI의 RAW 한도는 파일당 1MiB, JSON 한도 32MiB. 고정 output 파일과 별도 lineage mode를 사용한다. 이 CLI는 실제 Intake의 승인 Run/Capture 확인을 대체하지 않는다. 종료 0 성공, 2 입력/검증 오류, 3 commit 이후 readback 실패, 4 실패/결과 불확실, 5 보류 결과. 자동 재시도 금지.

근거: [replay](../detection-correlation/detection_engine/scenario_b_replay.py), [CLI 계약](technical/2026-11-27/scenario-b-mapping-workflow-cli.md), [mapping persistence](../detection-correlation/detection_engine/mapping_persistence_workflow.py).

## 8. PostgreSQL 모델 및 트랜잭션

```mermaid
erDiagram
  events ||--o{ detection_events : event_id
  detections ||--o{ detection_events : detection_id
  incidents ||--o{ incident_events : incident_id
  events ||--o{ incident_events : event_id
  incidents ||--o{ incident_detections : incident_id
  detections ||--o{ incident_detections : detection_id
  incidents ||--o{ correlation_reasons : incident_id
  correlation_reasons ||--o{ correlation_reason_events : reason_id
  events ||--o{ correlation_reason_events : event_id
  incidents ||--o| incident_attack_paths : incident_id
  incident_attack_paths ||--o| scenario_b_reason_bindings : incident_id
  events {
    string event_id PK
    timestamptz timestamp
    jsonb raw_ref
    jsonb raw_event
    jsonb source_fields
  }
  detections {
    string detection_id PK
    string rule_id
    jsonb matched_fields
  }
  incidents {
    string incident_id PK
    string status
    timestamptz start_time
    timestamptz end_time
  }
  correlation_reasons {
    string reason_id PK
    string incident_id FK
    text description
  }
  incident_attack_paths {
    string incident_id PK,FK
    jsonb nodes
    jsonb edges
  }
  scenario_b_reason_bindings {
    string incident_id PK,FK
    string policy
    string binding_sha256
    jsonb binding
  }
```

ERD는 실제 Foreign Key 방향 및 10개 테이블 관계를 표현한 요약이며 전체 DDL은 아니다. 교차 참조 테이블은 두 FK의 복합 PK를 사용한다. 일반 Event/Detection/Incident는 관계형 구조로, 소스별 필드 및 graph/binding은 JSONB로 저장한다. Timeline은 Incident의 Event 참조에서 UTC 순서로 조회하며 별도 Timeline 테이블이 아니다. private binding은 공개 API로 투영하지 않는다. Mapping witness 전체를 DB에 저장하지 않으므로 원본 및 승인 wrapper를 별도로 보존해야 한다.

신규 persistence는 PostgreSQL 단일 READ COMMITTED transaction에서 Event → Detection → Incident/Reason → Path → private binding 순으로 저장한다. 충돌 발생 시 전체 rollback. 별도 명시적 reuse API는 정확하게 동일한 Event/Detection만 재사용하며 신규 Incident 충돌은 거부한다. Mapping CLI는 신규 insert 경로를 사용한다.

$$
\forall T,\ S_T^{rollback}=S_T^{before}
$$

S_T는 테이블 T의 전체 행 multiset이다. 합성 CI에서 마지막 private binding 저장 후 실제 중복 PK 오류를 발생시켜 위 조건과 기존 행 보존을 검증한다. 정상 저장 이후 별도 readback은 Incident/Path/binding을 재검증하지만 모든 DB row의 단일 snapshot 감사와 동일하지 않다. 공용 DB migration/backup/restore는 승인 및 실측 대기이다.

근거: [SQLAlchemy table definitions](../backend/app/repositories/postgres.py), [persistence](../detection-correlation/detection_engine/scenario_b_persistence.py), [통합 회귀](technical/2026-11-27/scenario-b-mapping-integration-regression.md).

## 9. API, Frontend 및 보안 경계

FastAPI read-only v1에서 Event 목록/상세, Detection, Incident, Timeline, Attack Path, Evidence metadata 및 별도 full Evidence를 제공한다. EventView는 raw_ref/raw_event/source_fields를 제외한다. Frontend의 Local API 화면은 mock과 실제 API 사용을 구분하고, Incident detail과 Timeline 및 Path의 observed/inferred 관계를 표시한다.

Attack Path는 G=(V,E) 형태의 저장된 node/edge 구조이다. Observed edge는 직접 관측에 근거하고 Inferred edge는 정확한 Reason 및 Event 참조를 가진다. 그래프 화살표는 공격 성공이나 인과관계 확정이 아니다. 현재 UI는 저장된 관계의 방향과 참조를 관계 목록으로 표시하며, 자유 배치형 그래프 렌더러 구현을 주장하지 않는다.

```mermaid
flowchart LR
  UI[React private local preview] --> API[FastAPI v1]
  API --> O[Event / Detection / Incident / Timeline / Path]
  API --> M[Evidence metadata]
  API --> G{Full Evidence shared token}
  G -->|Valid| E[Redacted evidence and raw ref]
  G -->|Invalid| X[401 or 503]
  O --> DB[(PostgreSQL)]
  M --> DB
  E --> DB
  DB --- P[Private binding - not exposed]
```

Full Evidence 임시 게이트: 설정 토큰과 요청 토큰의 ASCII grammar(32~512자), 단일 Authorization 헤더, Bearer 접두어, constant-time bytes 비교. 설정 오류 503, 인증 실패 401, 불일치 Evidence ID 500. v1 정상 및 처리된 오류는 Cache-Control: no-store. 그 외 조회 API는 현재 사용자 인증 없음. Redaction은 heuristic이며 임의의 free text, URL, matched_fields, graph label의 모든 비밀값 제거를 보장하지 않는다. metadata 내부 조회 최적화, 사용자 인증/RBAC/object scope, 접근 감사, credential lifecycle, TLS/proxy 및 rate limit 정책은 추가 검토가 필요하다. 외부 공개 배포 금지; 폐쇄형 승인 환경에 한정한다.

근거: [API 계약](specs/api-contract.md), [API routes](../backend/app/api/routes.py), [Evidence gate](../backend/app/api/evidence_access.py), [Local Attack Path](../frontend/src/components/LocalAttackPathPanel.jsx), [보안 검토](technical/2026-11-27/scenario-b-api-boundary-hardening.md).

## 10. 평가 설계 및 검증 결과

정답은 예측으로부터 독립적으로 작성한 opportunity label이다. 동일한 대상과 정확한 Event reference membership으로 prediction을 비교한다. 미대응 prediction이 있는 대상의 metric은 보류한다. 분모가 0인 비율은 null로 처리하고, precision/recall이 모두 정의되어 합이 0일 때 F1은 0이다.

$$
Precision={TP\over TP+FP},\qquad Recall={TP\over TP+FN}
$$

$$
F1={2PR\over P+R},\qquad FPR={FP\over FP+TN}
$$

복수 Run(2~100)은 별도 replay-verified bundle을 요구한다. Run ID/Event ID/raw reference/snapshot 중복과 dataset kind 혼합을 거부하며, 각 target의 confusion count 합을 이용한다. 이것만으로 실험 독립성이나 모집단 대표성을 증명하지 않는다. 성능 benchmark도 합성 입력의 실행 비용을 측정하는 별도 기능이며 실시간 SLA 또는 운영 처리량은 미검증이다.

| 검증 구분 | 결과 / 상태 |
| --- | --- |
| 기준 #149 Detection/Contract CI | [성공](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001204445) |
| 기준 #149 Frontend/Backend Quality CI | [성공](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001203480) |
| 기준 #149 disposable PostgreSQL/API/Chromium CI | [성공](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001203472) |
| Same-process 합성 E2E | 8 normalized Events, 4 Detections, Incident 7 Events/4 Detections/3 Reasons; 실제 격리 DB 및 Chromium 검증 |
| Direct-child 합성 E2E | 9 normalized Events, 4 Detections, Incident 7 Events/4 Detections/3 Reasons; 부모 anchor와 lineage rejection 검증 |
| 실제 단일 Run | 미확보; 과거 별개 benign probes/Recon-Web을 결합하지 않음 |
| 독립 실측 labels / 실제 정확도 | 미확보; TP/FP/TN/FN 및 실제 성능 수치 임의 기재 금지 |

합성 수량은 지정 fixture의 값이지 일반적인 사건의 cardinality나 실제 실험 결과가 아니다. CI의 privacy assertions는 선택 필드 검사이며 완전한 보안 감사가 아니다.

근거: [evaluation](../detection-correlation/detection_engine/evaluation.py), [opportunities](../detection-correlation/detection_engine/scenario_b_prediction.py), [multi-run](../detection-correlation/detection_engine/scenario_b_multi_run.py), [direct-child E2E](technical/2026-11-27/scenario-b-direct-child-integration.md).

## 11. 남은 검증 및 팀 인수

| 단계 | 완료 기준 | 현재 |
| --- | --- | --- |
| 구현 및 합성 CI | 정확한 검증 기준 head의 contract/unit/quality/PG/API/Chromium | 기준 #149 성공 |
| Field Witness | Lab 승인, eBPF smoke, operation-time process/socket identity, tuple/NAT, clock 검증 | Kali 미사용으로 보류 |
| Real Scenario B | 동일 실제 Run 원본, 독립 review/label 및 replay | 보류 |
| 팀 DB | 승인된 migration, backup/restore, 권한 및 실제 readback | 미승인 |
| 운영 보안 | 사용자 인증, RBAC, audit, TLS/proxy 검토 | 미완료 |
| 최종 Release | 최신 main 비교, 팀 승인, 실제 검증/시연 범위 결정 | 대기 |

상세 실행과 승인 조건은 [Field runbook](evaluation/scenario-b-field-runbook.md), [RC](scenario-b-v05-release-candidate.md), [Release readiness](release-readiness.md)를 따른다. 설계서는 기준 코드를 설명하며 기존 계약을 변경하지 않는다. 신규 기능 구현, 실제 실험, 배포 또는 main 병합을 의미하지 않는다.

### 후속 성능 분석 (Phase 07-E)

[합성 단계별 성능 기준](technical/2026-11-27/scenario-b-stage-performance-baseline.md)은 밀집 TCP 및 경쟁 Recon-Web 입력, 독립 규칙/연관/분석, 고정 RAW/Mapping 실행 비용을 분리한다. 실제 측정 결과는 신규 CI 확인 후 기록한다. 운영 처리량·실측 정확도와 구분한다.

### 후속 DET-001 최적화 (Phase 07-F, 기준 #149 이후)

[필수 Window cardinality bound](technical/2026-11-27/scenario-b-det001-window-optimization.md)는 #151 실제 합성 baseline에서 확인한 밀집 입력 병목을 대상으로 한다. 기존 설계서의 #149 알고리즘을 기준으로 불가능한 시작점만 제거하며 전체 최악 O(n²)는 유지될 수 있다. 신규 differential/paired CI 결과 대기.

### 후속 Recon-Web 최적화 (Phase 07-F2)

#152 DET-001 [paired 실측](technical/2026-11-27/scenario-b-det001-window-optimization.md): 2048 밀집 단일 포트 336.006→17.877ms, 4포트 반복 39.936→46.111ms. 새 [indexed Recon-Web](technical/2026-11-27/scenario-b-recon-web-index-optimization.md)은 endpoint 그룹·시간 binary search·range prefix degree로 기존 양방향 유일성 의미를 유지한다. 매칭 단계의 O(rw) 조합 저장 제거, 원래 검증 및 detector replay는 유지. 신규 CI 대기, 운영 처리량 미검증.

### DET-001 lazy bound 및 Recon-Web 측정 후속 (Phase 07-F3)

[Recon-Web corrected paired 결과](technical/2026-11-27/scenario-b-recon-web-index-optimization.md) 128×128 경쟁 27.157→13.592ms, 작은 입력 일부 저하. [Lazy bound 설계](technical/2026-11-27/scenario-b-det001-lazy-bound.md)는 기존 greedy 실패 이후에만 suffix bound를 한 번 구성해 양성 입력의 불필요한 사전 검사 비용을 줄이려는 후속 후보. 3자 비교 및 신규 CI 대기. 기존 기준 #149와 실제 검증/운영 한계 유지.

### 후속 그래프 표현 및 성능 검증 (Phase 07-G)

#154 CI 2종, 608 unit tests 성공. [종합 성능 보고서](evaluation/scenario-b-synthetic-performance-summary.md)에는 실제 합성 측정 전체와 성능 저하 사례를 보존. [Attack Path graph](technical/2026-11-27/scenario-b-attack-path-graph.md)는 기준 #149 관계 목록을 유지하면서 safe projection 기반 SVG 방향 그래프를 추가하는 담당자 검토 후보이다. Circular layout은 시각 배치이지 시간 순서가 아니다. 신규 CI/시각 검토 대기. 운영 및 실제 Lab 한계 유지.

### PostgreSQL/API 성능 측정 후속 (Phase 07-G2)

#155 Quality 및 PG/API/Chromium 성공, 실제 저장 그래프 UI 검증 완료. [격리 성능 측정](technical/2026-11-28/scenario-b-db-api-performance.md)은 신규 전용 CI DB에서 1/8/32 합성 Incident, mapping persistence 및 repository/ASGI read 비용·SQL cursor 실행 수를 측정한다. 기존 코드/계약 그대로 유지, 신규 결과 대기. 실제 운영/네트워크 지연 미검증.

### 후속 Batch Loading (Phase 07-G3)

#156 corrected performance job 성공: Detection page100 202회/209.906ms, Incident page100(32개 반환) 226회/170.857ms. [DB/API 실측](technical/2026-11-28/scenario-b-db-api-performance.md). [Batch page 후보](technical/2026-11-28/scenario-b-batch-page-optimization.md)는 부모 페이지 및 자식 참조의 분리된 IN 쿼리와 reason ID chunk를 사용한다. 기존 상세/Timeline/Path/스키마 유지, 새 CI/paired 및 담당자 검토 대기.

### 후속 상세 조회 및 Timeline 최적화 (Phase 07-G4)

#157 [paired 실측](technical/2026-11-28/scenario-b-batch-page-optimization.md) CI 3종 성공, Detection100 129.859→16.580ms 및 Incident32 106.073→19.169ms. [상세/Timeline batch 설계](technical/2026-11-28/scenario-b-batch-detail-optimization.md)는 Reason 참조와 Timeline의 네 필드 projection만 ID 1000개 단위로 조회. Timeline 순서 및 오류 계약 유지(잘못된 ID 명시적 거부 추가), Path 저장 그래프 유지. 신규 CI 및 담당자 검토 대기.

## 12. 통합 검증 기준 (2026-11-28, 역사적 Phase 07-H)

이 문서의 기존 본문은 #149 당시 설계 기준과 후속 변경 이력이다. 현재 검토 대상 기능 기준은 #158 `de23033532d7cc07fbfc69c6f267936d110c4190`이며 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422565) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422618) · [PG/API/Chromium + benchmark](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46025422564) 모두 성공. [상세/Timeline 실측](technical/2026-11-28/scenario-b-batch-detail-optimization.md)과 [종합 검증·인수 보고서](evaluation/scenario-b-consolidated-validation-20261128.md)가 현재 상태를 우선한다. 아래처럼 구분한다: 합성 기능/계약/회귀/성능은 검증됨; 실제 공격 인과관계, witness authenticity, capture completeness, 독립 실측 labels, 팀 DB 운영, production auth/RBAC/TLS 및 승인 미완료. 이전 본문에서 CI 대기라고 기록된 부분은 해당 시점 기록이다. 신규 RC는 문서만 변경하며 기능 기준의 검증 결과를 신규 head 실행으로 간주하지 않는다.

## 13. 최종 Witness 구현 및 통합 검증 (2026-12-07)

기능 기준 main `439b98b`의 소스 트리는 검증 후보 `74615df`와 동일하다. 이 절은 기존 설계를 유지하면서 12월 1~7일에 구현한 독립 관측 경계를 설명한다.

| 관측 계층 | 실제 구현 | 해석 |
| --- | --- | --- |
| Process (P1) | 고정 child exec trace 및 프로세스 식별 | 제한된 exec 관측 |
| Socket (S1) | FD lifecycle 및 cookie, TCP connect replay | 고정 workload의 관측 및 상태 전이 |
| Independent user (U1) | child 자체 참조 및 FD/cookie/tuple 기록 | 별도 입력 채널, 암호학적 인증 아님 |
| Conntrack | IPv4 snapshot 및 bounded NEW/UPDATE/DESTROY replay | 해당 scope의 관측 대응 |
| Coordinator | 연결 유지 중 snapshot, 독립 비교, 승인된 test tuple 삭제 | 격리 loopback direct 관계 진단 |

P1/S1과 U1은 독립적으로 decode한 뒤 의미가 동일한 operation을 대응시킨다. 각 operation의 lag는 `t_user - t_kernel`이며 0~100,000,000 ns 범위에서만 허용된다. 이 상한은 정확도 측정값이 아니다. snapshot은 양쪽 connect 관측 이후, release 및 close 이전에 포함되어야 한다. [Same-child](technical/2026-12-02/same-child-connect.md), [Coordinated](technical/2026-12-02/coordinated-witness.md).

AWS stock bpftrace의 multiline child 실행 오류는 private fixed script로 해결했다. 기존 probe/decoder 및 격리 조건은 변경하지 않았다. Kali 회귀 797/797, AWS 제한 진단 10/10, 수정된 FD/TCP/Same-child/Coordinated 4/4, 최종 통합 PR #194 및 #183 CI 각 5/5. Kali 합성 Local Demo는 실행자가 기대값 일치를 확인했다. [AWS 수정 검증](technical/2026-12-07/aws-witness-child-launch-validation.md) · [최종 개발 기록](progress/2026-12-07/final-witness-and-integration.md).

실제 동일 Run의 request–process–socket–Flow 연결, NAT validity, operation-time identity, lossless capture 및 독립 Ground Truth는 여전히 미검증이다. 실제 Precision/Recall/F1은 산출하지 않는다. 합성 전체 경로와 실제 개별 진단을 분리하여 [최종 검증 기록](project-status-2026-12-07.md)에 기록한다.
