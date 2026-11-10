# Development Log — 2026-11-09

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-09 |
| Author | somm3122 |
| Work Area | Backend / Data |
| Task | Phase 8 — FastAPI Read-only API 구현 및 검증 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | N/A |

## 2. Objective

API Contract v0.1.0을 기준으로 Backend 조회 전용 REST API를 구현하고 기존 PostgreSQL Repository 및 결과 저장소와 연결한다. 응답 형식, 조회·필터·페이지네이션, 오류 처리 및 Evidence 정제 동작을 자동 테스트와 실제 PostgreSQL 데이터 조회로 확인한다.

## 3. Work Performed

- FastAPI 애플리케이션과 `/api/v1` 라우터를 구성하고 계약에 정의된 9개 GET 엔드포인트를 구현했다.
- Pydantic 응답 모델을 구성하고 Event, Detection, Incident, Timeline, Attack Path, Evidence 응답 구조를 정의했다.
- 기존 Event Repository 및 Detection / Incident / Attack Path Repository와 연결했다. Detection 및 Incident 목록은 기존 저장소에 목록 메서드가 없어 SQLAlchemy 테이블을 이용해 목록, 전체 건수, 정렬 및 페이지네이션을 처리하도록 구현했다.
- Event 목록의 `source_type`, `src_ip`, `from`, `to` 필터와 `limit`, `offset` 페이지네이션을 구현했다.
- Event 일반 조회 응답에서 원본 로그 내부 필드를 제외하고, Evidence 조회에서는 기존 정제 로직을 사용하도록 연결했다.
- 테스트용 Repository 주입 구조를 구성해 테스트에서 실제 DB 연결 없이 API 응답 계약과 오류 동작을 확인할 수 있도록 했다.
- Timeline의 `label`은 계약에 별도 원천 필드가 정의되어 있지 않아 `event_action`을 사용하도록 구현했다. 이는 구현상 매핑이며 계약의 필드 정의를 변경한 것은 아니다.
- Windows 로컬 환경에서 PostgreSQL 연결을 확인하고 Uvicorn 서버를 실행해 Swagger UI 및 실제 API 응답을 확인했다.

주요 코드 위치:
- `backend/app/main.py`
- `backend/app/api/schemas.py`
- `backend/app/api/dependencies.py`
- `backend/app/api/routes.py`
- `backend/tests/test_api.py`
- `backend/requirements.txt`

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 전체 Backend 테스트 | `pytest -q` 및 `pytest -q -ra` | Passed — 135 passed, 12 skipped, 35 subtests passed |
| PostgreSQL 연결 | `create_database_engine()`으로 연결 후 `SELECT 1` 실행 | Passed |
| API 라우트 및 문서 | Swagger UI `/docs`, OpenAPI 경로 확인 | Passed — 9개 GET 경로 확인 |
| Event 목록 / 상세 | 실제 PostgreSQL 데이터에 대한 API 요청 | Passed |
| Event 필터 | `source_type=suricata`, `src_ip=192.0.2.10`, `from` / `to` 요청 | Passed |
| 페이지네이션 | `limit=3&offset=3` 요청 | Passed |
| 잘못된 필터 입력 | `source_type=unknown`, 역전된 시간 범위 요청 | Passed — HTTP 422 |
| 존재하지 않는 Event | Event 상세 조회 요청 | Passed — HTTP 404 |
| 존재하지 않는 Incident Timeline | Timeline 조회 요청 | Passed — HTTP 404 |
| Evidence 조회 | 실제 Event ID로 Evidence API 요청 | Passed — Evidence 구조 확인 |
| Detection / Incident 목록 | 실제 DB에서 목록 조회 | Passed — 현재 데이터 기준 `total: 0` |
| Incident Timeline / Attack Path 정상 데이터 응답 | 연결된 실제 Incident 데이터가 없는 상태 | Not Tested |

전체 테스트 결과는 `135 passed, 12 skipped, 1 warning, 35 subtests passed`이다. 12개 skip은 PostgreSQL 통합 테스트가 `RUN_POSTGRES_TESTS=1` 설정을 요구해 기본 실행에서 제외된 것이다. 별도로 로컬 PostgreSQL 연결과 실제 API 조회는 수동으로 확인했다.

