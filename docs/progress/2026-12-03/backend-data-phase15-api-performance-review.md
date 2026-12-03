# Development Log — 2026-12-03

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-03 |
| Author | somm3122 |
| Work Area | Backend / Data |
| Task | Phase 15 — Data Quality, Performance & API Contract Review |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | Pending |

## 2. Objective

최신 Backend 기준선에서 Phase 12의 데이터 품질 및 성능 측정을 갱신하고, PostgreSQL 저장 결과와 API 계약의 일치 여부를 검토한다.

주요 검토 범위는 다음과 같다.

- BASE-001 Nginx 및 Suricata 샘플을 이용한 파일 읽기·파싱·정규화 성능 측정
- PostgreSQL Event Repository 단일 행 저장 성능 측정
- 파싱 오류, Event ID 중복 및 저장 실패 확인
- API 필터, 정렬, 페이지네이션, 오류 응답 및 Evidence 접근 경계 검토
- Incident 상태별 통계 API의 필요성 검토

본 작업은 Backend/Data의 독립 검증이며, 실제 Scenario B 원본 로그에 대한 검증이나 운영 환경 성능 평가를 의미하지 않는다.

## 3. Baseline & Environment

### Baseline

| Item | Value |
| --- | --- |
| Branch | work/v07-backend |
| Baseline commit | `282beb9f332b80539375b7cc159abe1199de2e7d` |
| Benchmark execution | 2026-12-03 06:29:01 UTC |
| Input files | `lab/samples/nginx/baseline-001.log`, `lab/samples/suricata/baseline-001.jsonl` |

기준 커밋은 Phase 14 병합 이후의 `develop/v0.7` 기준선이다.

벤치마크 스크립트 및 테스트 가드 수정은 측정 당시 작업 트리에 존재했으므로, 기준 커밋에 이미 포함된 코드로 간주하지 않는다. 해당 변경 사항은 별도 커밋 및 PR 검토 대상이다.

### Execution environment

| Item | Value |
| --- | --- |
| OS | Windows 11 Pro 10.0.26200, 64-bit |
| CPU | Intel Core i5-10210U @ 1.60GHz |
| CPU cores / logical processors | 4 / 8 |
| RAM | 15.78 GB |
| Python | 3.14.0, 64-bit |
| PostgreSQL | 18.6 |
| SQLAlchemy | 2.1.8 |
| psycopg | 3.3.7 |
| Database | `capstone_test_db` |

## 4. Work Performed

### 4.1 PostgreSQL integration test safety

- `backend/tests/test_postgres_repository.py`와 `backend/tests/test_result_repository_integration.py`에 DB 대상 확인 가드를 추가했다.
- 통합 테스트는 `DB_NAME=capstone_test_db`, `DB_HOST=localhost` 또는 `127.0.0.1`, `DB_PORT=5432` 조건에서만 실행되도록 제한했다.
- 환경 변수가 조건과 일치하지 않을 경우 PostgreSQL 연결 전에 테스트를 차단하는 것을 확인했다.
- 테스트의 고정 Event, Detection, Incident, Correlation Reason ID 및 정리 범위를 검토했다.

### 4.2 CI benchmark response guard separation

- `benchmark_ci_db_api.py`의 응답 보안 검사 함수를 별도 모듈 `benchmark_response_guard.py`로 분리했다.
- DB/API 벤치마크 모듈을 import하지 않고도 응답 보안 가드 단위 테스트를 실행할 수 있도록 변경했다.
- `test_ci_db_api_benchmark_guard.py`가 독립 가드 모듈을 사용하도록 수정했다.
- CI 전용 Ephemeral PostgreSQL/API 벤치마크 자체는 로컬 테스트 DB에서 실행하지 않았다.

### 4.3 Phase 15 benchmark

재현 가능한 실행 기록을 위해 `backend/tests/benchmark_phase15.py`를 작성했다.

측정 항목은 다음과 같다.

- Ingestion: 파일 읽기 + Parser + Normalizer
- PostgreSQL: `PostgresEventRepository.save()`를 이용한 순차 단일 행 트랜잭션
- Percentile: nearest-rank 방식
- PostgreSQL 저장 데이터는 `phase15-bench-` 접두사의 실행 전용 Event ID를 사용했다.

## 5. Verification & Results

### 5.1 Ingestion benchmark

입력 데이터:

| Source | Records |
| --- | ---: |
| Nginx | 9 |
| Suricata | 9 |
| Total | 18 |

측정 결과:

| Metric | Result |
| --- | ---: |
| Repetitions | 200 |
| Processed events | 3,600 |
| Parsed events per run | 18 |
| Errors per run | 0 |
| Error types | None |
| Duplicate Event IDs per run | 0 |
| Total measurement time | 3.338385 s |
| Mean per run | 16.692 ms |
| P50 per run | 13.678 ms |
| P95 per run | 30.099 ms |
| Throughput | 1,078.37 events/s |

