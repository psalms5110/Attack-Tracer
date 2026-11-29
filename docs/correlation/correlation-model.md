# Correlation Model — Phase 5~7 (v0.1 검토안)

## 1. 목적·적용 범위

Detection 역할 가이드의 Phase 5 산출물(`Correlation Model`, 조건 매트릭스, Reason 목록, Confidence 기준)을 현재 코드·공통 계약에 맞춰 정리한다. 개별 탐지, 서로 다른 로그에서의 동일 요청 추정, 서로 다른 공격 단계의 선후 관계를 구분하며, 원본 로그에 없는 인과관계는 확정하지 않는다.

현재 `Common Event`, `Detection Result`, `Incident`의 공식 버전은 모두 `0.1.0`이다. 이 문서는 **설계·검토안**이며 공통 JSON Schema와 Backend DB/API를 변경하지 않는다. 실제 기능별 구현·검증 상태는 `docs/progress/`의 해당 날짜 기록과 PR을 기준으로 확인한다.

## 2. Correlation Condition Matrix

| 관계 | 필요한 Event·Detection | 시간·개체·출처 조건 | Evidence Kind | 구현·검증 상태 |
| --- | --- | --- | --- | --- |
| 동일 HTTP 요청의 이중 관측 후보 | DET-002 1건씩, Nginx HTTP + Suricata HTTP | 기본 ±3초, Method, 정제된 전체 URI, HTTP Status, 출발지 IP 일치, 모호하지 않은 1:1 매칭 | `inferred` | MVP 구현; WEB-001 정제 데이터에서 후보 1건 출력 확인 |
| Network Recon 후보 | Suricata TCP Flow 최소 4 Event, DET-001 | 동일 수집 구획·출발지·목적지, 서로 다른 Flow ID/목적지 포트 4개 이상, 기본 60초 | Detection의 보안적 판단; 공격 확정 아님 | 규칙 구현 및 합성 테스트; RECON-001 원본/정제 Flow 미검증 |
| Recon → Web 단계 연결 후보 | DET-001 + Suricata DET-002 | 외부 검토한 단일 Run 소속, 익명화 IP 매핑·센서 시계 검증, 동일 src/dst, Recon 관측 이후 Web 관측, 기본 1,800초, 유일 대응 | `inferred` | 증거 게이트 합성 테스트; 실제 단일 Run 미확보 |
| Web → Host | Web Event + auditd process Event | 동일 실행/컨테이너·요청→프로세스 귀속의 독립 근거 필요 | 미정 | 연결 규칙 미구현, auditd 실제 인과관계 미검증 |
| Host → Outbound | 프로세스 실행 Event + 네트워크/HTTP Event | 검증된 Process/Flow 관계와 시각·목적지 확인 필요 | 미정 | 연결 규칙 미구현, Outbound 자체는 유출 증거가 아님 |

기본 Time Window는 실습을 위한 초기값이다. Suricata Flow `timestamp`는 실제 네트워크 조사 시작 시각과 다를 수 있으며, Flow 종료/출력 시점의 특성을 확인해야 한다. Source IP만 일치하거나 시각이 근접한 별도 실험을 하나의 Incident로 연결하지 않는다.

## 3. Correlation Reason 구조 및 의미

현재 Backend Incident v0.1.0의 `correlation_reasons`에는 정확히 다음 세 필드가 저장된다.

```text
reason_id        : 결정적인 Reason 식별자
description      : 사람이 읽는 근거 설명
event_ids        : 실제 근거가 된 Common Event ID 배열
```

Detection 내부의 현재 확장 후보에는 다음 구조가 추가로 존재한다.

| 필드 | 용도 | 현재 DB의 영속화 |
| --- | --- | --- |
| `reason_version` | 관계 규칙의 버전 | 아니요 |
| `relation_type` | `candidate_same_http_request`, `candidate_recon_precedes_web` 등 | 아니요 |
| `evidence_kind` | `observed` / `inferred`의 명시 | 아니요 |
| `detection_ids` | 관련 Detection 근거 참조 | Incident 수준은 저장, Reason 수준은 미저장 |
| `matching_criteria` | 조건별 일치 결과와 시간차 등 | 아니요 |
| `limitations` | 해석상의 제약 | 아니요 |

`prepare_recon_web_handoff()`는 기존 Reason 3개 필드만 `backend_reason`에 넣고 나머지를 `unpersisted_provenance`으로 분리한다. `description`의 `[inferred]` 표기는 구조적 `evidence_kind` 저장과 동일하지 않다.

## 4. Confidence 및 Incident 정책

- `evidence_kind`는 관측·추론의 종류이고 `confidence`는 추론의 신뢰도다. 서로 대체하지 않는다.
- 현장 Ground Truth와 보정된 점수 산식이 없으므로 `confidence=null`을 유지한다. 3초 안에 일치했다는 이유로 `0.9` 같은 확률을 만들어 내지 않는다.
- DET-001·DET-002의 `severity=low`는 개별 Lab 규칙의 초기 정책이다. 이를 Incident `severity`로 자동 전파하지 않는다.
- 독립된 정상·잡음 Event, 후보 간 모호성, Run 확인 누락은 관계 생성 거부 조건이다.
- 초기 Incident는 `status=candidate`이고, 손상·유출·침해 성공 판정과 동일하지 않다.
- Existing Incident에 Event를 추가하거나 확정 상태로 승격하는 정책은 아직 합의되지 않았다.

