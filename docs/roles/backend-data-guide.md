# Backend / Data 담당자 진행 지침서

## 1. 문서 목적

본 문서는 「침해사고 로그 분석 및 공격 추적 플랫폼」 프로젝트에서 Backend / Data 담당자가 실제 로그를 기반으로 Parser, Normalization, Common Event Schema, PostgreSQL 저장 구조 및 FastAPI Backend API를 설계·구현하기 위한 기준을 정리한 지침서이다.

본 문서는 세부 코드 작성법이나 명령어 중심의 실행 매뉴얼이 아니라, 각 단계에서 어떤 구조를 설계하고 어떤 검증을 거쳐야 하는지, 다른 담당자와 어떤 계약을 합의해야 하는지, 어떤 결과물을 남겨야 하는지를 정의한다.

Backend / Data 영역은 Lab에서 생성된 Raw Log와 Detection / Correlation 결과를 저장하고 Frontend에 전달하는 프로젝트의 데이터 중심부이다.

---

## 2. Backend / Data 담당자의 역할

전체 Pipeline에서 Backend / Data의 위치는 다음과 같다.

```text
Telemetry / Lab
      │
      │ Raw Logs
      ▼
Collector
      ↓
Parser
      ↓
Normalizer
      ↓
Common Event Schema
      ↓
PostgreSQL
      │
      ├────────────→ Detection / Correlation
      │
      └────────────→ FastAPI
                         │
                         ▼
                       Frontend
```

주요 책임은 다음과 같다.

```text
1. 실제 Raw Log를 읽는 Parser 구현
2. 서로 다른 Log Source를 Common Event로 Normalization
3. Event / Detection / Incident / Evidence 데이터 모델 설계
4. PostgreSQL 저장 및 조회 구조 설계
5. FastAPI 기반 Backend API 구현
6. Raw Evidence까지 추적 가능한 데이터 관계 유지
7. 다른 담당자와 Schema / API Contract 관리
```

---

## 3. 핵심 설계 원칙

### 3.1 실제 로그를 먼저 본다

Event Schema를 먼저 상상해서 만들고 실제 로그를 억지로 맞추지 않는다.

```text
Lab Sample Log
      ↓
필요 Field 확인
      ↓
Parser
      ↓
Common Event Schema
```

실제 Nginx, Suricata, auditd Sample을 기준으로 설계한다.

### 3.2 Parsing과 Normalization을 구분한다

```text
Parsing
→ 원본 Log에서 실제 Field를 추출

Normalization
→ 추출한 값을 공통 Event Field로 변환
```

두 단계를 한 함수에 모두 섞어두지 않도록 구조를 구분한다.

### 3.3 원본 Evidence를 보존한다

정규화 과정에서 Source별 상세 정보를 버리지 않는다.

공통 분석에 필요한 Field와 함께 원본 또는 Source별 추가 정보를 보존한다.

### 3.4 데이터 계약을 임의로 변경하지 않는다

Common Event Schema, Detection 결과, Incident Model, API Response는 여러 담당자가 동시에 의존한다.

변경 시 팀 전체 영향을 검토한다.

---

# 4. Phase 1 — Raw Log 분석

## 4.1 목적

실제 Lab 환경에서 생성된 로그의 구조를 이해하고 Parser와 Schema 설계에 필요한 Field를 결정한다.

---

## 4.2 수행 작업

다음 Log Source를 우선 확인한다.

```text
Nginx Access Log
Suricata EVE JSON
auditd Log
필요한 경우 Linux Auth / System Log
```

각 Source별로 다음 내용을 정리한다.

```text
Timestamp
Source / Destination IP
Port
Host
User
Process
HTTP 정보
Event Type
Source별 고유 Field
Raw Record 구조
```

---

## 4.3 주의 및 검토 사항

- 문서 예제보다 Lab에서 실제 생성된 로그를 우선한다.
- 모든 Source가 동일한 Field를 제공한다고 가정하지 않는다.
- 특정 Field가 없는 경우 임의 값을 생성하지 않는다.
- Null이 허용되는 Field와 반드시 필요한 Field를 구분한다.
- Sample Log에 민감정보가 포함되었는지 확인한다.