처리량 분모는 성공적으로 파싱된 Event 수이며, 3,600건을 측정 시간으로 나눈 값이다.

### 5.2 PostgreSQL benchmark

측정 조건:

| Item | Value |
| --- | --- |
| Database | `capstone_test_db` |
| Host / Port | `localhost:5432` |
| Method | Sequential single-row transactions |
| Batches | 10 |
| Events per batch | 18 |
| Attempted writes | 180 |

측정 결과:

| Metric | Result |
| --- | ---: |
| Successful writes | 180 |
| Failed writes | 0 |
| Failure types | None |
| Stored rows before cleanup | 180 |
| Total measurement time | 0.221023 s |
| Mean batch time | 22.102 ms |
| P50 batch time | 18.382 ms |
| P95 batch time | 37.203 ms |
| Throughput | 814.40 events/s |

처리량은 성공한 저장 건수를 측정 시간으로 나눈 값이다.

### 5.3 Benchmark data cleanup

- 실행 전 `phase15-bench-%` 접두사 데이터가 0건임을 확인했다.
- 벤치마크 실행 중 180건의 저장을 확인했다.
- 실행 종료 후 동일 접두사로 조회한 결과 잔존 행은 0건이었다.
- 벤치마크 데이터는 개인 로컬 테스트 DB에서만 사용했으며, 공유·운영 DB를 대상으로 하지 않았다.

### 5.4 Phase 12 comparison

| Metric | Phase 12 | Phase 15 |
| --- | ---: | ---: |
| Ingestion throughput | 1,248.20 | 1,078.37 events/s |
| Ingestion mean | 14.421 | 16.692 ms |
| Ingestion P95 | 27.726 | 30.099 ms |
| PostgreSQL throughput | 613.97 | 814.40 events/s |
| PostgreSQL mean batch | 29.317 | 22.102 ms |
| PostgreSQL P95 batch | 35.942 | 37.203 ms |

두 측정은 같은 BASE-001 입력과 유사한 반복·저장 규모를 사용했으므로 참고 비교가 가능하다.

다만 Phase 12의 percentile 산출 방식 및 실행 환경 세부 조건이 완전히 확인되지 않았으므로, 두 측정값만으로 성능 개선 또는 저하를 확정하지 않는다.

특히 PostgreSQL 평균 배치 시간은 감소했으나 P95는 증가했다. 동시 쓰기, 대량 삽입, 장시간 부하 및 API 호출 성능은 측정하지 않았다.

## 6. API Contract Review

### 6.1 Events, Detections and Incidents

실제 구현 및 관련 테스트를 검토한 결과:

- API는 읽기 전용 조회를 중심으로 구성되어 있다.
- Event, Detection, Incident 목록 및 상세 조회 경로를 확인했다.
- Detection 및 Incident 목록은 페이지네이션과 필터를 Repository 계층으로 전달한다.
- Incident 목록은 `severity`, `status`, `limit`, `offset` 필터를 지원한다.
- Incident 정렬은 `start_time DESC`, `incident_id ASC` 순서다.
- Detection 정렬은 `detected_at DESC`, `detection_id ASC` 순서다.
- 잘못된 필터 입력은 API 검증 단계에서 422 응답을 반환하는 테스트가 존재한다.
- Incident의 `unknown` severity는 NULL 조건으로 처리한다.
- Detection의 `other` rule bucket은 고정 Rule ID 외의 항목을 집계한다.

### 6.2 Pagination and consistency

목록 조회는 전체 건수 조회와 페이지 조회를 수행한다. Incident 조회는 관계 데이터도 별도 쿼리로 가져온다.

PostgreSQL READ COMMITTED 환경에서는 각 쿼리가 동일한 스냅샷을 공유한다고 보장되지 않는다. 따라서 동시 쓰기가 발생하는 동안 total, page 및 관계 데이터 사이에 일시적인 불일치가 발생할 가능성이 있다.

현재 검토 범위에서 별도의 반복 가능 스냅샷 보장은 확인하지 않았다.

### 6.3 Detection statistics

`GET /api/v1/statistics/detections` 응답은 다음 분포를 제공한다.

- 전체 Detection 수
- Rule별 분포: DET-001, DET-002, DET-003, DET-004, other
- Severity별 분포: informational, low, medium, high, critical, unknown

각 분포의 합계와 전체 건수의 일치를 검증하며, 고정 bucket 순서도 스키마에서 확인한다.

이 통계는 저장된 Detection 기준이며, 페이지네이션된 목록 건수나 고유 공격 수, 실시간 트래픽 또는 공격 성공률을 의미하지 않는다.

### 6.4 Evidence access boundary

- Evidence metadata 조회 경로와 전체 Evidence 조회 경로를 구분한다.
- Metadata 응답은 원본 참조나 마스킹된 원본 내용 자체를 노출하지 않는 구조다.
- 전체 Evidence 조회는 별도의 접근 토큰 검증을 통과해야 한다.
- 토큰 길이 및 Bearer 값 일치 조건을 만족하지 않으면 접근을 차단한다.
- 응답 캐시 방지 헤더도 검토했다.

