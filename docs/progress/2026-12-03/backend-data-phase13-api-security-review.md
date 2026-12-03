# Backend / Data — Phase 13 API Response Security and Access Boundary Review

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-03 |
| Author | somm3122 |
| Work Area | Backend / Data |
| Task | Phase 13 — API Response Security and Access Boundary Review |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | `1c32c6b` (reviewed code baseline), `238a61d` (endpoint review documentation) |

## 2. Objective

v0.7 Backend API의 응답 필드, 민감정보 노출 경계, Evidence 접근 통제, 오류 응답, 캐시 정책 및 참조 무결성을 점검한다.

완료 조건은 API 응답 및 접근 경계의 검토, 합성 데이터 기반 보안 테스트, 오류·캐시·참조 검증 결과 정리다. 실제 PostgreSQL 통합 검증과 운영 환경 인증·인가 검증은 별도 범위로 구분한다.

## 3. Work Performed

### 3.1 Branch and Source Review

- 작업 브랜치: `work/v07-backend`
- 검증 기준 커밋: `1c32c6b`
- 문서화 커밋: `e1e1646`, `238a61d`
- `origin/work/v07-backend` 및 `origin/develop/v0.7`과 동일한 커밋을 기준으로 확인했다.
- 작업 시작 시 Git working tree는 clean 상태였다.
- `backend/app/api/routes.py`, `schemas.py`, `evidence_access.py`, `result_display.py`, `main.py`, `sanitization.py` 및 `docs/specs/api-contract.md`를 검토했다.

### 3.2 API Response and Access Boundary Review

- Event 응답은 별도 `EventView`를 사용하며 `raw_ref`, `raw_event`, `source_fields` 등의 내부 필드를 제외하는 구조를 확인했다.
- Detection 및 Incident 응답은 민감 키와 문자열에 대한 재귀적 sanitization을 적용하고 응답 모델로 제한한다.
- Timeline 및 Attack Path는 Incident와 관련 Event의 참조 일치 여부를 확인하는 구조를 검토했다.
- 페이지네이션 범위, 필터, 시간 값 및 저장소 참조 불일치 처리 경계를 확인했다.
- Display API는 별도 제한된 응답 모델과 코드 기반 표시 정책을 사용한다.
- Evidence Metadata는 제한된 메타데이터만 반환하며, Full Evidence는 별도 접근 통제를 적용한다.

### 3.3 Evidence Access Boundary

- Full Evidence는 임시 Bearer Token 접근 게이트를 사용한다.
- 토큰 설정이 없거나 유효하지 않은 경우 접근을 허용하지 않는 구조를 확인했다.
- 인증 실패 시 DB 조회보다 먼저 접근 검사를 수행하는 테스트가 존재한다.
- Evidence Metadata 응답에서 `raw_ref` 및 원본 데이터가 직접 노출되지 않도록 제한한다.
- 이 접근 게이트는 임시 개발 환경 경계이며 사용자별 RBAC, 운영 인증, 감사 로그를 대체하지 않는다.

### 3.4 Error and Cache Handling

- API 응답에 `Cache-Control: no-store`를 적용하는 미들웨어 및 예외 처리 구조를 확인했다.
- 예상하지 못한 저장소 오류와 응답 모델 오류는 일반화된 JSON 500 응답으로 처리하는 테스트를 확인했다.
- 요청 검증 오류는 일반화된 422 응답으로 처리한다.
- 존재하지 않는 리소스에 대한 404 응답 및 Evidence 접근 오류 계약을 확인했다.

### 3.5 Local Test Environment

Backend 전체 테스트 실행 시 Detection Engine 모듈 경로가 기본 Python import 경로에 포함되지 않아 테스트 수집 오류가 발생했다.

저장소의 GitHub Actions 설정을 확인한 결과, CI는 `backend`, `detection-correlation`, `detection-correlation/tests` 경로를 `PYTHONPATH`에 등록하고 있었다.

동일한 경로를 로컬 PowerShell 세션에 설정한 후 전체 테스트를 다시 실행했다. 프로젝트 파일이나 런타임 코드는 수정하지 않았다.