---

## 4.4 협업 지점

### Telemetry / Lab

Field의 의미, 로그 발생 조건, Sample을 확인한다.

### Detection / Correlation

Detection과 Correlation에 실제로 필요한 Field를 확인한다.

---

## 4.5 완료 확인 항목

- [ ] 핵심 Log Source의 실제 Sample을 확보했다.
- [ ] Source별 Field 목록이 있다.
- [ ] Detection에 필요한 Field를 확인했다.
- [ ] Correlation에 필요한 Field를 확인했다.
- [ ] Null / Optional Field를 구분했다.

---

## 4.6 산출물

```text
- Log Source Field Map
- Sample Log 목록
- Parsing 요구사항
- Field Gap 목록
```

권장 문서:

```text
docs/data/log-source-fields.md
```

---

# 5. Phase 2 — Common Event Schema 설계

## 5.1 목적

서로 다른 로그를 동일한 기준으로 분석하기 위한 공통 Event 구조를 정의한다.

프로젝트 기준 예시는 다음과 같다.

```json
{
  "event_id": "",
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

최종 Schema는 실제 로그와 팀 요구사항을 바탕으로 조정한다.

---

## 5.2 수행 작업

- Event 식별자 정책을 정한다.
- Timestamp 공통 형식을 정한다.
- Source Type을 정의한다.
- Network Field 기준을 정한다.
- Host / User / Process 정보 표현을 정한다.
- Event Category / Action Naming을 정한다.
- Raw Evidence 보존 방식을 정한다.
- Null 및 Optional Field 정책을 정한다.

---

## 5.3 주의 및 검토 사항

Schema를 모든 Log Source의 모든 Field를 담는 거대한 구조로 만들지 않는다.

공통 분석에 필요한 핵심 Field를 정규화하고, Source별 세부 정보는 별도 구조 또는 JSONB로 보존하는 방향을 우선한다.

---

## 5.4 협업 지점

### Detection / Correlation

Rule과 Correlation에서 사용할 Field를 공동 확정한다.

### Frontend

Event 조회 화면에서 필요한 정보가 누락되지 않았는지 검토한다.

### Lab

실제 Raw Log로부터 생성 가능한 Field인지 확인한다.

---

## 5.5 완료 확인 항목

- [ ] Common Event Schema가 정의되어 있다.
- [ ] Timestamp 기준이 정해져 있다.
- [ ] Event Category Naming 규칙이 있다.
- [ ] Raw Event 보존 방식이 있다.
- [ ] Optional / Required Field가 구분되어 있다.
- [ ] 팀 공동 검토가 완료되어 있다.

---

## 5.6 산출물

```text
- Common Event Schema
- Field Definition
- Event Naming Convention
- Schema 예시
```

권장 문서:

```text
docs/data/event-schema.md
```

---

# 6. Phase 3 — Parser 구현

## 6.1 목적

각 Raw Log를 읽어 분석 가능한 Field로 추출한다.

---

## 6.2 Parser 범위

초기 Parser는 다음을 우선한다.

```text
Nginx Parser
Suricata EVE JSON Parser
auditd Parser
```

필요한 경우 Linux Auth / System Parser를 추가한다.

---

## 6.3 수행 작업

각 Parser에서 다음을 처리한다.

```text
Input
→ Raw Record

Validation
→ 형식 확인

Field Extraction
→ Source Field 추출

