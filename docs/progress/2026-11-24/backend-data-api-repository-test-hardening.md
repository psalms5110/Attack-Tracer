# Development Log — 2026-11-24

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-24 |
| Author | somm3122 |
| Work Area | Backend / Data |
| Task | Backend API 오류 응답 및 Event Repository 페이지네이션 경계 테스트 보강 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | N/A |

## 2. Objective

Backend API의 리소스 미존재 및 참조 무결성 오류 응답을 검증하고, PostgreSQL 및 InMemory Event Repository의 페이지네이션 경계 동작을 테스트로 고정한다.

## 3. Work Performed

- Detection 및 Incident 단건 조회에서 리소스가 존재하지 않을 때 404 응답을 검증하는 테스트를 추가했다.
- 존재하지 않는 Incident의 Timeline 및 Attack Path 조회에서 404 응답을 검증했다.
- Attack Path가 등록되지 않은 Incident의 조회 결과가 404인지 검증했다.
- Timeline이 Incident에서 참조하는 Event를 찾지 못하는 경우 500 응답과 `HTTP_ERROR` 코드를 반환하는지 검증했다.
- InMemory 및 PostgreSQL Event Repository에서 전체 건수를 초과하는 offset을 요청했을 때 빈 페이지와 정확한 전체 건수를 반환하는 테스트를 추가했다.
- Repository 구현의 정렬 기준(`timestamp DESC`, `event_id ASC`)과 기존 페이지네이션 구현을 검토했다. 구현 변경은 하지 않았다.

관련 코드:
- `backend/tests/test_api.py`
- `backend/tests/test_event_repository.py`
- `backend/tests/test_postgres_repository.py`
- `backend/app/repositories/postgres.py`
- `backend/app/repositories/in_memory.py`

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| API 테스트 | `python -m pytest backend/tests/test_api.py -q` | Passed |
| PostgreSQL Repository 테스트 | `python -m pytest backend/tests/test_postgres_repository.py -q` | Passed (11 tests) |
| InMemory Repository 테스트 | `python -m pytest backend/tests/test_event_repository.py -q` | Passed (9 tests) |
| Backend 전체 테스트 | `python -m pytest backend/tests/ -q -rs` | Passed (138 passed, 11 skipped, 28 subtests) |
| Diff 공백 검사 | `git diff --check` | Passed |
| Git 커밋 및 CI | 미수행 | Not Tested |

전체 테스트에서 실패는 없었다. Skip 11건은 GitHub Actions 전용 임시 PostgreSQL 서비스가 필요한 테스트다.

## 5. Deliverables

- 수정 파일:
  - `backend/tests/test_api.py`
  - `backend/tests/test_event_repository.py`
  - `backend/tests/test_postgres_repository.py`
- 개발 기록:
  - `docs/progress/2026-11-24/backend-data-api-repository-test-hardening.md`
- Commit / PR: N/A (기록 작성 시점 기준)

## 6. Issues & Limitations

- Issue: Starlette TestClient와 httpx 사용 관련 deprecation warning 1건이 발생했다.
- Resolution: 테스트 실행 결과에는 영향을 주지 않아 이번 작업에서는 의존성 변경을 수행하지 않았다.
- Limitation:
  - GitHub Actions 전용 임시 PostgreSQL 통합 테스트 11건은 로컬에서 실행하지 않았다.
  - 이번 작업은 테스트 보강이며 API 및 Repository 프로덕션 구현 변경은 포함하지 않는다.
  - Phase 11의 실제 Scenario B 원본 로그 통합 및 Frontend 연동 완료를 의미하지 않는다.

## 7. Next Steps & Dependencies

- 다음 작업: Frontend의 Detection / Incident / Timeline / Attack Path / Evidence API 연동 상태 확인 및 통합 검증.
- 다른 담당 영역: Frontend 담당자는 기존 Mock 기반 화면과 Backend API 응답을 연결하고 Evidence 응답 구조에 맞게 표시 로직을 점검해야 한다.
- 선행 조건: 실제 Scenario B 원본 로그 기반 통합 검증 및 Frontend 연동 확인이 필요하다.

## 8. References

- `docs/specs/api-contract.md`
- `backend/app/api/routes.py`
- `backend/app/repositories/event_repository.py`
- `backend/app/repositories/postgres.py`
- `backend/app/repositories/in_memory.py`

---