PostgreSQL Repository 통합 테스트를 위해 로컬 PostgreSQL 18 서비스의 테스트 전용 DB `capstone_test_db`를 사용했다. DB 연결 정보는 현재 PowerShell 세션의 환경 변수로만 설정했으며, 비밀번호는 저장소나 진행 기록에 포함하지 않았다.

실행 명령:

```powershell
$env:PYTHONPATH = "$(Get-Location);$(Resolve-Path ..\detection-correlation);$(Resolve-Path ..\detection-correlation\tests)"
python -m pytest tests/ -q -rs
```

PostgreSQL 환경 변수:

- `DB_USER=postgres`
- `DB_HOST=localhost`
- `DB_PORT=5432`
- `DB_NAME=capstone_test_db`
- `RUN_POSTGRES_TESTS=1`
- `DB_PASSWORD`는 로컬 PowerShell 세션에서 입력했으며 기록하지 않았다.

### 3.6 Endpoint-by-Endpoint Response and Access Review

총 14개 GET 엔드포인트를 대상으로 응답 모델, 입력 검증, 레코드 참조 무결성 및 접근 경계를 검토했다. `routes.py`에서 확인한 범위 내에서는 POST/PUT/PATCH/DELETE 엔드포인트가 확인되지 않았다.

| 구분 | Endpoint | Response Model | 검토 결과 |
|---|---|---|---|
| Events | `GET /events` | `Page[EventView]` | source_type, 시간 범위, src_ip 검증 및 limit/offset 제한 |
| Events | `GET /events/{event_id}` | `EventView` | 존재 여부 및 event_id 일치 확인, 명시적 응답 필드 투영 |
| Events | `GET /events/{event_id}/display` | `EventDisplay` | 제한된 표시 필드 및 코드 allowlist 적용 |
| Detections | `GET /detections` | `Page[DetectionView]` | rule_id/severity 허용 목록, 페이지네이션 및 Sanitization |
| Detections | `GET /detections/{detection_id}` | `DetectionView` | 존재 여부 및 detection_id 일치 확인, Sanitization |
| Detections | `GET /detections/{detection_id}/display` | `DetectionDisplay` | 탐지 유형별 표시 코드 및 메트릭 범위 검증 |
| Incidents | `GET /incidents` | `Page[IncidentView]` | severity/status 허용 목록, 페이지네이션 및 Sanitization |
| Incidents | `GET /incidents/{incident_id}` | `IncidentView` | 존재 여부 및 incident_id 일치 확인, Sanitization |
| Incidents | `GET /incidents/{incident_id}/display` | `IncidentDisplay` | 제목·연관 사유를 제한된 코드로 변환 |
| Incidents | `GET /incidents/{incident_id}/timeline` | `TimelineView` | Incident/Event 참조 무결성, UTC timestamp 파싱 및 시간순 정렬 |
| Incidents | `GET /incidents/{incident_id}/attack-path` | `AttackPathView` | Incident 존재 및 Attack Path의 incident_id 일치 확인 |
| Statistics | `GET /statistics/detections` | `DetectionStatistics` | 규칙·심각도별 분포 순서 및 전체 합계 일치 검증 |
| Evidence | `GET /events/{event_id}/evidence/metadata` | `EvidenceMetadataView` | 원본 참조 내용 없이 제한된 메타데이터만 반환 |
| Evidence | `GET /events/{event_id}/evidence` | `EvidenceView` | Bearer Token 의존성 검증 후 Evidence 조회, no-store 적용 |

#### Input and Pagination Validation

- Event 목록: source_type은 nginx/suricata/auditd로 제한한다. from/to는 시간대가 있는 timestamp로 파싱하며 시작 시간이 종료 시간보다 늦으면 422를 반환한다. src_ip는 IP 주소 형식으로 검증한다.
- Detection 목록: rule_id는 DET-001~DET-004 및 other, severity는 informational~critical 허용값으로 제한한다.
- Incident 목록: severity 및 status를 정의된 Literal 값으로 제한한다.
- 목록 API의 limit은 1~100, offset은 0~2,147,483,647 범위다.
- 잘못된 입력은 FastAPI/Pydantic 검증 또는 명시적 검증을 통해 422로 처리한다.