Parse Result
→ Source-specific structured data
```

---

## 6.4 주의 및 검토 사항

- 잘못된 형식의 Record 때문에 전체 Pipeline이 중단되지 않도록 한다.
- Parsing 실패를 조용히 무시하지 않는다.
- Source마다 Timestamp 해석이 다른 점을 고려한다.
- auditd와 같이 하나의 행위가 여러 Record로 표현될 수 있는 경우 구조를 확인한다.
- Parser와 Detection Logic을 섞지 않는다.

---

## 6.5 완료 확인 항목

- [ ] Nginx Sample을 Parsing할 수 있다.
- [ ] Suricata Sample을 Parsing할 수 있다.
- [ ] auditd Sample을 Parsing할 수 있다.
- [ ] 필수 Field 누락을 처리한다.
- [ ] 잘못된 형식의 Input을 처리한다.
- [ ] Parser Test가 존재한다.

---

## 6.6 산출물

```text
- Source별 Parser
- Parser Test
- Parsing Error 처리 기준
- Parser Sample Output
```

권장 구조:

```text
backend/app/parsers/
backend/tests/parsers/
```

---

# 7. Phase 4 — Normalization 구현

## 7.1 목적

Source별 Parser 결과를 Common Event Schema로 변환한다.

---

## 7.2 수행 작업

- Timestamp를 공통 기준으로 변환한다.
- Source / Destination IP와 Port를 공통 Field에 매핑한다.
- Host / User / Process 정보를 매핑한다.
- Event Category / Action을 변환한다.
- Source Type을 기록한다.
- Raw Event 또는 Evidence 참조를 유지한다.

---

## 7.3 중요한 원칙

Normalization은 의미를 과도하게 해석하지 않는다.

예:

```text
Nginx Request에 공격 문자열 존재
```

를 Parser나 Normalizer 단계에서 바로 “침해 성공”으로 변경하지 않는다.

보안적 판단은 Detection 단계의 책임이다.

---

## 7.4 협업 지점

### Detection

Rule이 기대하는 Category / Action Naming을 합의한다.

### Lab

원본 Field가 정확하게 매핑되었는지 Sample로 확인한다.

---

## 7.5 완료 확인 항목

- [ ] Source별 Event가 동일 Schema로 변환된다.
- [ ] Timestamp가 공통 기준으로 변환된다.
- [ ] Raw Evidence가 유지된다.
- [ ] 보안적 판단이 Normalization에 섞이지 않는다.
- [ ] Normalization Test가 존재한다.

---

## 7.6 산출물

```text
- Normalization Module
- Source → Common Field Mapping
- Normalized Event Sample
- Normalization Test
```

권장 문서:

```text
docs/data/normalization.md
```

---

# 8. Phase 5 — Ingestion / Collector 연결

## 8.1 목적

Lab에서 생성된 로그가 반복 가능하게 Backend Pipeline으로 들어올 수 있도록 한다.

초기 구조는 복잡한 Streaming Platform보다 단순하고 재현 가능한 방식을 우선한다.

```text
Log Source
   ↓
Lightweight Collector
   ↓
Parser
   ↓
Normalizer
   ↓
