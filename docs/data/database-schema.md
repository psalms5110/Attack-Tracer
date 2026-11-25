# Database Schema

## 1. 개요

본 문서는 침해사고 로그 분석 및 공격 추적 플랫폼의 PostgreSQL 데이터베이스 구조를 정리한다.

데이터베이스는 Common Event, Detection Result, Incident Model 및 Attack Path의 저장을 담당한다.

현재 구현은 SQLAlchemy Core를 사용하며, PostgreSQL의 JSONB 자료형을 활용하여 일부 중첩 데이터를 저장한다.

## 2. 테이블 구성

| 테이블 | 역할 |
|---|---|
| `events` | 정규화된 Common Event 저장 |
| `detections` | Detection Result 저장 |
| `detection_events` | Detection과 Event 간 관계 저장 |
| `incidents` | Incident 기본 정보 저장 |
| `incident_events` | Incident와 Event 간 관계 저장 |
| `incident_detections` | Incident와 Detection 간 관계 저장 |
| `correlation_reasons` | Incident의 상관분석 근거 저장 |
| `correlation_reason_events` | 상관분석 근거와 Event 간 관계 저장 |
| `incident_attack_paths` | Incident의 Attack Path 노드 및 엣지 저장 |

## 3. 테이블별 구조

### 3.1 events

정규화된 Common Event를 저장한다.

- Primary Key: `event_id`
- 주요 컬럼:
  - `schema_version`
  - `timestamp`
  - `source_type`
  - `event_category`
  - `event_action`
  - `host`
  - `user`
  - `process`
  - `src_ip`, `src_port`
  - `dst_ip`, `dst_port`
  - `http`
  - `source_fields`
  - `raw_ref`
  - `raw_event`

`http`, `source_fields`, `raw_ref`, `raw_event`는 JSONB로 저장한다.

### 3.2 detections

탐지 결과를 저장한다.

- Primary Key: `detection_id`
- 주요 컬럼:
  - `schema_version`
  - `rule_id`
  - `rule_version`
  - `detected_at`
  - `detection_type`
  - `severity`
  - `confidence`
  - `reason`
  - `matched_fields`
  - `assessment`

`matched_fields`는 JSONB로 저장한다.

Severity와 Assessment는 계약에 정의된 허용값을 기준으로 제약조건을 적용한다. Confidence는 0~1 범위 또는 NULL을 허용한다.

### 3.3 detection_events

Detection과 Event의 다대다 관계를 저장한다.

- 복합 Primary Key: `detection_id`, `event_id`
- Foreign Key:
  - `detection_id` → `detections.detection_id`
  - `event_id` → `events.event_id`

### 3.4 incidents

Incident의 기본 정보를 저장한다.

- Primary Key: `incident_id`
- 주요 컬럼:
  - `schema_version`
  - `title`
  - `status`
  - `start_time`
  - `end_time`
  - `severity`
  - `confidence`

Status와 Severity는 계약에 정의된 허용값을 기준으로 제약조건을 적용한다. Severity와 Confidence는 NULL을 허용한다.

### 3.5 incident_events

Incident와 Event의 다대다 관계를 저장한다.

- 복합 Primary Key: `incident_id`, `event_id`
- Foreign Key:
  - `incident_id` → `incidents.incident_id`
  - `event_id` → `events.event_id`

### 3.6 incident_detections

Incident와 Detection의 다대다 관계를 저장한다.

- 복합 Primary Key: `incident_id`, `detection_id`
- Foreign Key:
  - `incident_id` → `incidents.incident_id`
  - `detection_id` → `detections.detection_id`

### 3.7 correlation_reasons

Incident의 상관분석 근거를 저장한다.

- Primary Key: `reason_id`
- Foreign Key: `incident_id` → `incidents.incident_id`
- 주요 컬럼:
  - `description`

### 3.8 correlation_reason_events

상관분석 근거와 관련 Event의 관계를 저장한다.

- 복합 Primary Key: `reason_id`, `event_id`
- Foreign Key:
  - `reason_id` → `correlation_reasons.reason_id`
  - `event_id` → `events.event_id`

### 3.9 incident_attack_paths

Incident의 공격 경로 정보를 저장한다.

- Primary Key: `incident_id`
- Foreign Key: `incident_id` → `incidents.incident_id`
- 주요 컬럼:
  - `nodes`
  - `edges`