#### Response Schema and Display Projection

- StrictModel은 `extra="forbid"`를 적용해 선언되지 않은 추가 필드를 거부한다.
- EventView는 Common Event v0.1.0의 제한된 필드를 반환하며 raw_ref, raw_event, source_fields를 노출하지 않는다.
- HTTP 요청 Event는 HTTP 요약 정보가 있어야 한다.
- DetectionView는 confidence 0~1, severity 및 assessment 허용값, event_ids 중복 방지를 검증한다.
- IncidentView는 status/severity 허용값과 event_ids 중복 방지를 검증한다.
- TimelineView는 UTC timestamp 및 event category를 제한한다.
- AttackPathView는 edge의 evidence_kind를 observed/inferred로 구분한다.
- DetectionStatistics는 규칙 및 심각도 분포 순서와 각 분포의 합계가 total과 일치하는지 검증한다.
- EventDisplay, DetectionDisplay, IncidentDisplay는 임의의 설명 문자열 대신 제한된 코드와 검증된 메트릭을 반환한다.
- Page 래퍼는 일반 BaseModel을 사용하므로 StrictModel과 동일한 추가 필드 거부 정책을 적용하지 않는다. 개별 응답 항목 모델의 검증과는 구분한다.

#### Referential Integrity and Evidence Access

- Event, Detection, Incident 상세 조회는 저장소 반환 레코드의 식별자가 요청 식별자와 일치하는지 확인한다.
- Timeline은 Incident의 event_ids를 기준으로 Event를 조회한다. 참조 Event 누락, ID 불일치 또는 잘못된 timestamp는 빈 결과로 처리하지 않고 500 무결성 오류로 처리한다.
- Attack Path는 Incident 존재 여부와 반환된 경로의 incident_id를 확인한다.
- Evidence Metadata는 event_id, source_type, 원본 참조 존재 여부, 마스킹된 레코드 존재 여부, redacted 여부만 반환한다.
- Full Evidence는 `require_evidence_access`를 통해 Bearer Token을 확인한 다음 저장소에서 Evidence를 조회한다. 인증 실패 시 401, 접근 기능 비활성화 시 503 응답을 정의한다.
- Evidence 응답에는 Cache-Control: no-store가 적용된다. API 전체에도 no-store 미들웨어가 적용된다.

#### Security Review Findings

- Full Evidence의 공유 Bearer Token은 임시 개발 접근 게이트다. 사용자별 인증·인가, RBAC, 객체별 권한 검증 또는 감사 로그를 대체하지 않는다.
- Evidence Metadata 및 일반 Event/Detection/Incident API에는 사용자별 인증이 적용되지 않는다. 현재 API 계약의 로컬 폐쇄 환경 전제를 유지해야 한다.
- Sanitization은 민감 키와 문자열 패턴을 중심으로 동작한다. 모든 자유 형식 로그 문자열의 비밀값 제거를 보장하는 범용 DLP로 간주할 수 없다.
- DetectionView의 matched_fields는 임의 키/값 구조를 허용하므로 실제 데이터의 민감정보 정책과 Sanitization 동작을 지속적으로 확인해야 한다.
- Display Projection은 저장된 결과의 제한된 표시를 위한 것으로, 탐지 재실행이나 원본 근거의 진위 검증을 의미하지 않는다.
- 이번 검토는 코드와 로컬 테스트 범위에 한정된다. 실제 Scenario B 원본 데이터, 운영 인증·인가 및 외부 공개 환경의 보안 검증은 포함하지 않는다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 기준 브랜치 및 작업 트리 | `git status -sb`, `git log -1` | Passed |
| API 테스트 | `python -m pytest tests/test_api.py -q` | Passed — 41 tests |
| PostgreSQL Repository 테스트 파일 | `python -m pytest tests/test_postgres_repository.py -q -rs` | Passed — 11 tests |
| Backend 전체 테스트 | `python -m pytest tests/ -q -rs` (PostgreSQL 환경 변수 설정) | Passed — 178 passed, 23 skipped |
| Backend subtests | 전체 테스트 실행 결과 | Passed — 62 subtests |
| PostgreSQL 연결 및 DB 확인 | PostgreSQL 18, `capstone_test_db` | Passed |
| Ephemeral PostgreSQL API 통합 테스트 | GitHub Actions Workflow #167, commit 586a5f3, develop/v0.7 | Passed — Workflow Success |
| Chromium Browser E2E | GitHub Actions Workflow #167 | Passed |
| PostgreSQL / ASGI API Performance Job | GitHub Actions Workflow #167 | Passed |
| API 응답 내부 필드 제한 | `test_event_view_excludes_internal_fields` 등 | Passed |
| Detection / Incident 민감값 처리 | `test_detection_apis_redact_sensitive_values`, `test_incident_apis_redact_sensitive_values` | Passed |
| Evidence 접근 통제 | 토큰 설정·인증·인증 전 DB 조회 관련 테스트 | Passed |
| Evidence Metadata 응답 제한 | `test_evidence_metadata_only_exposes_bounded_fields` | Passed |
| API no-store 및 오류 처리 | `test_api_no_store_on_local_views_and_handled_errors`, 일반화된 500 테스트 | Passed |
| 참조 무결성 | Event, Detection, Incident, Timeline, Attack Path 관련 테스트 | Passed |
| 페이지네이션 및 필터 경계 | offset, limit, 필터 검증 테스트 | Passed |
| Controlled Display 응답 | 자유 텍스트 및 비공개 필드 제한 테스트 | Passed |