Database
```

---

## 8.2 수행 작업

- 로그 파일을 읽는 방식 또는 Ingestion API 방식을 결정한다.
- 중복 수집 방지 방식을 검토한다.
- 수집 실패 및 Parsing 실패를 구분한다.
- 테스트 로그를 재생할 수 있는 방법을 마련한다.
- 실시간성이 필요한 범위를 정의한다.

---

## 8.3 주의 및 검토 사항

Kafka나 대규모 Streaming Pipeline을 초기에 필수로 도입하지 않는다.

프로젝트 핵심은 Log Collection Product가 아니라 Detection / Correlation / Incident Reconstruction이다.

---

## 8.4 완료 확인 항목

- [ ] Lab Sample을 반복해서 수집할 수 있다.
- [ ] 중복 수집 문제를 확인했다.
- [ ] 실패 Record를 추적할 수 있다.
- [ ] Test Fixture 재생이 가능하다.
- [ ] Parser / Normalizer와 연동된다.

---

## 8.5 산출물

```text
- Ingestion 구조
- Collector / Ingestion 기능
- Error 처리 기준
- Replay / Test 방식
```

---

# 9. Phase 6 — PostgreSQL 데이터 모델 설계

## 9.1 목적

Event, Detection, Incident, Correlation Reason, Evidence 등의 관계를 저장하고 조회할 수 있는 데이터 구조를 설계한다.

---

## 9.2 주요 데이터 Entity

최소 다음 Entity를 검토한다.

```text
Event
Detection
Incident
Incident-Event Relation
Correlation Reason
Evidence
```

필요하면 Host, Entity, Rule 등의 테이블을 추가할 수 있다.

---

## 9.3 설계 원칙

주요 검색 Field는 일반 Column으로 관리하고 Source별 추가 정보나 Raw 구조는 JSONB로 저장하는 방식을 우선 검토한다.

다음 조회가 복잡하지 않도록 관계를 설계한다.

```text
특정 시간 범위 Event
특정 Source IP Event
특정 Host Event
Detection 결과
Incident 상세
Incident 포함 Event
Correlation Reason
Raw Evidence
```

---

## 9.4 주의 및 검토 사항

- Raw Log 전체를 무제한 DB에 쌓는 구조를 먼저 만들지 않는다.
- Event와 Detection을 같은 개념으로 합치지 않는다.
- Incident와 Event의 관계를 명확히 한다.
- Evidence를 최종적으로 원본 데이터까지 추적할 수 있게 한다.
- Schema 변경 시 Frontend와 Detection 영향을 검토한다.

---

## 9.5 협업 지점

### Detection / Correlation

Detection / Incident / Reason 저장 구조를 공동 설계한다.

### Frontend

목록 및 상세 화면 조회에 필요한 Relation을 확인한다.

---

## 9.6 완료 확인 항목

- [ ] ERD 또는 관계 구조가 정의되어 있다.
- [ ] Event와 Detection이 구분되어 있다.
- [ ] Incident와 Event 관계가 정의되어 있다.
- [ ] Evidence 추적이 가능하다.
- [ ] 주요 Query를 수행할 수 있다.
- [ ] Migration 관리 방향이 있다.

---

## 9.7 산출물

```text
- Database Schema
- ERD
- Migration
- Entity 관계 설명
```

권장 문서:

```text
docs/data/database-schema.md
```

---

# 10. Phase 7 — 저장 및 조회 기능 구현

## 10.1 목적

Normalized Event와 분석 결과를 안정적으로 저장하고 필요한 조건으로 조회할 수 있도록 한다.

---

## 10.2 수행 작업

- Normalized Event 저장
- Detection 저장
- Incident 저장
- Incident ↔ Event 관계 저장
- Correlation Reason 저장
- Evidence 조회
- 시간 / IP / Host 기반 Event 검색
- Pagination 기준 검토

---

## 10.3 주의 및 검토 사항

초기 단계에서 지나친 검색 기능을 구현하지 않는다.

MVP에 필요한 조회를 우선한다.

---

## 10.4 완료 확인 항목

- [ ] Event 저장 및 조회가 가능하다.
- [ ] Detection 저장 및 조회가 가능하다.
- [ ] Incident 저장 및 조회가 가능하다.
- [ ] Evidence 조회가 가능하다.
- [ ] 필요한 Filtering이 동작한다.

---

## 10.5 산출물

```text
- Data Access Layer
- Query 기능
- Database Test
```

---

# 11. Phase 8 — FastAPI Backend API 설계

## 11.1 목적

Frontend와 분석 모듈이 저장된 데이터를 일관된 방식으로 조회할 수 있는 API Contract를 정의한다.

---

## 11.2 MVP API 범위

다음 기능을 우선 검토한다.

```text
Event 목록 / 상세
Detection 목록 / 상세
Incident 목록 / 상세
Incident Timeline
Incident Correlation Reason
Evidence
Attack Path Data
```

---

## 11.3 수행 작업

- Resource Naming을 정한다.
- Request / Response Schema를 정의한다.
- Pagination / Filter 기준을 정한다.
- Error Response 형식을 정한다.
- Incident Detail에 필요한 Nested Data 범위를 결정한다.
- Frontend Mock Data와 실제 API Response를 맞춘다.

---

## 11.4 주의 및 검토 사항

Frontend 요구가 생길 때마다 임시 Field를 추가하는 방식은 피한다.

API Schema는 데이터 모델과 사용자 화면 모두를 고려하여 공동 검토한다.

---

## 11.5 협업 지점

### Frontend

API Contract를 가능한 한 초기 단계에서 합의한다.

### Detection / Correlation

Reason, Confidence, Timeline, Evidence의 표현을 합의한다.

---

## 11.6 완료 확인 항목

- [ ] API Resource 범위가 정의되어 있다.
- [ ] Request / Response Schema가 정의되어 있다.
- [ ] Frontend와 Contract를 합의했다.
- [ ] Error Response 기준이 있다.
- [ ] API Test가 존재한다.

---

## 11.7 산출물

```text
- API Specification
- FastAPI Endpoint
- Request / Response Model
- API Test
```

권장 문서:

```text
docs/api/backend-api.md
```

---

# 12. Phase 9 — Evidence 추적 구조

## 12.1 목적

사용자가 Incident 또는 Detection 결과에서 실제 근거가 된 Raw Event까지 역추적할 수 있도록 한다.

---

## 12.2 목표 흐름

```text
Incident
   ↓
