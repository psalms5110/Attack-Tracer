# Development Log — 2026-12-03

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-12-03 |
| Author | somm3122 |
| Work Area | Backend / Data |
| Task | Phase 14 — PostgreSQL Backup & Restore Verification |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | Documentation PR — pending |

## 2. Objective

개인 로컬 PostgreSQL 테스트 데이터베이스의 백업 및 별도 데이터베이스 복원 가능성을 확인한다.

원본 데이터베이스를 변경하지 않고 custom-format 백업을 생성한 뒤 별도 복구 데이터베이스에 복원하고, 테이블별 행 수와 데이터베이스 구조를 비교한다.

## 3. Work Performed

- PostgreSQL 18.6 환경에서 `capstone_test_db`를 대상으로 custom-format 백업을 생성했다.
- 백업 파일의 TOC 목록을 확인했다.
  - 파일: `%TEMP%\capstone-phase14-backup\capstone_test_db.dump`
  - 크기: 22,828 bytes
  - TOC Entries: 50
- 별도 데이터베이스 `capstone_phase14_restore_test`를 생성하고 백업을 복원했다.
- 복원 명령의 종료 코드는 0이었다.
- 원본과 복구 데이터베이스에서 동일한 SQL을 실행하여 테이블별 행 수와 구조를 비교했다.
- `events`의 전체 행 수, 고유 event_id 수 및 정렬된 event_id 목록을 비교했다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Backup creation | `pg_dump -F c` 실행 및 파일 크기 확인 | Passed |
| Backup archive listing | `pg_restore --list`, TOC Entries 50, exit code 0 | Passed |
| Restore to isolated DB | `pg_restore`, restore exit code 0 | Passed |
| Table row counts | 10개 테이블의 원본·복구본 `count(*)` 비교 | Passed |
| Schema object counts | 테이블 10개, 제약조건 76개, 인덱스 15개 비교 | Passed |
| Event count and uniqueness | 양쪽 DB 모두 18 rows / 18 distinct event_id | Passed |
| Event ID set comparison | PowerShell `Compare-Object` 결과 차이 없음, 양쪽 목록 각 18개 | Passed |
| Full row-by-row content comparison | 전체 컬럼 및 행 내용의 완전 비교 | Not Tested |
| Application/API behavior after restore | 복구 DB를 대상으로 한 별도 API 통합 검증 | Not Tested |

### Table row count comparison

| Table | Original | Restored |
| --- | ---: | ---: |
| events | 18 | 18 |
| detections | 0 | 0 |
| detection_events | 0 | 0 |
| incidents | 0 | 0 |
| incident_events | 0 | 0 |
| incident_detections | 0 | 0 |
| correlation_reasons | 0 | 0 |
| correlation_reason_events | 0 | 0 |
| incident_attack_paths | 0 | 0 |
| scenario_b_reason_bindings | 0 | 0 |

## 5. Deliverables

- Backup artifact: local temporary file `%TEMP%\capstone-phase14-backup\capstone_test_db.dump`
- Restore target: local PostgreSQL database `capstone_phase14_restore_test`
- Verification evidence: PowerShell and PostgreSQL command outputs recorded during this task.
- Progress log: `docs/progress/2026-12-03/backend-data-phase14-postgres-backup-restore.md`
- PR / Commit: Pending

## 6. Issues & Limitations

- Issue: 마지막 event_id 조회 과정에서 일시적인 PostgreSQL password authentication failure가 발생했다.
- Resolution: 재실행 후 원본 및 복구본에서 각각 18개 ID를 조회했고 `Compare-Object`에서 차이가 출력되지 않았다.
- Limitation:
  - 검증 범위는 개인 로컬 PostgreSQL 테스트 DB에 한정된다.
  - 전체 행의 모든 컬럼 값에 대한 완전한 비교는 수행하지 않았다.
  - 복구 DB를 대상으로 한 FastAPI 통합 테스트는 수행하지 않았다.
  - 운영 환경의 백업 정책, 자동화, 복구 시간 및 재해 복구 절차는 검증하지 않았다.
  - 실제 Scenario B 원본 로그 검증과는 별개의 작업이다.

## 7. Next Steps & Dependencies

- 다음 작업: Phase 14 검증 기록을 PR로 제출하고 검토·병합한다.
- 다른 담당 영역에 필요한 전달 사항: 없음.
- 선행 조건 또는 차단 요인: 없음.

## 8. References

- `backend/app/database.py`
- `backend/app/repositories/postgres.py`
- `backend/tests/test_postgres_repository.py`
- `backend/tests/test_postgres_schema.py`
- PostgreSQL 18.6 local test environment

---