### Backend 전체 테스트 결과

```text
178 passed, 23 skipped, 1 warning, 62 subtests passed in 5.49s
```

이전 PostgreSQL 환경 변수 미설정 실행에서는 161 passed, 40 skipped였다. 이번에는 `RUN_POSTGRES_TESTS=1` 및 로컬 PostgreSQL 접속 환경을 설정해 전체 테스트를 다시 실행했으며, 통과 테스트가 17건 증가하고 Skip이 17건 감소했다.

Skip 23건은 모두 `tests/test_ci_postgres_api_integration.py`의 GitHub Actions 전용 Ephemeral PostgreSQL 서비스 테스트다. 해당 테스트는 로컬 실행 환경에서 수행하지 않았다.

경고 1건은 Starlette TestClient와 httpx 사용 관련 Deprecation Warning이다. 전체 테스트에서 실패는 발생하지 않았다.

### PostgreSQL Repository 테스트 결과

```text
11 passed in 2.02s
```

실제 로컬 PostgreSQL 18의 `capstone_test_db`에 연결해 다음 항목을 검증했다.

- 테이블 생성 및 이벤트 저장·조회
- Timestamp UTC 정규화
- 이벤트 필터링, 정렬 및 페이지네이션
- 중복 event_id 저장 거부 및 최초 데이터 보존
- 잘못된 timestamp 및 페이지네이션 입력 거부
- Evidence 조회 및 민감정보 마스킹
- 마스킹 과정에서 저장된 원본 raw_event가 변경되지 않는지 확인

테스트 데이터 정리는 해당 테스트 파일에서 지정한 세 개의 테스트 event_id로 한정된다. `create_tables()`는 `metadata.create_all()`을 사용하며 테스트 종료 시 DB 연결을 닫는다.

### API 테스트 결과

```text
41 passed, 1 warning in 6.47s
```

API 테스트에서는 실패가 발생하지 않았다.

### GitHub Actions Ephemeral PostgreSQL 통합 검증

- Workflow: Ephemeral PostgreSQL to FastAPI Integration
- Run ID: #167
- Trigger: workflow_dispatch
- Branch: develop/v0.7
- Commit: 586a5f3
- Overall Result: Success
- Duration: 2m 54s

세 Job 모두 성공했다.

1. Disposable PostgreSQL, Repository and FastAPI
2. Chromium browser + Vite + FastAPI + disposable PostgreSQL
3. Bounded synthetic PostgreSQL and ASGI API performance

- Annotation: Node.js 20 deprecation warning 1건
- 실패한 Job: 없음

본 결과는 일회용 PostgreSQL 및 합성 데이터 기반 CI 검증이며, 실제 Scenario B 원본 데이터의 검증을 의미하지 않는다.