Detection
   ↓
Normalized Event
   ↓
Raw Event / Evidence
```

또는

```text
Attack Path Edge
   ↓
Correlation Reason
   ↓
Related Event
   ↓
Raw Evidence
```

---

## 12.3 수행 작업

- Event ID 관계를 유지한다.
- Detection이 어떤 Event를 근거로 했는지 저장한다.
- Incident가 어떤 Detection / Event를 포함하는지 저장한다.
- Raw Evidence 접근 방식을 정한다.
- Frontend에서 필요한 Evidence 필드를 제공한다.

---

## 12.4 완료 확인 항목

- [ ] Detection에서 Event까지 추적된다.
- [ ] Incident에서 관련 Event까지 추적된다.
- [ ] Raw Evidence를 확인할 수 있다.
- [ ] Correlation Reason이 관련 Event와 연결된다.

---

## 12.5 산출물

```text
- Evidence Reference Model
- Evidence API
- Traceability Test
```

---

# 13. Phase 10 — Frontend 통합

## 13.1 목적

Frontend의 Dashboard, Timeline, Attack Path가 실제 Backend Data를 사용하도록 연결한다.

---

## 13.2 협업 대상

Frontend와 다음 구조를 함께 검토한다.

```text
Event List
Detection List
Incident List
Incident Detail
Timeline
Attack Path
Evidence Detail
```

---

## 13.3 완료 확인 항목

- [ ] Mock Data와 실제 API가 동일한 Contract를 사용한다.
- [ ] 목록 / 상세 조회가 연결된다.
- [ ] Timeline Data가 정상 전달된다.
- [ ] Attack Path Node / Edge Data가 제공된다.
- [ ] Evidence 조회가 연결된다.

---

## 13.4 산출물

```text
- Frontend 연동 API
- Integration Test
- API 변경 기록
```

---

# 14. Phase 11 — 전체 Pipeline 통합 검증

## 14.1 목적

실제 Lab Log가 최종 Incident 화면까지 전달되는지 검증한다.

```text
Lab
 ↓
Raw Log
 ↓
Collector
 ↓
Parser
 ↓
Normalization
 ↓
PostgreSQL
 ↓
Detection
 ↓
Correlation
 ↓
Incident
 ↓
FastAPI
 ↓