해당 구현은 임시 접근 경계이며 운영 수준의 인증·인가 체계가 완성되었다는 의미는 아니다.

### 6.5 API contract review conclusion

현재 확인한 API 구현은 목록 필터, 페이지네이션, 정렬, Detection 통계 및 Evidence 접근 경계를 갖추고 있다.

다만 모든 계약 항목을 실제 PostgreSQL과 HTTP 요청으로 전수 검증한 것은 아니다. 특히 동시 쓰기 중 페이지 및 관계 데이터의 스냅샷 일관성과 일부 정렬 경계는 추가 검증 여지가 있다.

## 7. Incident Statistics API Review

- 현재 Frontend Local Incident 목록은 서버 측 필터와 페이지네이션을 사용한다.
- 현재 확인한 Frontend 요구사항에서 Incident 상태별 전체 건수를 별도 통계 API로 조회해야 하는 필수 UI 요구는 확인하지 못했다.
- Detection Rule/Severity 통계는 이미 `/statistics/detections`에서 제공하고 있다.
- 현재 구현과 요구사항을 기준으로 별도의 `/statistics/incidents` API를 추가할 필요성은 낮다.
- 향후 Dashboard에서 전체 Incident 상태별 건수를 동시에 표시해야 하는 요구가 확정되면 P1 후보로 재검토한다.

따라서 Phase 15에서는 Incident 상태 통계 API를 새로 구현하지 않는다.

## 8. Test Results

| Test | Result |
| --- | --- |
| PostgreSQL repository + result repository integration tests | 16 passed |
| Benchmark response guard tests | 4 passed, 33 subtests passed |
| Full backend test suite | 178 passed, 23 skipped |
| Full suite failures | 0 |
| Full suite warnings | 1 Starlette/httpx deprecation warning |
| `py_compile` for benchmark script | Passed |
| `git diff --check` | Passed |
| PostgreSQL benchmark cleanup | 0 remaining rows |

23 skipped tests는 GitHub Actions 전용 Ephemeral PostgreSQL 서비스 조건으로 인해 로컬에서 실행되지 않은 항목이다.

16개 PostgreSQL 통합 테스트는 개인 로컬 `capstone_test_db`를 대상으로 실행했다.

## 9. Deliverables

- `backend/tests/benchmark_phase15.py`
- `backend/tests/benchmark_response_guard.py`
- `backend/tests/benchmark_ci_db_api.py`
- `backend/tests/test_ci_db_api_benchmark_guard.py`
- `backend/tests/test_postgres_repository.py`
- `backend/tests/test_result_repository_integration.py`
- `docs/progress/2026-12-03/backend-data-phase15-api-performance-review.md`

## 10. Issues & Limitations

- 측정 입력은 BASE-001 Nginx 및 Suricata 샘플뿐이다.
- 실제 Scenario B 원본 로그를 사용한 품질 및 성능 측정은 수행하지 않았다.
- Detection 및 Correlation Engine 성능은 측정하지 않았다.
- FastAPI 및 Frontend 응답 성능은 측정하지 않았다.
- PostgreSQL 측정은 순차 단일 행 트랜잭션에 한정된다.
- 동시 쓰기, bulk insert, 장시간 부하 및 대규모 데이터셋은 검증하지 않았다.
- Phase 12와 Phase 15의 측정 조건 및 percentile 방식이 완전히 동일하다고 확인되지 않아 성능 개선 여부를 확정하지 않았다.
- 전체 API 계약 항목에 대한 실 PostgreSQL HTTP 전수 검증은 수행하지 않았다.
- Evidence 접근 경계는 운영 인증·인가 구현을 대체하지 않는다.
- 테스트 실행 환경은 개인 로컬 PostgreSQL이며 운영 DB 검증이 아니다.

## 11. Next Steps & Dependencies

- Phase 15 결과 문서를 PR로 제출하고 검토·병합한다.
- 실제 Scenario B 원본 로그 검증은 Lab 측 증거 확보 이후 별도 진행한다.
- Incident 상태 통계 API는 현재 구현하지 않고 UI 요구가 확정될 때 재검토한다.
- Phase 16의 선행 조건인 실제 Lab 원본 증거, 독립 검토 및 별도 DB 쓰기 승인 조건은 본 작업으로 충족되지 않는다.

## 12. References

- `docs/roles/v07-followup/backend-data.md`
- `docs/specs/api-contract.md`
- `backend/app/api/routes.py`
- `backend/app/api/schemas.py`
- `backend/app/repositories/postgres.py`
- `backend/tests/benchmark_phase15.py`
- `backend/tests/benchmark_ci_db_api.py`
- `backend/tests/test_api.py`
- `backend/tests/test_postgres_repository.py`
- `backend/tests/test_result_repository_integration.py`
- `docs/progress/2026-11-24/backend-data-phase12-data-quality-performance.md`
- PostgreSQL 18.6 local test environment

---