## 5. Deliverables

- 생성: `backend/app/main.py`
- 생성: `backend/app/api/__init__.py`
- 생성: `backend/app/api/schemas.py`
- 생성: `backend/app/api/dependencies.py`
- 생성: `backend/app/api/routes.py`
- 생성: `backend/tests/test_api.py`
- 수정: `backend/requirements.txt` — FastAPI, Uvicorn, HTTPX 의존성 추가
- API 구현 보조 안내: `PHASE8_README.md`
- PR / Commit: N/A (기록 작성 시점 기준)

## 6. Issues & Limitations

- Issue: 테스트 실행 시 `StarletteDeprecationWarning`이 발생했다. `starlette.testclient`에서 HTTPX 사용이 deprecated 되었으며 `httpx2` 설치를 안내하는 경고다.
- Resolution: 현재 테스트는 모두 통과했으며 경고는 테스트 실패가 아니다. 테스트 클라이언트 의존성 호환성은 후속 정리 대상으로 남겼다.
- Limitation: 기본 테스트 실행에서 PostgreSQL 통합 테스트 12개는 `RUN_POSTGRES_TESTS=1`이 설정되지 않아 skip되었다.
- Limitation: 현재 실제 DB의 BASE-001 데이터에서는 Detection과 Incident가 0건이다. 따라서 목록의 빈 결과는 확인했지만 실제 Detection / Incident 상세 및 정상 Timeline / Attack Path 응답은 검증하지 못했다.
- Limitation: 현재 확인한 실제 Evidence 레코드는 민감정보가 없어 `redacted: false`였다. 민감정보 정제 동작은 자동 테스트에서 확인했으며, 실제 DB 레코드의 정제 사례는 별도 데이터로 추가 확인해야 한다.
- Timeline `label`은 계약에서 원천 필드를 지정하지 않아 `event_action`으로 매핑했다. 프론트엔드 연동 전에 팀과 이 매핑을 공유할 필요가 있다.

## 7. Next Steps & Dependencies

- 다음 작업:
  - `RUN_POSTGRES_TESTS=1` 환경에서 PostgreSQL 통합 테스트 실행 및 결과 확인.
  - Detection / Incident 데이터가 생성된 뒤 상세 조회, Timeline, Attack Path의 실제 데이터 응답 검증.
  - Starlette TestClient와 HTTPX 의존성 경고의 호환성 정리.
  - 프론트엔드 담당자와 API 응답 및 Timeline `label` 매핑 공유.
- 다른 담당 영역에 필요한 전달 사항:
  - Frontend / Visualization 담당자는 `/docs` 및 API Contract v0.1.0을 기준으로 응답 필드와 페이지네이션 형식을 확인할 수 있다.
  - Timeline `label`은 현재 `event_action` 값으로 제공된다.
- 선행 조건 또는 차단 요인:
  - 실제 Timeline / Attack Path 통합 검증에는 저장된 Incident 및 연결된 Event / Detection 데이터가 필요하다.

## 8. References

- `docs/specs/api-contract.md`
- `docs/specs/`
- `backend/app/database.py`
- `backend/app/repositories/postgres.py`
- `backend/app/repositories/result_repository.py`
- `backend/app/repositories/attack_path_repository.py`
- `backend/app/normalizers/sanitization.py`
- `backend/tests/test_api.py`

### 추가 검증 결과 — PostgreSQL 실제 API 연동

- PostgreSQL 통합 테스트: 12 passed
- 전체 테스트: 103 passed, 28 subtests passed, 1 warning
- 실제 PostgreSQL 데이터 기반 FastAPI 검증 성공
- Detection 목록 및 상세 조회 확인
- Incident 목록 및 상세 조회 확인
- Incident Timeline의 Event 참조 확인
- Attack Path의 노드, 간선, Event 및 Correlation Reason 참조 확인
- Evidence API에서 비밀번호 및 URL 토큰 마스킹 확인
- Event 상세 응답에서 raw_event, raw_ref, source_fields 미노출 확인
- 검증용 데이터는 테스트 전용 DB(capstone_test_db)에서 생성 후 정리 완료
- 개발 DB(capstone_db)는 테스트 대상에서 제외

**최종 상태: Completed**
