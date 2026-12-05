# Backend — PostgreSQL 저장 및 동시 API 조회 성능 검증

2026-12-05 KST / 통합 지원 후보 / 합성 전용 CI. 신규 실행 결과는 exact-head CI 확인 후 기록한다.

## 1. 배경 및 측정 범위

[Backend Phase 15](../../progress/2026-12-03/backend-data-phase15-api-performance-review.md)는 개인 PostgreSQL 18.6에서 BASE-001 18건씩 10회, 총 180건의 순차 단일 행 저장을 측정했다. 기존 CI 벤치마크는 1/8/32개 합성 Incident의 mapping persistence 및 순차 API 조회를 검증한다. 본 작업은 기존 CI의 최종 32개 Incident 데이터셋 위에서 Event 저장 경쟁과 안정된 DB의 동시 HTTP 조회를 추가 측정한다. 새로운 bulk insert API를 구현하지 않는다.

## 2. 실행 환경 및 제한

기존 [Ephemeral PostgreSQL workflow](../../../.github/workflows/ephemeral-postgres-api.yml)의 performance job만 사용한다. PostgreSQL 16-alpine, Ubuntu 24.04 runner, Python 3.11 설정이며 실제 버전/CPU 정보는 기존 PERF_DB_API 결과에 기록된다. 환경 변수와 disposable credential 일치, loopback DB 이름/사용자 및 서버 identity를 확인한다. 기존 guarded_engine은 statement timeout 15초, connect timeout 5초를 사용한다. 기존 빈 DB 생성 가드 유지; 신규 단계는 정확히 Event 256/Detection 128/Incident 32의 선행 합성 데이터가 있어야 실행된다.

## 3. 측정 방법

| 구분 | 조건 |
| --- | --- |
| 저장 | Worker 1 및 4, 각각 서로 다른 Event 512건, 기존 Repository.save() 단일 행 트랜잭션 |
| 조회 | Worker 1/4/8, 각각 64 GET, 4개 경로별 16회 |
| 조회 대상 | Events limit=100 offset=100, Detections 및 Incidents limit=100 offset=0, Detection statistics |
| 시작 동기화 | Worker별 barrier, timeout 15초 |
| 시간 | perf_counter_ns, 요청/저장 단위 elapsed; 검증 시간은 개별 latency에서 제외 |
| 처리량 | 성공 건수 / 전체 worker 실행 wall time (스레드 준비 및 검증 포함) |
| 지연 | 평균, median P50, nearest-rank P95, 최대 |
| 실패 | 예외/불일치 시 실패; 성공 결과의 errors=0만 출력, 실패를 제외한 재계산 또는 retry 없음 |

두 저장 tier는 256→768→1280 Event로 순차 증가한다. 초기 DB 규모가 다르므로 두 처리량을 통제된 A/B 속도 향상으로 해석하지 않는다. 조회는 고정된 최종 데이터셋, 동일 경로 수와 순차 baseline 응답을 사용한다. ASGI TestClient는 in-process HTTP 경로이며 실제 TCP/TLS/브라우저 latency가 아니다. shared TestClient에 인증 상태 변경이나 쿠키 변경을 가하는 테스트가 아니다. worker는 bounded pool이며 실제 동시 SQL 수는 측정하지 않는다.

## 4. 검증 기준

- 새 ID 사전 부재, 저장 512건의 모든 컬럼을 Repository 정규화 값과 대조.
- 기존 10개 테이블의 행 보존 및 Event 이외 증가량 0 확인.
- 순차 기준 응답의 페이지 total/offset/limit/items와 통계 합계 확인.
- 각 동시 응답의 status 200, Cache-Control no-store, known private marker/field guard 및 기준 응답 byte 일치.
- 읽기 전후 전체 DB snapshot 동일; 실제 원본, 비밀값, full Evidence는 사용하지 않는다.
- 기존 CI가 종료 시 서비스 자체를 폐기하므로 테스트용 행의 삭제/재사용은 하지 않는다.

## 5. 실행 및 결과 형식

기존 CI 실행 명령 `python backend/tests/benchmark_ci_db_api.py`에 포함된다. 별도 로컬/공유 DB 실행 방법을 제공하지 않는다. 기존 `PERF_DB_API` 결과에 concurrent_workload가 포함되고, `PERF_CONCURRENT`에 같은 집계가 별도로 기록된다. 수치는 CI 확인 전 미확정이다.

## 6. 한계 및 후속 검증

단기 합성 워크로드이며 실제 Scenario B, 운영 환경 SLA, 네트워크, 지속적 부하, 최대 DB capacity, mixed read/write 부하, bulk loader의 성능은 미검증이다. Phase 15 개인 DB와 버전/하드웨어/데이터 규모가 달라 직접 비교하지 않는다. 동시성 회귀의 원자성 보장은 기존 별도 PG/API 테스트 결과에 근거한다. 신규 기능·스키마 변경이나 Phase 16 진행은 아니다.