Frontend
```

---

## 14.2 수행 작업

- Scenario B Log를 처음부터 처리한다.
- 각 Pipeline 단계에서 Event 수를 확인한다.
- Parsing 누락을 확인한다.
- Database 저장 여부를 확인한다.
- Detection / Incident 연결을 확인한다.
- Frontend까지 동일 Event가 추적되는지 확인한다.

---

## 14.3 완료 확인 항목

- [ ] Scenario B Raw Log가 입력된다.
- [ ] Parser / Normalization이 완료된다.
- [ ] Database에 저장된다.
- [ ] Detection이 생성된다.
- [ ] Incident가 생성된다.
- [ ] API로 조회된다.
- [ ] Frontend에서 Evidence까지 확인된다.

---

## 14.4 산출물

```text
- Pipeline Integration Test
- 단계별 데이터 확인 결과
- 오류 및 수정 기록
```

---

# 15. Phase 12 — 데이터 품질 및 성능 검증

## 15.1 목적

대규모 SIEM 성능을 목표로 하지는 않지만 프로젝트 규모에서 안정적으로 데이터를 처리하는지 확인한다.

---

## 15.2 검토 항목

```text
Parser 성공 / 실패
필수 Field 누락
중복 Event
Database 저장 실패
Ingestion → Detection 지연
테스트 Event 처리량
```

실제 측정 결과만 기록한다.

---

## 15.3 완료 확인 항목

- [ ] Parser 오류율을 확인할 수 있다.
- [ ] 누락 / 중복 Event를 확인했다.
- [ ] 테스트 규모에서 안정적으로 동작한다.
- [ ] 측정 조건과 결과가 기록되어 있다.

---

## 15.4 산출물

```text
- Parser / Data Quality 결과
- 처리 성능 측정 결과
- Known Limitations
```

---

# 16. Git / GitHub 운영 방향

Git 세부 사용법은 별도 Workflow 문서에서 관리한다.

Backend / Data 영역에서는 작업 단위 Branch를 사용하고 다음 결과물을 Version Control한다.

```text
- Parser
- Normalizer
- Data Model
- Migration
- API
- Test
- Schema / API 문서
```

예시 작업 단위:

```text
feat/nginx-parser
feat/event-schema
feat/postgresql-models
feat/incident-api
test/parser-validation
```

실제 `.env`, Password, Database Credential, Token, 실제 운영 Log는 Repository에 포함하지 않는다.

---

# 17. 권장 Repository 구조

```text
backend/
├─ app/
│  ├─ api/
│  ├─ parsers/
│  ├─ models/
│  ├─ services/
│  └─ database/
└─ tests/

collector/

docs/
├─ data/
└─ api/

tests/
└─ fixtures/
```

세부 구조는 실제 구현 과정에서 조정할 수 있다.

---

# 18. 역할 간 협업 흐름

```text
Telemetry / Lab
       │
       │ Raw Log / Sample
       ▼
Backend / Data
       │
       ├─ Parser / Normalization
       ├─ Database
       └─ API
       │
       ├────────────→ Detection / Correlation
       │               Normalized Event
       │
       └────────────→ Frontend
                       API Contract
```

특히 다음 협업이 중요하다.

```text
Lab ↔ Backend
→ 실제 Raw Log와 Field 확인

Detection ↔ Backend
→ Event / Detection / Incident Model 합의

Frontend ↔ Backend
→ API Contract 조기 합의
```

---

# 19. 단계별 진행 흐름

```text
[1. Raw Log 분석]
       ↓
[2. Common Event Schema]
       ↓
[3. Parser]
       ↓
[4. Normalization]
       ↓
[5. Collector / Ingestion]
       ↓
[6. PostgreSQL Schema]
       ↓
[7. Data Storage / Query]
       ↓
[8. FastAPI Contract]
       ↓
[9. Evidence Traceability]
       ↓
[10. Frontend Integration]
       ↓
[11. Pipeline Integration]
       ↓
[12. Data Quality / Performance]
```

---

# 20. 최종 산출물

프로젝트 종료 시 최소 다음 결과물이 확보되어 있어야 한다.

```text
01. Log Source Field Map
02. Common Event Schema
03. Nginx Parser
04. Suricata Parser
05. auditd Parser
06. Normalization Module
07. Collector / Ingestion 구조
08. PostgreSQL Database Schema
09. Migration 및 Data Access 구조
10. Event / Detection / Incident / Evidence Model
11. FastAPI Backend API
12. API Specification
13. Evidence Traceability 구조
14. Parser / API / Integration Test
15. Data Quality 및 처리 결과
```

최종적으로 다음 흐름을 보장해야 한다.

```text
Raw Log
   ↓
Parsed Data
   ↓
Normalized Event
   ↓
Stored Event
   ↓
Detection / Incident
   ↓
API
   ↓
Frontend
   ↓
Raw Evidence까지 역추적
```