## 5. Deliverables

- 검토 대상:
  - `backend/app/api/routes.py`
  - `backend/app/api/schemas.py`
  - `backend/app/api/evidence_access.py`
  - `backend/app/api/result_display.py`
  - `backend/app/main.py`
  - `backend/app/normalizers/sanitization.py`
  - `docs/specs/api-contract.md`
- 테스트 결과:
  - Backend API 41건 통과
  - PostgreSQL Repository 테스트 파일 11건 통과
  - Backend 전체 테스트 178건 통과
  - Backend subtests 62건 통과
  - GitHub Actions 전용 테스트 23건 로컬 Skip
  - GitHub Actions Ephemeral PostgreSQL Workflow #167 전체 성공
  - Disposable PostgreSQL, FastAPI, Chromium E2E 및 성능 검증 Job 3개 통과
- 진행 기록: `docs/progress/2026-12-03/backend-data-phase13-api-security-review.md`
- 관련 문서 커밋: `e1e1646`, `238a61d`

## 6. Issues & Limitations

- Issue: 최초 전체 테스트 실행 시 `detection_engine` 모듈 import 오류가 발생했다.
- Resolution: GitHub Actions와 동일한 모듈 경로를 `PYTHONPATH`에 설정해 해결했다.
- Resolution: 로컬 PostgreSQL 18의 테스트 전용 DB `capstone_test_db`에 연결해 PostgreSQL Repository 테스트 파일 11건을 통과시켰다.
- Resolution: GitHub Actions Workflow #167에서 Ephemeral PostgreSQL API, Chromium E2E, PostgreSQL/ASGI 성능 검증 Job 3개가 모두 성공했다.
- Limitation: CI 검증은 합성 데이터 및 일회용 PostgreSQL 환경에 한정된다. 실제 Scenario B 원본 데이터와 운영 인증·인가 검증은 별도 범위다.
- Limitation: Full Evidence Bearer Token은 임시 접근 게이트다. 사용자별 인증·인가, RBAC, 감사 로그 및 운영 배포 보안은 별도 과제다.
- Limitation: 일반 Event, Detection, Incident API는 사용자별 인증으로 보호되는 구조가 아니다. 현재 API 계약의 로컬 폐쇄 환경 전제를 유지해야 한다.
- Limitation: Sanitization은 민감 키 및 문자열 패턴을 중심으로 처리하므로 모든 임의 문자열에 포함된 비밀값을 완벽히 제거하는 범용 DLP로 간주할 수 없다.
- Limitation: 실제 Scenario B 원본 데이터에 대한 보안 검증 및 독립 검토는 수행하지 않았다.

## 7. Next Steps & Dependencies

- 완료: Phase 13 엔드포인트별 응답 필드 및 접근 경계 검토표 작성
- 완료: 로컬 PostgreSQL 18 Repository 통합 테스트 11건 통과
- 완료: GitHub Actions Ephemeral PostgreSQL Workflow #167 전체 성공 확인
- 완료: API 보안 및 PostgreSQL 통합 검증 결과 문서화
- 후속 작업: Frontend Controlled Display 및 Reason-Event 연결 계약의 추가 검토
- 후속 작업: 실제 Scenario B 원본 데이터 및 운영 인증·인가 검증은 별도 승인과 범위에 따라 진행

## 8. References

- `docs/roles/v07-backend-data-handoff-20261201.md`
- `docs/roles/v07-team-handoff-20261130.md`
- `docs/specs/api-contract.md`
- `backend/tests/test_api.py`
- `backend/tests/test_postgres_repository.py`
- `backend/tests/test_result_repository_integration.py`
- `backend/tests/test_ci_postgres_api_integration.py`
- `.github/workflows/ephemeral-postgres-api.yml`
- `.github/workflows/detection-correlation-tests.yml`

---

본 기록의 `Passed`는 명시된 로컬 테스트 및 코드 검토 범위에 한정한다. 실제 Scenario B 데이터, 사용자별 운영 인증·인가 및 외부 공개 환경의 보안 검증을 완료했다는 의미가 아니다.