`nodes`와 `edges`는 JSONB로 저장한다.

Attack Path의 Node와 Edge는 Incident Model 계약의 필드 구조를 따른다. Inferred Edge는 `reason_id`를 통해 상관분석 근거와 연결한다.

현재는 Incident 하나당 Attack Path 한 건을 저장하는 구조다.

## 4. 데이터 관계

```text
events
  ├── detection_events ── detections
  │                         │
  │                         └── incident_detections ── incidents
  │                                                        │
  ├── incident_events ─────────────────────────────────────┤
  │                                                        │
  └── correlation_reason_events ── correlation_reasons ────┘
                                                           │
                                              incident_attack_paths
```

- 하나의 Detection은 여러 Event와 연결될 수 있다.
- 하나의 Incident는 여러 Event 및 Detection과 연결될 수 있다.
- 하나의 Incident에는 여러 Correlation Reason이 존재할 수 있다.
- 하나의 Correlation Reason은 여러 Event와 연결될 수 있다.
- Attack Path는 Incident를 기준으로 저장한다.

## 5. 데이터 무결성 및 검증

데이터 무결성은 데이터베이스 제약조건과 Repository의 애플리케이션 검증을 함께 사용한다.

### 데이터베이스 제약조건

- Primary Key 및 복합 Primary Key
- Foreign Key
- Detection의 Severity, Assessment 허용값
- Incident의 Status, Severity 허용값
- Confidence 범위(0~1)

### Repository 검증

- 필수 필드 및 자료형 확인
- 식별자 중복 확인
- Event 및 Detection ID 목록 검증
- Correlation Reason 구조 검증
- Attack Path Node 및 Edge 구조 검증
- Inferred Edge의 Reason 참조 검증

Detection 및 Incident 저장 시 관련 관계 데이터도 하나의 트랜잭션으로 처리한다.

## 6. 현재 구현 범위와 제한사항

1. SQLAlchemy `metadata.create_all()`을 사용하여 존재하지 않는 테이블을 생성한다.
2. `create_all()`은 기존 테이블의 컬럼 변경이나 스키마 마이그레이션을 수행하지 않는다.
3. 별도의 DB 마이그레이션 체계는 아직 구현하지 않았다.
4. Attack Path의 Node 및 Edge 내부 참조는 JSONB에 저장되므로 개별 항목에 대한 데이터베이스 Foreign Key를 직접 적용하지 않는다.
5. Event, Detection, Incident의 최소 연결 개수 등 일부 규칙은 Repository 또는 서비스 계층에서 검증한다.
6. 실제 PostgreSQL 환경에서의 통합 테스트 결과는 DB 실행 환경을 확보한 뒤 별도로 확인해야 한다.

## 7. 관련 계약 문서

- Common Event Schema v0.1.0
- Detection Result Schema v0.1.0
- Incident Model v0.1.0
- FastAPI ↔ Frontend API Contract v0.1.0

본 문서의 데이터 구조는 위 계약 문서를 기준으로 하며, 계약에 정의되지 않은 필드나 의미를 임의로 추가하지 않는다.
## Draft #103 확장 제안 — Scenario B Reason Binding

현재 9개 테이블을 유지하고 별도 `scenario_b_reason_bindings` 테이블을 추가하는 구현안이다. [스키마·마이그레이션 상세](scenario-b-provenance-persistence.md). main의 실제 스키마 및 기존 API는 변경하지 않았으며 Backend 승인 전 기존 DB에 적용하지 않는다.

## Draft #105 — 기존 스키마 확장 검증

#104 head 8d8fb7a의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) 모두 성공. [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) (`a5e13a1`)에서 기존 9개 테이블에 seed를 저장한 뒤 실제 001 SQL migration을 적용하는 CI fixture를 추가했다. 모든 기존 행 및 9개 API 응답의 전후 동일성, 신규 제약 조건·반복 적용 거부, 기존 저장/재사용 회귀를 검사한다. Chromium은 새 DB 생성 경로 유지. 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. 실제 팀 DB 적용 및 기능 병합은 미수행. 기존 테이블 모델을 재현하는 disposable CI이며 실제 팀 DB의 버전·권한·데이터 크기·마이그레이션 이력을 증명하지 않는다. [검증 범위](scenario-b-migration-validation.md).