## 5. Reason 구조적 보존: Backend / Frontend 협의 제안

### 5.1 기존 구조의 한계

`docs/data/database-schema.md`, Backend의 `PostgresIncidentRepository`, `IncidentView`를 기준으로 보면 `correlation_reasons`는 `reason_id`, `incident_id`, `description`을 보관하고 Event ID는 `correlation_reason_events`에 연결한다. `reason_version`, `relation_type`, `evidence_kind`, `matching_criteria`, `limitations`은 영속화·API 제공되지 않는다.

### 5.2 제안: 별도 Provenance 테이블 (미확정)

기존 Incident v0.1 계약을 즉시 깨지 않으려면 별도 `correlation_reason_provenance` 구조를 검토할 수 있다.

| 컬럼 제안 | 타입·정책 | 비고 |
| --- | --- | --- |
| `reason_id` | PK + FK → `correlation_reasons.reason_id` | 기존 Reason과 1:1 |
| `reason_version`, `relation_type` | 비어 있지 않은 string | 허용 유형을 검증 |
| `evidence_kind` | `observed` / `inferred` | 구버전 데이터는 미상값을 추정하여 채우지 않음 |
| `matching_criteria` | JSONB | 허용 필드만 저장. IP·URL·비밀정보 금지 |
| `limitations` | JSONB 배열 | 사전 정의한 안전한 설명 |
| `detection_ids` | JSONB 또는 별도 연결 테이블 | DB 무결성 요구 수준에 따라 선택 |
| `record_sha256` | SHA-256 digest | 우발적 변형 감지용. 원본 출처 인증 수단 아님 |

선택 이유: 기존 Reason의 설명·Event 연결을 보존하고 후속 구조를 별도로 관리할 수 있다. 다만 별도 테이블을 추가하면 Repository 트랜잭션, 마이그레이션, 조회·삭제 정책, 중복/충돌 처리 및 테스트가 필요하다.

`metadata.create_all()`만으로 기존 DB를 마이그레이션할 수 없으므로, Backend가 승인한 마이그레이션 절차와 롤백 계획이 필요하다. 예전 Reason은 `[inferred]` 설명 문자열이 있어도 원본 근거 확인 전에는 `evidence_kind`를 자동 채우지 않는다. API의 `IncidentView`나 `AttackPathView`에 이 필드를 노출할지는 접근 제어와 민감정보 필터링 기준부터 검토한다.

### 5.3 현 단계의 프로토타입 (DB 저장 없음)

`detection_engine/reason_provenance.py`는 Phase 7 `prepare_recon_web_handoff()` 출력에서 허용된 필드만 선택해 `incident_id`·`reason_id`에 묶인 `Reason Provenance Record` 객체를 생성한다.

- `build_reason_provenance_record()`: 입력 허용 목록·Reason 결합·수치 범위·중복 ID·민감정보 필드 검사. Backend Reason과 Record의 SHA-256 digest를 계산한다.
- `verify_reason_provenance_record()`: 전달된 Record와 별도로 조회한 Backend Reason의 구조·내용·Incident 소속 일관성을 확인한다.
- 실제 디스크 파일 쓰기, 원본 로그 보존, DB 저장, API 응답과 전자서명은 구현하지 않았다.
- 해시값은 우발적 데이터 변형을 탐지할 수 있으나, 공격자가 Record와 해시를 모두 다시 계산하는 변경은 막지 못한다. 신뢰할 수 있는 원본 보존·승인 이력의 대체물이 아니다.
- 현재 `reason_provenance.py`는 Recon→Web `inferred`만 허용하는 범위 제한형 프로토타입이며 모든 Reason에 대한 범용 저장 구현이 아니다.

## 6. 테스트·완료 조건

### 현재 확인된 것

- WEB-001 정제 Event 6건에서 DET-002 Detection 2건과 동일 HTTP 요청 후보 1건을 생성한 이전 기록
- DET-001/DET-002 및 Recon-Web Rule의 합성 단위 테스트
- Phase 7 Handoff/Provenance Record의 구조 검증 및 우발적 변조 감지 시험

### 별도로 필요한 검증

- RECON-001의 원본 Suricata Flow 검증과 동일 단일 Run의 Recon→Web 실측 재현
- 정상·잡음, 다른 출발지·목적지, 동일 시각 동시 접속의 False Correlation 평가
- Backend 저장/재조회 트랜잭션과 Reason FK, Reason ID 충돌 처리, 업그레이드/롤백
- Frontend의 Observed/Inferred 표기, Reason별 상세 매칭 조건 조회 및 Evidence Drill-down
- Incident 생성·업데이트 정책, Host/Outbound 연계, 실제 시나리오 전체 결과 평가

테스트 명령 (전체 Checkout에서 재실행):

```bash
python3 -m unittest discover -s detection-correlation/tests -v
```

이 문서의 제안은 팀의 Backend 계약 변경 승인을 대신하지 않으며, 해당 DB/API 기능을 완료했다고 표시하지 않는다.

## 7. 관련 문서

- [Detection 역할 가이드](../roles/detection-correlation-guide.md]()
- [Incident Model v0.1.0](../specs/incident-model.md]()
- [Backend DB Schema](../data/database-schema.md]()
- [Recon-Web 증거 게이트](recon-web-evidence-gate.md]()
- [Recon-Web Handoff](recon-web-handoff.md]()
